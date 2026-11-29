from dataclasses import dataclass

from domain.exceptions import DomainError

MIN_PASSWORD = 12
MAX_PASSWORD = 128


class NoAutenticado(DomainError):
    codigo = "UNAUTHENTICATED"

    def __init__(self, mensaje: str = "Credenciales o token inválidos."):
        super().__init__(mensaje)


class SinPermiso(DomainError):
    codigo = "FORBIDDEN"


class ContratoAuthError(DomainError):
    codigo = "INVALID_AUTH_REQUEST"


@dataclass(frozen=True)
class Identidad:
    usuario_id: int
    rol: str

    def requerir_admin(self) -> None:
        if self.rol != "admin":
            raise SinPermiso("Esta operación requiere el rol admin.")

    def requerir_propietario(self, usuario_id: int) -> None:
        if self.usuario_id != usuario_id:
            self.requerir_admin()
