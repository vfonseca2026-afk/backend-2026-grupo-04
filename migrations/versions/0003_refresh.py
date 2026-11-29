"""Persiste refresh opacos por familia."""

import sqlalchemy as sa
from alembic import op

revision = "0003_refresh"
down_revision = "0002_cuentas"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "refresh_tokens",
        sa.Column("huella", sa.String(64), primary_key=True),
        sa.Column(
            "usuario_id",
            sa.Integer,
            sa.ForeignKey("cuentas.usuario_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("familia", sa.Uuid, nullable=False),
        sa.Column("vence", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado", sa.Boolean, nullable=False),
        sa.Column("revocado", sa.Boolean, nullable=False),
    )
    op.create_index("ix_refresh_tokens_usuario_id", "refresh_tokens", ["usuario_id"])
    op.create_index("ix_refresh_tokens_familia", "refresh_tokens", ["familia"])


def downgrade():
    op.drop_table("refresh_tokens")
