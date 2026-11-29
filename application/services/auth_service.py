import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from domain.auth import Identidad, NoAutenticado
from infrastructure.repositories.auth_repository import AuthRepository
from infrastructure.security.credenciales import (
    ACCESS_TTL,
    emitir_jwt,
    hash_password,
    huella_token,
    verificar_jwt,
    verificar_password,
)

BLOQUEO = timedelta(minutes=15)
MAX_FALLOS = 5
REFRESH_TTL = timedelta(days=7)


@dataclass(frozen=True)
class SesionEmitida:
    access: str
    refresh: str
    max_age: int


class AuthService:
    def __init__(self, repo: AuthRepository):
        self.repo = repo

    def registrar(self, nombre: str, email: str, password: str) -> Identidad:
        cuenta = self.repo.crear(nombre, email.lower(), hash_password(password))
        identidad = Identidad(cuenta.usuario_id, cuenta.rol)
        self.repo.guardar()
        return identidad

    def login(self, email: str, password: str) -> SesionEmitida:
        ahora = datetime.now(UTC)
        fila = self.repo.por_identificador(email.lower())
        if fila is None:
            verificar_password(password, None)
            raise NoAutenticado()

        cuenta, perfil = fila
        if cuenta.bloqueada_hasta and cuenta.bloqueada_hasta > ahora:
            raise NoAutenticado()
        if cuenta.bloqueada_hasta:
            cuenta.fallos = 0
            cuenta.bloqueada_hasta = None
        if not verificar_password(password, cuenta.password_hash) or not perfil.activo:
            cuenta.fallos += 1
            if cuenta.fallos >= MAX_FALLOS:
                cuenta.bloqueada_hasta = ahora + BLOQUEO
            self.repo.guardar()
            raise NoAutenticado()

        cuenta.fallos = 0
        sesion = self._sesion(cuenta, uuid4(), ahora + REFRESH_TTL, ahora)
        self.repo.guardar()
        return sesion

    def refresh(self, token: str) -> SesionEmitida:
        ahora = datetime.now(UTC)
        fila = self.repo.buscar_refresh(huella_token(token))
        if fila is None:
            raise NoAutenticado()
        cuenta, perfil, anterior = fila
        if anterior.usado:
            self.repo.revocar_familia(anterior.familia)
            self.repo.guardar()
            raise NoAutenticado()
        if anterior.revocado or anterior.vence <= ahora or not perfil.activo:
            raise NoAutenticado()

        anterior.usado = True
        sesion = self._sesion(cuenta, anterior.familia, anterior.vence, ahora)
        self.repo.guardar()
        return sesion

    def logout(self, token: str) -> None:
        fila = self.repo.buscar_refresh(huella_token(token))
        if fila is not None:
            self.repo.revocar_familia(fila[2].familia)
            self.repo.guardar()

    def _sesion(self, cuenta, familia, vence, ahora) -> SesionEmitida:
        token = secrets.token_urlsafe(48)
        self.repo.nuevo_refresh(
            usuario_id=cuenta.usuario_id,
            familia=familia,
            huella=huella_token(token),
            vence=vence,
        )
        return SesionEmitida(
            self._access(cuenta, ahora), token, int((vence - ahora).total_seconds())
        )

    def actual(self, token: str) -> Identidad:
        claims = verificar_jwt(token, "access", "ver")
        fila = self.repo.por_id(int(claims["sub"]))
        if fila is None:
            raise NoAutenticado()
        cuenta, perfil = fila
        if (
            not perfil.activo
            or type(claims["ver"]) is not int
            or claims["ver"] != cuenta.version
        ):
            raise NoAutenticado()
        return Identidad(cuenta.usuario_id, cuenta.rol)

    @staticmethod
    def _access(cuenta, ahora: datetime) -> str:
        return emitir_jwt(
            cuenta.usuario_id, "access", ahora + ACCESS_TTL, ver=cuenta.version
        )
