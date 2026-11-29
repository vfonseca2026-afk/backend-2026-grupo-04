from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

RECURSOS = Path(__file__).resolve().parents[1] / "cuenta"
router = APIRouter(include_in_schema=False)


@router.get("/cuenta")
def cuenta():
    return pagina(RECURSOS / "index.html")


@router.get("/catalogo")
def catalogo():
    return pagina(RECURSOS.parent / "catalogo" / "index.html")


def pagina(archivo: Path):
    return FileResponse(
        archivo,
        headers={
            "Cache-Control": "no-store",
            "Content-Security-Policy": (
                "default-src 'none'; script-src 'self'; style-src 'self'; "
                "img-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; "
                "frame-ancestors 'none'"
            ),
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/cuenta/recursos/estilo.css")
def estilo():
    return FileResponse(RECURSOS / "estilo.css", media_type="text/css")


@router.get("/cuenta/recursos/acceso.js")
def acceso():
    return FileResponse(RECURSOS / "acceso.js", media_type="text/javascript")
