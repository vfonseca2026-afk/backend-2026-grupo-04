from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, Response

from application.services.recuperacion_service import RecuperacionService
from domain.auth import NoAutenticado
from infrastructure.repositories.auth_repository import AuthRepository
from infrastructure.security.correo import enviar_recuperacion
from presentation.dependencies import SessionDep
from presentation.schemas.dtos.auth_dto import (
    AccessDTO,
    IdentidadDTO,
    LoginDTO,
    RecuperacionAceptadaDTO,
    RegistroDTO,
    RestablecerDTO,
    SolicitarRecuperacionDTO,
)
from presentation.security.acceso import AuthDep, IdentidadDep
from presentation.security.sesion_http import (
    COOKIE,
    exigir_origen,
    poner_cookie,
    quitar_cookie,
)

RefreshCookie = Annotated[str | None, Cookie(alias=COOKIE)]

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post(
    "/registro",
    status_code=201,
    response_model=IdentidadDTO,
    responses={409: {"description": "Nombre o correo en uso."}},
)
def registrar(datos: RegistroDTO, auth: AuthDep):
    return auth.registrar(
        datos.nombre_usuario, datos.email, datos.password.get_secret_value()
    )


@router.post(
    "/login",
    dependencies=[Depends(exigir_origen)],
    response_model=AccessDTO,
    responses={401: {"description": "Credenciales inválidas o acceso bloqueado."}},
)
def login(datos: LoginDTO, auth: AuthDep, response: Response):
    sesion = auth.login(datos.email, datos.password.get_secret_value())
    poner_cookie(response, sesion.refresh, sesion.max_age)
    response.headers["Cache-Control"] = "no-store"
    return AccessDTO(access_token=sesion.access)


@router.post(
    "/refresh",
    response_model=AccessDTO,
    dependencies=[Depends(exigir_origen)],
    responses={
        401: {"description": "Refresh inválido o revocado."},
        403: {"description": "Origen no autorizado."},
    },
)
def refresh(auth: AuthDep, response: Response, token: RefreshCookie = None):
    if not token:
        raise NoAutenticado()
    sesion = auth.refresh(token)
    poner_cookie(response, sesion.refresh, sesion.max_age)
    response.headers["Cache-Control"] = "no-store"
    return AccessDTO(access_token=sesion.access)


@router.post(
    "/logout",
    status_code=204,
    dependencies=[Depends(exigir_origen)],
    responses={403: {"description": "Origen no autorizado."}},
)
def logout(auth: AuthDep, token: RefreshCookie = None):
    if token:
        auth.logout(token)
    response = Response(status_code=204)
    quitar_cookie(response)
    return response


@router.get(
    "/me",
    response_model=IdentidadDTO,
    responses={401: {"description": "Bearer inválido o ausente."}},
)
def me(identidad: IdentidadDep):
    return identidad


def servicio_recuperacion(session: SessionDep) -> RecuperacionService:
    return RecuperacionService(AuthRepository(session))


RecuperacionDep = Annotated[RecuperacionService, Depends(servicio_recuperacion)]


@router.post("/recuperacion", status_code=202, response_model=RecuperacionAceptadaDTO)
def solicitar_recuperacion(
    datos: SolicitarRecuperacionDTO, servicio: RecuperacionDep, tareas: BackgroundTasks
):
    entrega = servicio.solicitar(datos.email)
    if entrega is not None:
        tareas.add_task(enviar_recuperacion, *entrega)
    return RecuperacionAceptadaDTO()


@router.post(
    "/restablecer",
    status_code=204,
    responses={
        400: {"description": "La contraseña nueva coincide con la actual."},
        401: {"description": "Permiso inválido, vencido o consumido."},
    },
)
def restablecer(datos: RestablecerDTO, servicio: RecuperacionDep):
    servicio.restablecer(
        datos.token.get_secret_value(), datos.password.get_secret_value()
    )
