import os
import re
import socket
import threading
import time
from uuid import uuid4

import httpx
import pytest
import uvicorn

ORIGEN = "http://127.0.0.1:8000"


@pytest.fixture(scope="module")
def direccion(postgres_prueba):
    from app.main import app

    with socket.socket() as puerto:
        puerto.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        hilo = threading.Thread(
            target=server.run, kwargs={"sockets": [puerto]}, daemon=True
        )
        hilo.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                if not hilo.is_alive():
                    pytest.fail("La API terminó antes de iniciar.")
                time.sleep(0.05)
            assert server.started, "El servidor de pruebas no inició."
            yield f"http://127.0.0.1:{puerto.getsockname()[1]}"
        finally:
            server.should_exit = True
            hilo.join(timeout=5)


@pytest.fixture
def cliente(direccion):
    with httpx.Client(
        base_url=direccion, headers={"origin": ORIGEN}, timeout=8
    ) as client:
        yield client


def registrar(cliente, datos):
    respuesta = cliente.post("/auth/registro", json=datos)
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()["usuario_id"]


def iniciar(cliente, datos):
    respuesta = cliente.post(
        "/auth/login", json={k: datos[k] for k in ("email", "password")}
    )
    assert respuesta.status_code == 200, respuesta.text
    assert "httponly" in respuesta.headers["set-cookie"].lower()
    return {"authorization": "Bearer " + respuesta.json()["access_token"]}


def promover(usuario_id):
    from infrastructure.database import SessionLocal
    from infrastructure.models.cuenta_model import CuentaModel

    with SessionLocal.begin() as db:
        db.get(CuentaModel, usuario_id).rol = "admin"


def recuperar_correo(email):
    url = os.environ["MAILPIT_API"]
    with httpx.Client(base_url=url) as correo:
        for _ in range(60):
            respuesta = correo.get("/api/v1/search", params={"query": f"to:{email}"})
            respuesta.raise_for_status()
            mensajes = respuesta.json()["messages"]
            if mensajes:
                cuerpo = correo.get("/api/v1/message/" + mensajes[0]["ID"]).json()[
                    "Text"
                ]
                return re.search(r"(?m)^([\w-]+\.[\w-]+\.[\w-]+)\s*$", cuerpo).group(1)
            time.sleep(0.1)
    pytest.fail("No llegó correo de recuperación.")


def test_permiso_diferenciado(cliente, usuario_prueba):
    uid = registrar(cliente, usuario_prueba)
    datos = {"nombre": f"QA-{uuid4().hex[:10]}"}
    assert cliente.post("/generos", json=datos).status_code == 401
    cab = iniciar(cliente, usuario_prueba)
    assert cliente.post("/generos", headers=cab, json=datos).status_code == 403
    assert cliente.get("/usuarios", headers=cab).status_code == 403
    promover(uid)
    resultado = cliente.post("/generos", headers=cab, json=datos)
    assert resultado.status_code == 201
    gid = resultado.json()["id"]
    assert cliente.get(f"/generos/{gid}").json()["nombre"] == datos["nombre"]
    assert cliente.delete(f"/generos/{gid}", headers=cab).status_code == 204


def test_negocio_rotacion_y_logout(cliente, usuario_prueba):
    uid = registrar(cliente, usuario_prueba)
    cab = iniciar(cliente, usuario_prueba)
    promover(uid)
    assert cliente.get("/auth/me", headers=cab).json()["usuario_id"] == uid
    genero = cliente.post(
        "/generos", headers=cab, json={"nombre": f"QA-{uuid4().hex[:8]}"}
    ).json()
    pelicula_datos = {
        "titulo": f"Película {genero['id']}",
        "sinopsis": "Una sinopsis de prueba.",
        "anio_estreno": 2014,
        "duracion_min": 110,
        "director": "Dirección QA",
        "clasificacion": "TP",
        "genero_id": genero["id"],
    }
    pelicula = cliente.post("/peliculas", headers=cab, json=pelicula_datos)
    assert pelicula.status_code == 201, pelicula.text
    pid = pelicula.json()["id"]
    resena_datos = {
        "usuario_id": uid,
        "pelicula_id": pid,
        "puntuacion": 9,
        "titulo": "Una buena película",
        "comentario": "Comentario de prueba.",
    }
    resena = cliente.post("/resenas", headers=cab, json=resena_datos)
    assert resena.status_code == 201, resena.text
    assert cliente.post("/resenas", headers=cab, json=resena_datos).status_code == 409
    rid = resena.json()["id"]
    assert cliente.get(f"/resenas/{rid}").json()["puntuacion"] == 9
    assert (
        cliente.get("/peliculas", params={"genero_id": genero["id"]}).status_code == 200
    )
    assert cliente.get(f"/peliculas/{pid}/resenas").status_code == 200
    assert (
        cliente.put(
            f"/resenas/{rid}",
            headers=cab,
            json={
                "puntuacion": 8,
                "titulo": "Título editado",
                "comentario": "Otro comentario de prueba.",
            },
        ).status_code
        == 200
    )
    assert cliente.delete(f"/resenas/{rid}", headers=cab).status_code == 204
    assert (
        cliente.put(f"/peliculas/{pid}", headers=cab, json=pelicula_datos).status_code
        == 200
    )
    assert cliente.delete(f"/peliculas/{pid}", headers=cab).status_code == 204
    assert cliente.delete(f"/generos/{genero['id']}", headers=cab).status_code == 204
    assert (
        cliente.post(
            "/auth/refresh", headers={"origin": "https://ajeno.example"}
        ).status_code
        == 403
    )
    assert cliente.post("/auth/refresh").status_code == 200
    assert cliente.post("/auth/logout").status_code == 204
    assert cliente.post("/auth/refresh").status_code == 401


def test_recuperacion_por_correo_y_revocacion(cliente, usuario_prueba):
    registrar(cliente, usuario_prueba)
    cab = iniciar(cliente, usuario_prueba)
    login = {k: usuario_prueba[k] for k in ("email", "password")}
    ruta = "/auth/recuperacion"
    sin_cuenta = cliente.post(ruta, json={"email": "nadie-en-qa@example.com"})
    conocida = cliente.post(ruta, json={"email": login["email"]})
    assert sin_cuenta.json() == conocida.json()
    assert conocida.status_code == sin_cuenta.status_code == 202
    token = recuperar_correo(login["email"])
    caso = {"token": token, "password": "Una nueva contraseña 42"}
    assert (
        cliente.post("/auth/restablecer", json=caso | {"usuario_id": 1}).status_code
        == 422
    )
    assert (
        cliente.post("/auth/restablecer", json=caso | {"token": "falso"}).status_code
        == 401
    )
    assert (
        cliente.post(
            "/auth/restablecer", json=caso | {"password": login["password"]}
        ).status_code
        == 400
    )
    assert cliente.post("/auth/restablecer", json=caso).status_code == 204
    assert cliente.post("/auth/restablecer", json=caso).status_code == 401
    assert cliente.get("/auth/me", headers=cab).status_code == 401
    assert cliente.post("/auth/refresh").status_code == 401
    assert cliente.post("/auth/login", json=login).status_code == 401
    assert iniciar(cliente, login | {"password": caso["password"]})


def test_crud_de_perfiles_esta_restringido(cliente, usuario_prueba):
    uid = registrar(cliente, usuario_prueba)
    cab = iniciar(cliente, usuario_prueba)
    promover(uid)
    nombre = f"perfil-{uuid4().hex}"
    datos = {"nombre_usuario": nombre, "email": f"{nombre}@example.com"}
    creado = cliente.post("/usuarios", headers=cab, json=datos)
    assert creado.status_code == 201
    perfil = creado.json()
    assert (
        cliente.get(f"/usuarios/{perfil['id']}", headers=cab).json()["email"]
        == datos["email"]
    )
    assert (
        cliente.get(
            "/usuarios", headers=cab, params={"pagina": 1, "limite": 2}
        ).status_code
        == 200
    )
    cambio = cliente.put(
        f"/usuarios/{perfil['id']}", headers=cab, json=datos | {"activo": False}
    )
    assert cambio.status_code == 200 and cambio.json()["activo"] is False
    assert cliente.delete(f"/usuarios/{perfil['id']}", headers=cab).status_code == 204
    assert cliente.get(f"/usuarios/{perfil['id']}", headers=cab).status_code == 404


def test_salud_de_db_migrada(cliente):
    live = cliente.get("/health/live")
    ready = cliente.get("/health/ready")
    assert live.status_code == ready.status_code == 200
    assert live.json() == ready.json()
    assert isinstance(live.json()["revision"], str)
