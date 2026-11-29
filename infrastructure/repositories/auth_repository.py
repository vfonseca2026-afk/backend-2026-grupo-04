from sqlalchemy import select
from sqlalchemy.orm import Session

from infrastructure.models.cuenta_model import CuentaModel
from infrastructure.models.usuario_model import UsuarioModel


class AuthRepository:
    def __init__(self, session: Session):
        self.session = session

    def crear(self, nombre: str, identificador: str, password_hash: str) -> CuentaModel:
        perfil = UsuarioModel(nombre_usuario=nombre, email=identificador)
        self.session.add(perfil)
        self.session.flush()
        cuenta = CuentaModel(
            usuario_id=perfil.id, identificador=identificador, password_hash=password_hash
        )
        self.session.add(cuenta)
        self.session.flush()
        return cuenta

    def por_identificador(self, identificador: str):
        consulta = self._cuenta().where(CuentaModel.identificador == identificador)
        return self.session.execute(consulta.with_for_update()).one_or_none()

    def por_id(self, usuario_id: int, *, bloquear: bool = False):
        consulta = self._cuenta().where(CuentaModel.usuario_id == usuario_id)
        if bloquear:
            consulta = consulta.with_for_update()
        return self.session.execute(consulta).one_or_none()

    @staticmethod
    def _cuenta():
        return select(CuentaModel, UsuarioModel).join(
            UsuarioModel, CuentaModel.usuario_id == UsuarioModel.id
        )

    def guardar(self) -> None:
        self.session.commit()
