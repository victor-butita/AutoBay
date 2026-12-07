"""site settings admin cms

Revision ID: e1a9b7c3d405
Revises: d8e2c1a4f903
Create Date: 2026-12-07
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e1a9b7c3d405"
down_revision: Union[str, None] = "d8e2c1a4f903"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(name: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return name in inspector.get_table_names()


def upgrade() -> None:
    if _has_table("site_settings"):
        return
    op.create_table(
        "site_settings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("public_config", sa.JSON(), nullable=False),
        sa.Column("email_host", sa.String(length=255), nullable=True),
        sa.Column("email_port", sa.Integer(), nullable=True),
        sa.Column("email_username", sa.String(length=255), nullable=True),
        sa.Column("email_password", sa.Text(), nullable=True),
        sa.Column("email_from_name", sa.String(length=150), nullable=True),
        sa.Column("email_from_address", sa.String(length=255), nullable=True),
        sa.Column("email_use_tls", sa.Boolean(), nullable=False),
        sa.Column("email_enabled", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_site_settings")),
    )


def downgrade() -> None:
    if _has_table("site_settings"):
        op.drop_table("site_settings")
