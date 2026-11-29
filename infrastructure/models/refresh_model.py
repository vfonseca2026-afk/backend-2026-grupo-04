from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.database import Base


class RefreshModel(Base):
    __tablename__ = "refresh_tokens"

    huella: Mapped[str] = mapped_column(String(64), primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("cuentas.usuario_id", ondelete="CASCADE"), index=True
    )
    familia: Mapped[UUID] = mapped_column(Uuid, index=True)
    vence: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    usado: Mapped[bool] = mapped_column(default=False)
    revocado: Mapped[bool] = mapped_column(default=False)
