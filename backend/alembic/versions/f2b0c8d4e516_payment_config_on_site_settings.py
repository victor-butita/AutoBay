"""payment config on site settings

Revision ID: f2b0c8d4e516
Revises: e1a9b7c3d405
Create Date: 2026-12-07
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f2b0c8d4e516"
down_revision: Union[str, None] = "e1a9b7c3d405"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_column(table: str, column: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return any(col["name"] == column for col in inspector.get_columns(table))


def upgrade() -> None:
    if not _has_column("site_settings", "payment_config"):
        with op.batch_alter_table("site_settings", schema=None) as batch_op:
            batch_op.add_column(sa.Column("payment_config", sa.JSON(), nullable=True))


def downgrade() -> None:
    if _has_column("site_settings", "payment_config"):
        with op.batch_alter_table("site_settings", schema=None) as batch_op:
            batch_op.drop_column("payment_config")
