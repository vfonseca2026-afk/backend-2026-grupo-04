"""Agrega identidades de acceso separadas del perfil de usuario."""

import sqlalchemy as sa
from alembic import op

revision = "0002_cuentas"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "cuentas",
        sa.Column(
            "usuario_id",
            sa.Integer,
            sa.ForeignKey("usuarios.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("identificador", sa.String(254), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("rol", sa.String(20), nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("fallos", sa.Integer, nullable=False),
        sa.Column("bloqueada_hasta", sa.DateTime(timezone=True)),
    )


def downgrade():
    op.drop_table("cuentas")
