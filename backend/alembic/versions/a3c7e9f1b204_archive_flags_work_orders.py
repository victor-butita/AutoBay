"""archive flags on work orders

Revision ID: a3c7e9f1b204
Revises: f2b0c8d4e516
Create Date: 2026-12-07
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a3c7e9f1b204"
down_revision: Union[str, None] = "f2b0c8d4e516"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_column(table: str, column: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return any(col["name"] == column for col in inspector.get_columns(table))


def upgrade() -> None:
    if not _has_column("work_orders", "is_archived"):
        with op.batch_alter_table("work_orders", schema=None) as batch_op:
            batch_op.add_column(
                sa.Column("is_archived", sa.Boolean(), nullable=False, server_default=sa.false())
            )


def downgrade() -> None:
    if _has_column("work_orders", "is_archived"):
        with op.batch_alter_table("work_orders", schema=None) as batch_op:
            batch_op.drop_column("is_archived")
