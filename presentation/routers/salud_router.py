import os

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from infrastructure.database import engine
from infrastructure.security.credenciales import clave_jwt

router = APIRouter(prefix="/health", tags=["Operación"])


@router.get("/live")
def live():
    return {"estado": "ok", "revision": os.getenv("APP_REVISION", "local")}


@router.get("/ready", responses={503: {"description": "La API aún no está lista."}})
def ready():
    try:
        clave_jwt()
        with engine.connect() as conn:
            conn.exec_driver_sql("select recuperacion_jti from cuentas limit 1")
    except (SQLAlchemyError, RuntimeError):
        return JSONResponse({"estado": "no_disponible"}, status_code=503)
    return live()
