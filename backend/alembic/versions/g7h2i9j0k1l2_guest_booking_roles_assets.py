"""Guest booking support fields: part item_kind + operational_status.

Revision ID: g7h2i9j0k1l2
Revises: a3c7e9f1b204
Create Date: 2026-12-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "g7h2i9j0k1l2"
down_revision: Union[str, None] = "a3c7e9f1b204"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("parts") as batch:
        batch.add_column(sa.Column("item_kind", sa.String(length=20), nullable=False, server_default="PART"))
        batch.add_column(sa.Column("operational_status", sa.String(length=30), nullable=True))
        batch.create_index("ix_parts_item_kind", ["item_kind"])
        batch.create_index("ix_parts_operational_status", ["operational_status"])


def downgrade() -> None:
    with op.batch_alter_table("parts") as batch:
        batch.drop_index("ix_parts_operational_status")
        batch.drop_index("ix_parts_item_kind")
        batch.drop_column("operational_status")
        batch.drop_column("item_kind")
