"""Promueve a Kubero la imagen aprobada del HEAD de main."""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

KUBERO = "https://kubero.inf.uct.cl"
APP = "/api/apps/cinedb/production/backend"
HEALTH = "https://api-cinedb-g04.inf.uct.cl/health/ready"
IMAGE = "ghcr.io/vfonseca2026-afk/backend-2026-grupo-04"
SHA = re.compile(r"[0-9a-f]{40}")


class DeploymentError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = build_opener(NoRedirect())


def request(url, *, token=None, body=None):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if body is not None:
        headers["Content-Type"] = "application/json"
        headers["Origin"] = KUBERO
    payload = json.dumps(body).encode() if body is not None else None
    req = Request(
        url, data=payload, headers=headers, method="PUT" if payload else "GET"
    )
    try:
        with OPENER.open(req, timeout=12) as response:
            raw = response.read()
            return json.loads(raw) if raw else {}
    except HTTPError as exc:
        raise DeploymentError(f"HTTP {exc.code} en {exc.url.split('?')[0]}.") from None
    except (URLError, TimeoutError, ValueError):
        raise DeploymentError(f"No se pudo leer {url.split('?')[0]}.") from None


def app_spec(token):
    app = request(KUBERO + APP, token=token)
    spec = app.get("spec", {})
    image = spec.get("image", {})
    identity = (spec.get("pipeline"), spec.get("phase"), spec.get("name"))
    if (
        identity != ("cinedb", "production", "backend")
        or image.get("repository") != IMAGE
        or not SHA.fullmatch(str(image.get("tag", "")))
    ):
        raise DeploymentError(
            "La app o su etiqueta no coincide con el destino permitido."
        )
    return app


def active_main():
    output = subprocess.check_output(
        ["git", "ls-remote", "--exit-code", "origin", "refs/heads/main"],
        text=True,
        timeout=20,
    )
    sha, ref = output.strip().split()
    if ref != "refs/heads/main" or not SHA.fullmatch(sha):
        raise DeploymentError("No se pudo identificar la revisión vigente de main.")
    return sha


def same_migrations(current, target):
    result = subprocess.run(
        ["git", "diff", "--quiet", current, target, "--", "migrations/", "alembic.ini"],
        check=False,
    )
    if result.returncode == 1:
        raise DeploymentError(
            "Cambian las migraciones. Usa la promoción manual documentada."
        )
    if result.returncode != 0:
        raise DeploymentError("No se pudo comparar el esquema entre ambas revisiones.")


def update_tag(token, app, target):
    spec = app["spec"]
    metadata = app.get("metadata", {})
    version = str(metadata.get("resourceVersion", ""))
    generation = metadata.get("generation")
    if not version.isdecimal() or not isinstance(generation, int):
        raise DeploymentError("La app no expone una versión válida para actualizarla.")
    payload = {
        **spec,
        "resourceVersion": version,
        "image": {**spec["image"], "tag": target},
    }
    query = urlencode({"generation": generation})
    request(f"{KUBERO}{APP}/{version}?{query}", token=token, body=payload)


def healthy(revision):
    try:
        status = request(HEALTH)
        return status.get("estado") == "ok" and status.get("revision") == revision
    except DeploymentError:
        return False


def wait_healthy(revision):
    deadline = time.monotonic() + 180
    consecutive = 0
    while time.monotonic() < deadline:
        consecutive = consecutive + 1 if healthy(revision) else 0
        if consecutive == 3:
            return True
        time.sleep(5)
    return False


def promote(token, target, dry_run):
    if active_main() != target:
        print("main ya avanzó. La revisión anterior no se promoverá.")
        return
    app = app_spec(token)
    current = app["spec"]["image"]["tag"]
    if not healthy(current):
        raise DeploymentError(
            "La revisión actual no respondió correctamente. Revisa producción."
        )
    same_migrations(current, target)
    if dry_run or current == target:
        print(f"App verificada. Revisión activa {current}. La etiqueta queda igual.")
        return
    if active_main() != target:
        print(
            "main avanzó durante las comprobaciones. La revisión anterior no se promoverá."
        )
        return

    update_tag(token, app, target)
    if wait_healthy(target):
        print(f"Kubero sirve {target} con /health/ready correcto.")
        return

    latest = app_spec(token)
    if latest["spec"]["image"]["tag"] != target:
        raise DeploymentError(
            "Kubero cambió durante la espera. Revisa la revisión activa."
        )
    print(f"La sonda de {target} no se estabilizó. Se restaura {current}.", flush=True)
    update_tag(token, latest, current)
    if wait_healthy(current):
        raise DeploymentError("La revisión anterior se restauró. La promoción falló.")
    raise DeploymentError("Se solicitó la reversión. Revisa el estado de producción.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    token = os.getenv("KUBERO_TOKEN", "")
    if not SHA.fullmatch(args.revision) or not token:
        print("Falta el SHA completo o la credencial de Kubero.", file=sys.stderr)
        return 1
    try:
        promote(token, args.revision, args.dry_run)
    except DeploymentError as exc:
        print(exc, file=sys.stderr)
        return 1
    except (subprocess.SubprocessError, TypeError, ValueError):
        print(
            "Falló la comprobación de la revisión o la respuesta de Kubero.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
