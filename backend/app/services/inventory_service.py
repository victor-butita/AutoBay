from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional, Tuple

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, NotFoundError, ValidationAppError
from app.models.inventory import (
    GoodsReceipt,
    GoodsReceiptItem,
    Part,
    PartReservation,
    PurchaseOrder,
    PurchaseOrderItem,
    StockMovement,
    Supplier,
)
from app.models.user import User
from app.models.work_order import WorkOrder
from app.schemas.inventory import (
    GoodsReceiptCreate,
    GoodsReceiptItemOut,
    GoodsReceiptOut,
    PartCreate,
    PartListOut,
    PartOut,
    PartUpdate,
    PurchaseOrderCreate,
    PurchaseOrderItemOut,
    PurchaseOrderListOut,
    PurchaseOrderOut,
    ReservationCreate,
    ReservationIssueIn,
    ReservationListOut,
    ReservationOut,
    StockAdjustIn,
    StockMovementOut,
    SupplierCreate,
    SupplierListOut,
    SupplierOut,
    SupplierUpdate,
)
from app.services.audit import write_audit
from app.services import work_order_service

MONEY = Decimal("0.01")
QTY = Decimal("0.01")


def _money(value: Decimal) -> Decimal:
    return value.quantize(MONEY, rounding=ROUND_HALF_UP)


def _qty(value: Decimal) -> Decimal:
    return value.quantize(QTY, rounding=ROUND_HALF_UP)


def _part_out(part: Part) -> PartOut:
    available = _qty(part.qty_on_hand - part.qty_reserved)
    return PartOut(
        id=part.id,
        sku=part.sku,
        name=part.name,
        description=part.description,
        brand=part.brand,
        category=part.category,
        item_kind=getattr(part, "item_kind", None) or "PART",
        operational_status=getattr(part, "operational_status", None),
        unit=part.unit,
        buy_price=part.buy_price,
        sell_price=part.sell_price,
        qty_on_hand=part.qty_on_hand,
        qty_reserved=part.qty_reserved,
        qty_available=available,
        min_level=part.min_level,
        preferred_supplier_id=part.preferred_supplier_id,
        preferred_supplier_name=part.preferred_supplier.name if part.preferred_supplier else None,
        is_active=part.is_active,
        is_low_stock=available <= part.min_level,
        created_at=part.created_at,
        updated_at=part.updated_at,
    )


def _reservation_out(row: PartReservation) -> ReservationOut:
    return ReservationOut(
        id=row.id,
        part_id=row.part_id,
        work_order_id=row.work_order_id,
        quantity=row.quantity,
        qty_issued=row.qty_issued,
        qty_outstanding=_qty(row.quantity - row.qty_issued),
        status=row.status,
        notes=row.notes,
        created_at=row.created_at,
        part_sku=row.part.sku if row.part else None,
        part_name=row.part.name if row.part else None,
        job_card_number=row.work_order.job_card_number if row.work_order else None,
    )


def _po_out(po: PurchaseOrder) -> PurchaseOrderOut:
    return PurchaseOrderOut(
        id=po.id,
        po_number=po.po_number,
        supplier_id=po.supplier_id,
        status=po.status,
        currency=po.currency,
        notes=po.notes,
        ordered_at=po.ordered_at,
        expected_at=po.expected_at,
        created_by_id=po.created_by_id,
        subtotal=po.subtotal,
        total=po.total,
        created_at=po.created_at,
        updated_at=po.updated_at,
        supplier_name=po.supplier.name if po.supplier else None,
        items=[
            PurchaseOrderItemOut(
                id=item.id,
                part_id=item.part_id,
                description=item.description,
                quantity_ordered=item.quantity_ordered,
                quantity_received=item.quantity_received,
                unit_cost=item.unit_cost,
                line_total=item.line_total,
                part_sku=item.part.sku if item.part else None,
                part_name=item.part.name if item.part else None,
            )
            for item in po.items
        ],
    )


def _next_number(db: Session, model, field: str, prefix: str) -> str:
    year = datetime.now(timezone.utc).year
    full_prefix = f"{prefix}-{year}-"
    latest = db.scalar(
        select(getattr(model, field))
        .where(getattr(model, field).like(f"{full_prefix}%"))
        .order_by(model.id.desc())
        .limit(1)
    )
    seq = 1
    if latest:
        try:
            seq = int(str(latest).split("-")[-1]) + 1
        except ValueError:
            seq = 1
    return f"{full_prefix}{seq:05d}"


def _add_movement(
    db: Session,
    *,
    part: Part,
    movement_type: str,
    quantity: Decimal,
    actor: Optional[User],
    unit_cost: Optional[Decimal] = None,
    reference_type: Optional[str] = None,
    reference_id: Optional[str] = None,
    notes: Optional[str] = None,
) -> None:
    db.add(
        StockMovement(
            part_id=part.id,
            movement_type=movement_type,
            quantity=_qty(quantity),
            unit_cost=_money(unit_cost) if unit_cost is not None else None,
            reference_type=reference_type,
            reference_id=reference_id,
            notes=notes,
            created_by_id=actor.id if actor else None,
        )
    )


# --- Suppliers ---


def list_suppliers(db: Session, *, search: Optional[str] = None, visibility: str = "active") -> SupplierListOut:
    stmt = select(Supplier)
    count_stmt = select(func.count(Supplier.id))
    if search:
        term = f"%{search.strip()}%"
        filt = or_(Supplier.name.ilike(term), Supplier.phone.ilike(term), Supplier.city.ilike(term))
        stmt = stmt.where(filt)
        count_stmt = count_stmt.where(filt)
    from app.services.lifecycle import apply_is_active_visibility
    stmt, count_stmt = apply_is_active_visibility(stmt, count_stmt, Supplier.is_active, visibility)  # type: ignore[arg-type]
    total = db.scalar(count_stmt) or 0
    rows = db.scalars(stmt.order_by(Supplier.name)).all()
    return SupplierListOut(items=[SupplierOut.model_validate(r) for r in rows], total=total)


def create_supplier(db: Session, payload: SupplierCreate, *, actor: User) -> SupplierOut:
    row = Supplier(**payload.model_dump())
    db.add(row)
    db.flush()
    write_audit(db, action="supplier.created", actor_user_id=actor.id, entity_type="supplier", entity_id=str(row.id), summary=row.name)
    return SupplierOut.model_validate(row)


def update_supplier(db: Session, supplier_id: int, payload: SupplierUpdate, *, actor: User) -> SupplierOut:
    row = db.get(Supplier, supplier_id)
    if not row:
        raise NotFoundError("Supplier not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    write_audit(db, action="supplier.updated", actor_user_id=actor.id, entity_type="supplier", entity_id=str(row.id), summary=row.name)
    db.flush()
    return SupplierOut.model_validate(row)


# --- Parts ---


def list_parts(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 50,
    search: Optional[str] = None,
    low_stock_only: bool = False,
    visibility: str = "active",
) -> PartListOut:
    from app.services.lifecycle import apply_is_active_visibility

    stmt = select(Part).options(selectinload(Part.preferred_supplier))
    count_stmt = select(func.count(Part.id))
    if search:
        term = f"%{search.strip()}%"
        filt = or_(Part.sku.ilike(term), Part.name.ilike(term), Part.brand.ilike(term), Part.category.ilike(term))
        stmt = stmt.where(filt)
        count_stmt = count_stmt.where(filt)
    if low_stock_only:
        low_filt = (Part.qty_on_hand - Part.qty_reserved) <= Part.min_level
        stmt = stmt.where(low_filt)
        count_stmt = count_stmt.where(low_filt)
    stmt, count_stmt = apply_is_active_visibility(stmt, count_stmt, Part.is_active, visibility)  # type: ignore[arg-type]
    total = db.scalar(count_stmt) or 0
    rows = db.scalars(stmt.order_by(Part.name).offset((page - 1) * page_size).limit(page_size)).all()
    return PartListOut(items=[_part_out(r) for r in rows], total=total)


def get_part(db: Session, part_id: int) -> Part:
    part = db.scalar(select(Part).where(Part.id == part_id).options(selectinload(Part.preferred_supplier)))
    if not part:
        raise NotFoundError("Part not found")
    return part


def create_part(db: Session, payload: PartCreate, *, actor: User) -> PartOut:
    existing = db.scalar(select(Part).where(Part.sku == payload.sku.strip().upper()))
    if existing:
        raise ConflictError("SKU already exists")
    data = payload.model_dump(exclude={"opening_qty"})
    data["sku"] = payload.sku.strip().upper()
    data["buy_price"] = _money(payload.buy_price)
    data["sell_price"] = _money(payload.sell_price)
    data["min_level"] = _qty(payload.min_level)
    part = Part(**data, qty_on_hand=Decimal("0.00"), qty_reserved=Decimal("0.00"))
    db.add(part)
    db.flush()
    if payload.opening_qty and payload.opening_qty > 0:
        part.qty_on_hand = _qty(payload.opening_qty)
        _add_movement(
            db,
            part=part,
            movement_type="ADJUSTMENT",
            quantity=payload.opening_qty,
            actor=actor,
            unit_cost=payload.buy_price,
            notes="Opening stock",
        )
    write_audit(db, action="part.created", actor_user_id=actor.id, entity_type="part", entity_id=str(part.id), summary=part.sku)
    db.flush()
    return _part_out(get_part(db, part.id))


def update_part(db: Session, part_id: int, payload: PartUpdate, *, actor: User) -> PartOut:
    part = get_part(db, part_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        if key in {"buy_price", "sell_price"} and value is not None:
            value = _money(value)
        if key == "min_level" and value is not None:
            value = _qty(value)
        setattr(part, key, value)
    write_audit(db, action="part.updated", actor_user_id=actor.id, entity_type="part", entity_id=str(part.id), summary=part.sku)
    db.flush()
    return _part_out(get_part(db, part.id))


def adjust_stock(db: Session, part_id: int, payload: StockAdjustIn, *, actor: User) -> PartOut:
    part = get_part(db, part_id)
    qty = _qty(payload.quantity)
    if qty == 0:
        raise ValidationAppError("Adjustment quantity cannot be zero")
    new_on_hand = _qty(part.qty_on_hand + qty)
    if new_on_hand < part.qty_reserved:
        raise ConflictError("Adjustment would leave on-hand below reserved quantity")
    if new_on_hand < 0:
        raise ConflictError("Insufficient stock for adjustment")
    part.qty_on_hand = new_on_hand
    _add_movement(
        db,
        part=part,
        movement_type="ADJUSTMENT",
        quantity=qty,
        actor=actor,
        unit_cost=payload.unit_cost,
        notes=payload.notes,
    )
    write_audit(db, action="stock.adjusted", actor_user_id=actor.id, entity_type="part", entity_id=str(part.id), summary=f"{part.sku} {qty:+}")
    db.flush()
    return _part_out(get_part(db, part.id))


def list_movements(db: Session, *, part_id: Optional[int] = None, limit: int = 50) -> List[StockMovementOut]:
    stmt = select(StockMovement).options(selectinload(StockMovement.part)).order_by(StockMovement.id.desc()).limit(limit)
    if part_id:
        stmt = stmt.where(StockMovement.part_id == part_id)
    rows = db.scalars(stmt).all()
    return [
        StockMovementOut(
            id=r.id,
            part_id=r.part_id,
            movement_type=r.movement_type,
            quantity=r.quantity,
            unit_cost=r.unit_cost,
            reference_type=r.reference_type,
            reference_id=r.reference_id,
            notes=r.notes,
            created_by_id=r.created_by_id,
            created_at=r.created_at,
            part_sku=r.part.sku if r.part else None,
            part_name=r.part.name if r.part else None,
        )
        for r in rows
    ]


# --- Reservations / issue to jobs ---


def list_reservations_for_job(db: Session, work_order_id: int) -> ReservationListOut:
    work_order_service.get_work_order(db, work_order_id)
    rows = db.scalars(
        select(PartReservation)
        .where(PartReservation.work_order_id == work_order_id)
        .options(selectinload(PartReservation.part), selectinload(PartReservation.work_order))
        .order_by(PartReservation.id.desc())
    ).all()
    return ReservationListOut(items=[_reservation_out(r) for r in rows])


def reserve_part(db: Session, work_order_id: int, payload: ReservationCreate, *, actor: User) -> ReservationOut:
    work_order = work_order_service.get_work_order(db, work_order_id)
    if work_order.status in {"CANCELLED", "COLLECTED"}:
        raise ConflictError("Cannot reserve parts on a closed job")
    part = get_part(db, payload.part_id)
    qty = _qty(payload.quantity)
    available = _qty(part.qty_on_hand - part.qty_reserved)
    if qty > available:
        raise ConflictError(f"Only {available} available for {part.sku}")
    part.qty_reserved = _qty(part.qty_reserved + qty)
    reservation = PartReservation(
        part_id=part.id,
        work_order_id=work_order_id,
        quantity=qty,
        qty_issued=Decimal("0.00"),
        status="RESERVED",
        notes=payload.notes,
        created_by_id=actor.id,
    )
    db.add(reservation)
    db.flush()
    _add_movement(
        db,
        part=part,
        movement_type="RESERVE",
        quantity=qty,
        actor=actor,
        reference_type="work_order",
        reference_id=str(work_order_id),
        notes=payload.notes,
    )
    write_audit(
        db,
        action="part.reserved",
        actor_user_id=actor.id,
        entity_type="part_reservation",
        entity_id=str(reservation.id),
        summary=f"{part.sku} x {qty} → {work_order.job_card_number}",
    )
    db.flush()
    row = db.scalar(
        select(PartReservation)
        .where(PartReservation.id == reservation.id)
        .options(selectinload(PartReservation.part), selectinload(PartReservation.work_order))
    )
    return _reservation_out(row)


def issue_reservation(
    db: Session,
    reservation_id: int,
    payload: ReservationIssueIn,
    *,
    actor: User,
) -> ReservationOut:
    reservation = db.scalar(
        select(PartReservation)
        .where(PartReservation.id == reservation_id)
        .options(
            selectinload(PartReservation.part),
            selectinload(PartReservation.work_order),
        )
    )
    if not reservation:
        raise NotFoundError("Reservation not found")
    if reservation.status not in {"RESERVED", "PARTIAL"}:
        raise ConflictError("Reservation is not open for issue")
    outstanding = _qty(reservation.quantity - reservation.qty_issued)
    qty = _qty(payload.quantity) if payload.quantity is not None else outstanding
    if qty <= 0 or qty > outstanding:
        raise ValidationAppError(f"Issue quantity must be between 0 and {outstanding}")
    part = reservation.part
    if qty > part.qty_on_hand:
        raise ConflictError("Insufficient on-hand stock to issue")
    if qty > part.qty_reserved:
        raise ConflictError("Reserved quantity mismatch")

    part.qty_on_hand = _qty(part.qty_on_hand - qty)
    part.qty_reserved = _qty(part.qty_reserved - qty)
    reservation.qty_issued = _qty(reservation.qty_issued + qty)
    reservation.status = "ISSUED" if reservation.qty_issued >= reservation.quantity else "PARTIAL"

    _add_movement(
        db,
        part=part,
        movement_type="ISSUE",
        quantity=-qty,
        actor=actor,
        unit_cost=part.buy_price,
        reference_type="work_order",
        reference_id=str(reservation.work_order_id),
        notes=f"Issued against reservation #{reservation.id}",
    )
    write_audit(
        db,
        action="part.issued",
        actor_user_id=actor.id,
        entity_type="part_reservation",
        entity_id=str(reservation.id),
        summary=f"Issued {qty} of {part.sku}",
    )
    db.flush()
    return _reservation_out(reservation)


def release_reservation(db: Session, reservation_id: int, *, actor: User) -> ReservationOut:
    reservation = db.scalar(
        select(PartReservation)
        .where(PartReservation.id == reservation_id)
        .options(selectinload(PartReservation.part), selectinload(PartReservation.work_order))
    )
    if not reservation:
        raise NotFoundError("Reservation not found")
    outstanding = _qty(reservation.quantity - reservation.qty_issued)
    if outstanding <= 0:
        raise ConflictError("Nothing left to release")
    part = reservation.part
    part.qty_reserved = _qty(part.qty_reserved - outstanding)
    reservation.quantity = reservation.qty_issued
    reservation.status = "ISSUED" if reservation.qty_issued > 0 else "RELEASED"
    if reservation.qty_issued == 0:
        reservation.status = "RELEASED"
    _add_movement(
        db,
        part=part,
        movement_type="RELEASE",
        quantity=-outstanding,
        actor=actor,
        reference_type="work_order",
        reference_id=str(reservation.work_order_id),
        notes=f"Released reservation #{reservation.id}",
    )
    write_audit(
        db,
        action="part.released",
        actor_user_id=actor.id,
        entity_type="part_reservation",
        entity_id=str(reservation.id),
        summary=f"Released {outstanding} of {part.sku}",
    )
    db.flush()
    return _reservation_out(reservation)


# --- Purchase orders / GRN ---


def list_purchase_orders(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 50,
    status: Optional[str] = None,
) -> PurchaseOrderListOut:
    stmt = select(PurchaseOrder).options(
        selectinload(PurchaseOrder.supplier),
        selectinload(PurchaseOrder.items).selectinload(PurchaseOrderItem.part),
    )
    count_stmt = select(func.count(PurchaseOrder.id))
    if status:
        status_key = status.strip().upper()
        stmt = stmt.where(PurchaseOrder.status == status_key)
        count_stmt = count_stmt.where(PurchaseOrder.status == status_key)
    total = db.scalar(count_stmt) or 0
    rows = db.scalars(
        stmt.order_by(PurchaseOrder.id.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return PurchaseOrderListOut(items=[_po_out(r) for r in rows], total=total)


def cancel_purchase_order(db: Session, po_id: int, *, actor: User) -> PurchaseOrderOut:
    po = get_purchase_order(db, po_id)
    if po.status in {"RECEIVED", "CANCELLED", "CLOSED"}:
        raise ConflictError("Only open purchase orders can be cancelled")
    if any(_qty(i.quantity_received) > 0 for i in po.items):
        raise ConflictError("Cannot cancel a PO that already has receipts — receive remaining or leave as PARTIAL")
    po.status = "CANCELLED"
    write_audit(
        db,
        action="po.cancelled",
        actor_user_id=actor.id,
        entity_type="purchase_order",
        entity_id=str(po.id),
        summary=po.po_number,
    )
    db.flush()
    return _po_out(get_purchase_order(db, po.id))


def email_purchase_order(db: Session, po_id: int, *, actor: User) -> PurchaseOrderOut:
    from app.services.notifications import send_purchase_order_email

    po = get_purchase_order(db, po_id)
    if po.status in {"CANCELLED", "CLOSED"}:
        raise ConflictError("Cannot email a cancelled purchase order")
    supplier = po.supplier
    if not supplier or not supplier.email:
        raise ValidationAppError("Supplier has no email address — add one on Inventory → Suppliers")
    expected = po.expected_at.isoformat() if po.expected_at else None
    lines = [
        f"{(i.part.sku if i.part else 'SKU')} · {i.description} × {i.quantity_ordered} @ {i.unit_cost} = {i.line_total}"
        for i in po.items
    ]
    send_purchase_order_email(
        to_email=supplier.email,
        supplier_name=supplier.name,
        po_number=po.po_number,
        currency=po.currency,
        total=f"{po.total:,.2f}",
        expected_at=expected,
        notes=po.notes,
        lines=lines,
    )
    write_audit(
        db,
        action="po.emailed",
        actor_user_id=actor.id,
        entity_type="purchase_order",
        entity_id=str(po.id),
        summary=f"{po.po_number} → {supplier.email}",
    )
    db.flush()
    return _po_out(po)


def get_purchase_order(db: Session, po_id: int) -> PurchaseOrder:
    po = db.scalar(
        select(PurchaseOrder)
        .where(PurchaseOrder.id == po_id)
        .options(
            selectinload(PurchaseOrder.supplier),
            selectinload(PurchaseOrder.items).selectinload(PurchaseOrderItem.part),
        )
    )
    if not po:
        raise NotFoundError("Purchase order not found")
    return po


def create_purchase_order(db: Session, payload: PurchaseOrderCreate, *, actor: User) -> PurchaseOrderOut:
    supplier = db.get(Supplier, payload.supplier_id)
    if not supplier:
        raise NotFoundError("Supplier not found")
    items: List[PurchaseOrderItem] = []
    subtotal = Decimal("0.00")
    for line in payload.items:
        part = get_part(db, line.part_id)
        line_total = _money(_qty(line.quantity_ordered) * _money(line.unit_cost))
        subtotal += line_total
        items.append(
            PurchaseOrderItem(
                part_id=part.id,
                description=line.description or part.name,
                quantity_ordered=_qty(line.quantity_ordered),
                quantity_received=Decimal("0.00"),
                unit_cost=_money(line.unit_cost),
                line_total=line_total,
            )
        )
    po = PurchaseOrder(
        po_number=_next_number(db, PurchaseOrder, "po_number", "PO"),
        supplier_id=supplier.id,
        status="ORDERED",
        notes=payload.notes,
        expected_at=payload.expected_at,
        ordered_at=datetime.now(timezone.utc),
        created_by_id=actor.id,
        subtotal=_money(subtotal),
        total=_money(subtotal),
        items=items,
    )
    db.add(po)
    db.flush()
    write_audit(db, action="po.created", actor_user_id=actor.id, entity_type="purchase_order", entity_id=str(po.id), summary=po.po_number)
    return _po_out(get_purchase_order(db, po.id))


def receive_goods(db: Session, po_id: int, payload: GoodsReceiptCreate, *, actor: User) -> GoodsReceiptOut:
    po = get_purchase_order(db, po_id)
    if po.status in {"CANCELLED", "CLOSED"}:
        raise ConflictError("Purchase order is closed")
    grn = GoodsReceipt(
        grn_number=_next_number(db, GoodsReceipt, "grn_number", "GRN"),
        purchase_order_id=po.id,
        received_at=datetime.now(timezone.utc),
        notes=payload.notes,
        received_by_id=actor.id,
    )
    db.add(grn)
    db.flush()

    for line in payload.items:
        po_item = next((i for i in po.items if i.id == line.purchase_order_item_id), None)
        if not po_item:
            raise ValidationAppError(f"PO line {line.purchase_order_item_id} not found")
        qty = _qty(line.quantity_received)
        remaining = _qty(po_item.quantity_ordered - po_item.quantity_received)
        if qty > remaining:
            raise ConflictError(f"Cannot receive more than remaining {remaining} for {po_item.description}")
        po_item.quantity_received = _qty(po_item.quantity_received + qty)
        part = get_part(db, po_item.part_id)
        part.qty_on_hand = _qty(part.qty_on_hand + qty)
        if po_item.unit_cost > 0:
            part.buy_price = po_item.unit_cost
        db.add(
            GoodsReceiptItem(
                goods_receipt_id=grn.id,
                purchase_order_item_id=po_item.id,
                part_id=part.id,
                quantity_received=qty,
                unit_cost=po_item.unit_cost,
            )
        )
        _add_movement(
            db,
            part=part,
            movement_type="RECEIPT",
            quantity=qty,
            actor=actor,
            unit_cost=po_item.unit_cost,
            reference_type="purchase_order",
            reference_id=str(po.id),
            notes=f"GRN {grn.grn_number}",
        )

    if all(i.quantity_received >= i.quantity_ordered for i in po.items):
        po.status = "RECEIVED"
    else:
        po.status = "PARTIAL"

    write_audit(db, action="grn.created", actor_user_id=actor.id, entity_type="goods_receipt", entity_id=str(grn.id), summary=grn.grn_number)
    db.flush()
    grn = db.scalar(
        select(GoodsReceipt).where(GoodsReceipt.id == grn.id).options(selectinload(GoodsReceipt.items))
    )
    return GoodsReceiptOut(
        id=grn.id,
        grn_number=grn.grn_number,
        purchase_order_id=grn.purchase_order_id,
        received_at=grn.received_at,
        notes=grn.notes,
        received_by_id=grn.received_by_id,
        items=[GoodsReceiptItemOut.model_validate(i) for i in grn.items],
    )


def archive_parts(db: Session, ids: list[int], *, actor: User, active: bool = False):
    from app.services.lifecycle import bulk_set_active
    return bulk_set_active(db, model=Part, ids=ids, active=active, actor_user_id=actor.id, entity_type="part")


def archive_suppliers(db: Session, ids: list[int], *, actor: User, active: bool = False):
    from app.services.lifecycle import bulk_set_active
    return bulk_set_active(db, model=Supplier, ids=ids, active=active, actor_user_id=actor.id, entity_type="supplier")


def delete_part(db: Session, part_id: int, *, actor: User) -> None:
    part = get_part(db, part_id)
    if part.qty_on_hand and part.qty_on_hand > 0:
        raise ConflictError("Cannot delete a part with stock on hand. Archive instead.")
    if part.qty_reserved and part.qty_reserved > 0:
        raise ConflictError("Cannot delete a part with reserved stock. Archive instead.")
    write_audit(db, action="part.deleted", actor_user_id=actor.id, entity_type="part", entity_id=str(part_id), summary=part.sku)
    db.delete(part)
    db.flush()


def delete_parts(db: Session, ids: list[int], *, actor: User):
    from app.services.lifecycle import bulk_delete

    def _one(session: Session, entity_id: int) -> None:
        delete_part(session, entity_id, actor=actor)

    return bulk_delete(db, ids=ids, actor_user_id=actor.id, entity_type="part", delete_one=_one)


def delete_supplier(db: Session, supplier_id: int, *, actor: User) -> None:
    row = db.get(Supplier, supplier_id)
    if not row:
        raise NotFoundError("Supplier not found")
    write_audit(db, action="supplier.deleted", actor_user_id=actor.id, entity_type="supplier", entity_id=str(supplier_id), summary=row.name)
    db.delete(row)
    db.flush()


def delete_suppliers(db: Session, ids: list[int], *, actor: User):
    from app.services.lifecycle import bulk_delete

    def _one(session: Session, entity_id: int) -> None:
        delete_supplier(session, entity_id, actor=actor)

    return bulk_delete(db, ids=ids, actor_user_id=actor.id, entity_type="supplier", delete_one=_one)
