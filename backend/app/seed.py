"""Seed roles, permissions and default accounts."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import logging

from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.appointment import AvailabilitySlot
from app.models.customer import Customer
from app.models.inventory import Part, Supplier
from app.models.role import Permission, Role
from app.models.user import User
from app.services.site_service import seed_site_settings_if_needed

logger = logging.getLogger("autobay.seed")

PERMISSIONS = [
    ("system.admin", "Full system administration"),
    ("staff.read", "View staff accounts"),
    ("staff.create", "Create staff accounts"),
    ("staff.update", "Update staff accounts"),
    ("roles.manage", "View and edit the role permission matrix"),
    ("site.manage", "Manage site branding, copy, offers and email settings"),
    ("customers.read", "View customers"),
    ("customers.create", "Create customers"),
    ("customers.update", "Update customers"),
    ("vehicles.read", "View vehicles"),
    ("vehicles.create", "Create vehicles"),
    ("vehicles.update", "Update vehicles"),
    ("work_orders.read", "View work orders and workshop board"),
    ("work_orders.create", "Create reception / job cards"),
    ("work_orders.update", "Update work order status and notes"),
    ("quotations.read", "View quotations"),
    ("quotations.create", "Create and edit draft quotations"),
    ("quotations.send", "Send quotations to customers"),
    ("quotations.approve", "Record customer quotation decisions (staff-assisted)"),
    ("appointments.read", "View appointments"),
    ("appointments.create", "Create appointments"),
    ("appointments.update", "Update appointments"),
    ("inventory.read", "View parts, stock and suppliers"),
    ("inventory.manage", "Manage parts catalogue, stock adjustments and suppliers"),
    ("inventory.issue", "Reserve and issue parts to job cards"),
    ("procurement.read", "View purchase orders and goods receipts"),
    ("procurement.manage", "Create purchase orders and receive goods"),
    ("invoices.read", "View invoices and revenue reports"),
    ("invoices.create", "Create invoices from jobs/quotations"),
    ("payments.create", "Collect cash/bank/M-Pesa payments"),
    ("analytics.read", "View analytics KPI packs and snapshots"),
    ("audit.read", "View system audit logs"),
    ("portal.self", "Access own customer portal data"),
]

INVENTORY_PERMS = [
    "inventory.read",
    "inventory.manage",
    "inventory.issue",
    "procurement.read",
    "procurement.manage",
]

BILLING_PERMS = [
    "invoices.read",
    "invoices.create",
    "payments.create",
]

ROLE_PERMISSIONS = {
    "garage_owner": [code for code, _ in PERMISSIONS],
    "garage_admin": [
        "staff.read",
        "staff.create",
        "staff.update",
        "roles.manage",
        "site.manage",
        "customers.read",
        "customers.create",
        "customers.update",
        "vehicles.read",
        "vehicles.create",
        "vehicles.update",
        "work_orders.read",
        "work_orders.create",
        "work_orders.update",
        "quotations.read",
        "quotations.create",
        "quotations.send",
        "quotations.approve",
        "appointments.read",
        "appointments.create",
        "appointments.update",
        *INVENTORY_PERMS,
        *BILLING_PERMS,
        "analytics.read",
        "audit.read",
    ],
    "service_advisor": [
        "customers.read",
        "customers.create",
        "customers.update",
        "vehicles.read",
        "vehicles.create",
        "vehicles.update",
        "work_orders.read",
        "work_orders.create",
        "work_orders.update",
        "quotations.read",
        "quotations.create",
        "quotations.send",
        "quotations.approve",
        "appointments.read",
        "appointments.create",
        "appointments.update",
        "inventory.read",
        "inventory.issue",
        "procurement.read",
        "invoices.read",
        "invoices.create",
        "payments.create",
        "analytics.read",
    ],
    "customer": ["portal.self", "vehicles.read"],
}

ROLES = [
    ("garage_owner", "Garage Owner", "Business owner with full garage control"),
    ("garage_admin", "Garage Administrator", "Office administrator"),
    ("service_advisor", "Service Advisor", "Front-desk service consultant"),
    ("customer", "Customer", "Vehicle owner portal user"),
]


def seed_reference_data() -> None:
    settings = get_settings()
    db = SessionLocal()
    try:
        permission_map = {}
        for code, description in PERMISSIONS:
            permission = db.scalar(select(Permission).where(Permission.code == code))
            if not permission:
                permission = Permission(code=code, description=description)
                db.add(permission)
                db.flush()
            permission_map[code] = permission

        role_map = {}
        for code, name, description in ROLES:
            role = db.scalar(select(Role).where(Role.code == code))
            if not role:
                role = Role(code=code, name=name, description=description, is_system=True)
                db.add(role)
                db.flush()
            desired = [permission_map[p] for p in ROLE_PERMISSIONS[code]]
            role.permissions = desired
            role_map[code] = role

        seed_site_settings_if_needed(db)

        # Always keep RBAC definitions current. Demo users/parts only in non-prod when enabled.
        allow_demo = settings.seed_demo_data and not settings.is_production
        if not allow_demo:
            db.commit()
            if settings.is_production:
                logger.info("Production seed: roles/permissions only (demo accounts skipped)")
            return

        owner_email = "owner@autobay.co.ke"
        owner = db.scalar(select(User).where(User.email == owner_email))
        if not owner:
            owner = User(
                email=owner_email,
                phone="+254700000001",
                full_name="Victor Owner",
                hashed_password=hash_password("ChangeMe123!"),
                is_active=True,
                is_staff=True,
                roles=[role_map["garage_owner"]],
            )
            db.add(owner)

        advisor_email = "advisor@autobay.co.ke"
        advisor = db.scalar(select(User).where(User.email == advisor_email))
        if not advisor:
            advisor = User(
                email=advisor_email,
                phone="+254700000002",
                full_name="Service Advisor",
                hashed_password=hash_password("ChangeMe123!"),
                is_active=True,
                is_staff=True,
                roles=[role_map["service_advisor"]],
            )
            db.add(advisor)

        customer_email = "jane@example.com"
        customer_user = db.scalar(select(User).where(User.email == customer_email))
        if not customer_user:
            customer_user = User(
                email=customer_email,
                phone="+254712345678",
                full_name="Jane Wanjiku",
                hashed_password=hash_password("ChangeMe123!"),
                is_active=True,
                is_staff=False,
                roles=[role_map["customer"]],
            )
            db.add(customer_user)
            db.flush()

        customer = db.scalar(select(Customer).where(Customer.user_id == customer_user.id))
        if not customer:
            customer = db.scalar(select(Customer).where(Customer.phone == "+254712345678"))
            if customer:
                customer.user_id = customer_user.id
                if not customer.email:
                    customer.email = customer_email
            else:
                customer = Customer(
                    user_id=customer_user.id,
                    first_name="Jane",
                    last_name="Wanjiku",
                    phone="+254712345678",
                    email=customer_email,
                    city="Nairobi",
                    segment="retail",
                )
                db.add(customer)

        supplier = db.scalar(select(Supplier).where(Supplier.name == "Nakuru Autospares"))
        if not supplier:
            supplier = Supplier(
                name="Nakuru Autospares",
                contact_name="Peter Kariuki",
                phone="+254711000111",
                email="sales@nakuruautospares.example",
                city="Nakuru",
                reliability_score=4,
            )
            db.add(supplier)
            db.flush()

        sample_parts = [
            ("BRK-PAD-F", "Front brake pad set", "Brakes", "Bosch", Decimal("4200"), Decimal("6200"), Decimal("12"), Decimal("4")),
            ("OIL-5W30-4L", "Engine oil 5W-30 4L", "Service", "Total", Decimal("2800"), Decimal("3800"), Decimal("24"), Decimal("6")),
            ("FIL-OIL-01", "Oil filter", "Service", "Mann", Decimal("450"), Decimal("850"), Decimal("30"), Decimal("8")),
            ("BAT-12V-70", "Battery 12V 70Ah", "Electrical", "Chloride", Decimal("9800"), Decimal("13500"), Decimal("4"), Decimal("2")),
        ]
        for sku, name, category, brand, buy, sell, qty, min_level in sample_parts:
            part = db.scalar(select(Part).where(Part.sku == sku))
            if not part:
                db.add(
                    Part(
                        sku=sku,
                        name=name,
                        category=category,
                        brand=brand,
                        buy_price=buy,
                        sell_price=sell,
                        qty_on_hand=qty,
                        qty_reserved=Decimal("0.00"),
                        min_level=min_level,
                        preferred_supplier_id=supplier.id,
                        unit="pcs",
                    )
                )

        existing_slots = db.scalar(select(AvailabilitySlot.id).limit(1))
        if not existing_slots:
            owner = db.scalar(select(User).where(User.email == "owner@autobay.co.ke"))
            day = (datetime.now(timezone.utc) + timedelta(days=1)).replace(
                hour=8, minute=0, second=0, microsecond=0
            )
            for hour, capacity, label in (
                (8, 2, "Morning bay queue"),
                (10, 2, "Mid-morning bay"),
                (13, 3, "Afternoon bay queue"),
                (15, 2, "Late afternoon bay"),
            ):
                starts = day.replace(hour=hour)
                db.add(
                    AvailabilitySlot(
                        starts_at=starts,
                        ends_at=starts + timedelta(hours=1),
                        capacity=capacity,
                        service_category="General service",
                        status="OPEN",
                        label=label,
                        created_by_id=owner.id if owner else None,
                    )
                )

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed_reference_data()
    print("Seed complete.")
    print("  owner@autobay.co.ke / ChangeMe123!")
    print("  advisor@autobay.co.ke / ChangeMe123!")
    print("  jane@example.com / ChangeMe123! (customer portal)")
