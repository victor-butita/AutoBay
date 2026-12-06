"""phase7 availability queues

Revision ID: c4f1a9e2b8d0
Revises: 8438e6b42b51
Create Date: 2026-12-06
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c4f1a9e2b8d0"
down_revision: Union[str, None] = "8438e6b42b51"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(name: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return name in inspector.get_table_names()


def _has_column(table: str, column: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return any(col["name"] == column for col in inspector.get_columns(table))


def upgrade() -> None:
    if not _has_table("availability_slots"):
        op.create_table(
            "availability_slots",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("capacity", sa.Integer(), nullable=False),
            sa.Column("service_category", sa.String(length=80), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False),
            sa.Column("label", sa.String(length=120), nullable=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("created_by_id", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["created_by_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_availability_slots")),
        )
        with op.batch_alter_table("availability_slots", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_availability_slots_starts_at"), ["starts_at"], unique=False)
            batch_op.create_index(batch_op.f("ix_availability_slots_ends_at"), ["ends_at"], unique=False)
            batch_op.create_index(batch_op.f("ix_availability_slots_status"), ["status"], unique=False)

    if not _has_column("appointments", "availability_slot_id"):
        with op.batch_alter_table("appointments", schema=None) as batch_op:
            batch_op.add_column(sa.Column("availability_slot_id", sa.Integer(), nullable=True))
            batch_op.create_index(
                batch_op.f("ix_appointments_availability_slot_id"),
                ["availability_slot_id"],
                unique=False,
            )
            batch_op.create_foreign_key(
                batch_op.f("fk_appointments_availability_slot_id_availability_slots"),
                "availability_slots",
                ["availability_slot_id"],
                ["id"],
            )


def downgrade() -> None:
    if _has_column("appointments", "availability_slot_id"):
        with op.batch_alter_table("appointments", schema=None) as batch_op:
            batch_op.drop_constraint(
                batch_op.f("fk_appointments_availability_slot_id_availability_slots"),
                type_="foreignkey",
            )
            batch_op.drop_index(batch_op.f("ix_appointments_availability_slot_id"))
            batch_op.drop_column("availability_slot_id")

    if _has_table("availability_slots"):
        with op.batch_alter_table("availability_slots", schema=None) as batch_op:
            batch_op.drop_index(batch_op.f("ix_availability_slots_status"))
            batch_op.drop_index(batch_op.f("ix_availability_slots_ends_at"))
            batch_op.drop_index(batch_op.f("ix_availability_slots_starts_at"))
        op.drop_table("availability_slots")
