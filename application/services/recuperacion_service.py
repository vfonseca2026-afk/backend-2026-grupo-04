from datetime import UTC, datetime, timedelta
from uuid import uuid4

from domain.auth import ContratoAuthError, NoAutenticado
from infrastructure.repositories.auth_repository import AuthRepository
from infrastructure.security.credenciales import (
    emitir_jwt,
    hash_password,
    verificar_jwt,
    verificar_password,
)

RESET_TTL = timedelta(minutes=15)
INTERVALO_SOLICITUD = timedelta(minutes=1)


class RecuperacionService:
    def __init__(self, repo: AuthRepository):
        self.repo = repo

    def solicitar(self, email: str) -> tuple[str, str] | None:
        fila = self.repo.por_identificador(email.lower())
        if fila is None:
            return None
        cuenta, perfil = fila
        ahora = datetime.now(UTC)
        if not perfil.activo or (
            cuenta.recuperacion_solicitada
            and ahora - cuenta.recuperacion_solicitada < INTERVALO_SOLICITUD
        ):
            return None

        jti = uuid4().hex
        token = emitir_jwt(cuenta.usuario_id, "reset", ahora + RESET_TTL, jti=jti)
        cuenta.recuperacion_jti = jti
        cuenta.recuperacion_solicitada = ahora
        self.repo.guardar()
        return cuenta.identificador, token

    def restablecer(self, token: str, password: str) -> None:
        claims = verificar_jwt(token, "reset", "jti")
        fila = self.repo.por_id(int(claims["sub"]), bloquear=True)
        if fila is None:
            raise NoAutenticado()
        cuenta, perfil = fila
        if (
            not perfil.activo
            or not cuenta.recuperacion_jti
            or cuenta.recuperacion_jti != claims["jti"]
        ):
            raise NoAutenticado()
        if verificar_password(password, cuenta.password_hash):
            raise ContratoAuthError("Elige una contraseña distinta de la actual.")

        cuenta.password_hash = hash_password(password)
        cuenta.recuperacion_jti = None
        cuenta.version += 1
        cuenta.fallos = 0
        cuenta.bloqueada_hasta = None
        self.repo.revocar_refresh_usuario(cuenta.usuario_id)
        self.repo.guardar()
