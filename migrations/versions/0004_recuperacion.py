"""Registra la solicitud y el permiso de recuperación vigente por cuenta."""

import sqlalchemy as sa
from alembic import op

revision = "0004_recuperacion"
down_revision = "0003_refresh"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("cuentas", sa.Column("recuperacion_jti", sa.String(32)))
    op.add_column(
        "cuentas", sa.Column("recuperacion_solicitada", sa.DateTime(timezone=True))
    )


def downgrade():
    op.drop_column("cuentas", "recuperacion_solicitada")
    op.drop_column("cuentas", "recuperacion_jti")
