from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, utcnow

if TYPE_CHECKING:
    from app.models.billing import Invoice
    from app.models.customer import Customer
    from app.models.inventory import PartReservation
    from app.models.quotation import Quotation
    from app.models.user import User
    from app.models.vehicle import Vehicle


class WorkOrder(Base, TimestampMixin):
    __tablename__ = "work_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_card_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), nullable=False, index=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"), nullable=False, index=True)
    advisor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="RECEIVED", index=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    priority: Mapped[str] = mapped_column(String(20), nullable=False, default="NORMAL")
    service_category: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    reported_issue: Mapped[str] = mapped_column(Text, nullable=False)
    customer_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    customer_instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    odometer_in: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    fuel_level: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    exterior_condition: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    damage_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    belongings: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    inspection_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    diagnosis_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    internal_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    customer: Mapped["Customer"] = relationship()
    vehicle: Mapped["Vehicle"] = relationship()
    advisor: Mapped[Optional["User"]] = relationship()
    status_history: Mapped[List["WorkOrderStatusHistory"]] = relationship(
        back_populates="work_order",
        cascade="all, delete-orphan",
        order_by="WorkOrderStatusHistory.created_at",
    )
    quotations: Mapped[List["Quotation"]] = relationship(
        back_populates="work_order",
        cascade="all, delete-orphan",
        order_by="Quotation.version.desc()",
    )
    part_reservations: Mapped[List["PartReservation"]] = relationship(
        back_populates="work_order",
        cascade="all, delete-orphan",
    )
    invoices: Mapped[List["Invoice"]] = relationship(
        back_populates="work_order",
        cascade="all, delete-orphan",
    )


class WorkOrderStatusHistory(Base, TimestampMixin):
    __tablename__ = "work_order_status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    work_order_id: Mapped[int] = mapped_column(
        ForeignKey("work_orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    from_status: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    to_status: Mapped[str] = mapped_column(String(40), nullable=False)
    changed_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    work_order: Mapped[WorkOrder] = relationship(back_populates="status_history")
