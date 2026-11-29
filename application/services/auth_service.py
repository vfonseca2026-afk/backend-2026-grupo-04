from datetime import UTC, datetime, timedelta

from domain.auth import Identidad, NoAutenticado
from infrastructure.repositories.auth_repository import AuthRepository
from infrastructure.security.credenciales import (
    ACCESS_TTL,
    emitir_jwt,
    hash_password,
    verificar_jwt,
    verificar_password,
)

BLOQUEO = timedelta(minutes=15)
MAX_FALLOS = 5


class AuthService:
    def __init__(self, repo: AuthRepository):
        self.repo = repo

    def registrar(self, nombre: str, email: str, password: str) -> Identidad:
        cuenta = self.repo.crear(nombre, email.lower(), hash_password(password))
        identidad = Identidad(cuenta.usuario_id, cuenta.rol)
        self.repo.guardar()
        return identidad

    def login(self, email: str, password: str) -> str:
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
        access = self._access(cuenta, ahora)
        self.repo.guardar()
        return access

    def actual(self, token: str) -> Identidad:
        claims = verificar_jwt(token, "access", "ver")
        fila = self.repo.por_id(int(claims["sub"]))
        if fila is None:
            raise NoAutenticado()
        cuenta, perfil = fila
        if not perfil.activo or type(claims["ver"]) is not int or claims["ver"] != cuenta.version:
            raise NoAutenticado()
        return Identidad(cuenta.usuario_id, cuenta.rol)

    @staticmethod
    def _access(cuenta, ahora: datetime) -> str:
        return emitir_jwt(cuenta.usuario_id, "access", ahora + ACCESS_TTL, ver=cuenta.version)
