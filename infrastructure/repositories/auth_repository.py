from sqlalchemy import select, update
from sqlalchemy.orm import Session

from infrastructure.models.cuenta_model import CuentaModel
from infrastructure.models.refresh_model import RefreshModel
from infrastructure.models.usuario_model import UsuarioModel


class AuthRepository:
    def __init__(self, session: Session):
        self.session = session

    def crear(self, nombre: str, identificador: str, password_hash: str) -> CuentaModel:
        perfil = UsuarioModel(nombre_usuario=nombre, email=identificador)
        self.session.add(perfil)
        self.session.flush()
        cuenta = CuentaModel(
            usuario_id=perfil.id,
            identificador=identificador,
            password_hash=password_hash,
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

    def nuevo_refresh(self, **datos):
        self.session.add(RefreshModel(**datos))

    def buscar_refresh(self, huella):
        usuario_id = self.session.scalar(
            select(RefreshModel.usuario_id).where(RefreshModel.huella == huella)
        )
        if usuario_id is None:
            return None
        fila = self.por_id(usuario_id, bloquear=True)
        if fila is None:
            return None
        token = self.session.get(RefreshModel, huella)
        return (*fila, token) if token is not None else None

    def revocar_familia(self, familia):
        self.session.execute(
            update(RefreshModel)
            .where(RefreshModel.familia == familia)
            .values(revocado=True)
        )

    def revocar_refresh_usuario(self, usuario_id):
        self.session.execute(
            update(RefreshModel)
            .where(RefreshModel.usuario_id == usuario_id)
            .values(revocado=True)
        )

    def guardar(self) -> None:
        self.session.commit()
