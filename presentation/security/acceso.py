from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from application.services.auth_service import AuthService
from domain.auth import Identidad, NoAutenticado
from infrastructure.repositories.auth_repository import AuthRepository
from presentation.dependencies import SessionDep

_bearer = HTTPBearer(auto_error=False)


def servicio_auth(session: SessionDep) -> AuthService:
    return AuthService(AuthRepository(session))


AuthDep = Annotated[AuthService, Depends(servicio_auth)]


def identidad_actual(
    credencial: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    auth: AuthDep,
) -> Identidad:
    if credencial is None:
        raise NoAutenticado()
    return auth.actual(credencial.credentials)


IdentidadDep = Annotated[Identidad, Depends(identidad_actual)]


def exigir_admin(identidad: IdentidadDep) -> None:
    identidad.requerir_admin()


ERRORES_ACCESO = {
    401: {"description": "Falta un Bearer válido o la cuenta está inactiva."},
    403: {"description": "La cuenta no tiene permiso para esta operación."},
}
