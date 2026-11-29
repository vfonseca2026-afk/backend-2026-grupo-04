from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.database import Base


class CuentaModel(Base):
    __tablename__ = "cuentas"

    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True
    )
    identificador: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    rol: Mapped[str] = mapped_column(String(20), default="miembro")
    version: Mapped[int] = mapped_column(default=0)
    fallos: Mapped[int] = mapped_column(default=0)
    recuperacion_jti: Mapped[str | None] = mapped_column(String(32))
    recuperacion_solicitada: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    bloqueada_hasta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
