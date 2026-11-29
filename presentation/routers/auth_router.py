from fastapi import APIRouter

from presentation.schemas.dtos.auth_dto import AccessDTO, IdentidadDTO, LoginDTO, RegistroDTO
from presentation.security.acceso import AuthDep, IdentidadDep

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/registro", status_code=201, response_model=IdentidadDTO, responses={409: {"description": "Nombre o correo en uso."}})
def registrar(datos: RegistroDTO, auth: AuthDep):
    return auth.registrar(datos.nombre_usuario, datos.email, datos.password.get_secret_value())


@router.post("/login", response_model=AccessDTO, responses={401: {"description": "Credenciales inválidas o acceso bloqueado."}})
def login(datos: LoginDTO, auth: AuthDep):
    return AccessDTO(access_token=auth.login(datos.email, datos.password.get_secret_value()))


@router.get("/me", response_model=IdentidadDTO, responses={401: {"description": "Bearer inválido o ausente."}})
def me(identidad: IdentidadDep):
    return identidad
