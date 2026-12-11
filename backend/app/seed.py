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
    ("inventory.read", "View parts, tools, machinery and suppliers"),
    ("inventory.manage", "Manage catalogue, stock, tools/machinery status and suppliers"),
    ("inventory.issue", "Reserve and issue parts to job cards"),
    ("procurement.read", "View purchase orders and goods receipts"),
    ("procurement.manage", "Create purchase orders and receive goods"),
    ("invoices.read", "View invoices and revenue reports"),
    ("invoices.create", "Create invoices from jobs/quotations"),
    ("payments.create", "Collect cash/bank/M-Pesa payments"),
    ("analytics.read", "View operational analytics"),
    ("finance.read", "View monetary KPIs (collections, AR, revenue)"),
    ("audit.read", "View system audit logs"),
    ("portal.self", "Access own customer portal data"),
]

OPS_FRONT = [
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
    "appointments.read",
    "appointments.create",
    "appointments.update",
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
    "finance.read",
]

ROLE_PERMISSIONS = {
    "garage_owner": [code for code, _ in PERMISSIONS],
    "garage_admin": [
        "staff.read",
        "staff.create",
        "staff.update",
        "roles.manage",
        "site.manage",
        *OPS_FRONT,
        "quotations.create",
        "quotations.send",
        "quotations.approve",
        *INVENTORY_PERMS,
        *BILLING_PERMS,
        "analytics.read",
        "audit.read",
    ],
    "garage_manager": [
        "staff.read",
        "site.manage",
        *OPS_FRONT,
        "quotations.create",
        "quotations.send",
        "quotations.approve",
        *INVENTORY_PERMS,
        *BILLING_PERMS,
        "analytics.read",
        "audit.read",
    ],
    "service_advisor": [
        *OPS_FRONT,
        "quotations.create",
        "quotations.send",
        "quotations.approve",
        "inventory.read",
        "inventory.issue",
        "procurement.read",
        "invoices.read",
        "invoices.create",
        "payments.create",
        "analytics.read",
    ],
    "receptionist": [
        *OPS_FRONT,
        "quotations.read",
        "quotations.create",
        "quotations.send",
        "inventory.read",
        "analytics.read",
    ],
    "cashier": [
        "customers.read",
        "vehicles.read",
        "work_orders.read",
        "inventory.read",
        "inventory.manage",
        "inventory.issue",
        "procurement.read",
        "procurement.manage",
        *BILLING_PERMS,
        "analytics.read",
    ],
    "mechanic": [
        "vehicles.read",
        "work_orders.read",
        "work_orders.update",
        "quotations.read",
        "inventory.read",
        "inventory.issue",
        "appointments.read",
    ],
    "customer": ["portal.self", "vehicles.read"],
}

ROLES = [
    ("garage_owner", "Garage Owner", "Business owner with full garage control"),
    ("garage_admin", "Garage Administrator", "Office administrator with full module access"),
    ("garage_manager", "Garage Manager", "Full operational access across modules"),
    ("service_advisor", "Service Advisor", "Front-desk service consultant"),
    ("receptionist", "Receptionist", "Inquiries, vehicle reception and workflow visibility"),
    ("cashier", "Cashier", "POS, billing and inventory only"),
    ("mechanic", "Mechanic", "Workshop job cards and parts issue"),
    ("customer", "Customer", "Legacy portal user (bookings no longer require an account)"),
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
            else:
                permission.description = description
            permission_map[code] = permission

        role_map = {}
        for code, name, description in ROLES:
            role = db.scalar(select(Role).where(Role.code == code))
            if not role:
                role = Role(code=code, name=name, description=description, is_system=True)
                db.add(role)
                db.flush()
            else:
                role.name = name
                role.description = description
            desired = [permission_map[p] for p in ROLE_PERMISSIONS[code] if p in permission_map]
            role.permissions = desired
            role_map[code] = role

        seed_site_settings_if_needed(db)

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
                full_name="Amina Advisor",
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
                phone="+254711111111",
                full_name="Jane Customer",
                hashed_password=hash_password("ChangeMe123!"),
                is_active=True,
                is_staff=False,
                roles=[role_map["customer"]],
            )
            db.add(customer_user)
            db.flush()
            customer = Customer(
                user_id=customer_user.id,
                first_name="Jane",
                last_name="Customer",
                email=customer_email,
                phone="+254711111111",
            )
            db.add(customer)
        else:
            customer = db.scalar(select(Customer).where(Customer.user_id == customer_user.id))
            if customer and not customer.email:
                customer.email = customer_email

        supplier = db.scalar(select(Supplier).where(Supplier.name == "Nakuru Auto Spares"))
        if not supplier:
            supplier = Supplier(
                name="Nakuru Auto Spares",
                contact_name="Sales Desk",
                email="sales@nakuruautospares.example",
                phone="+254722000111",
                city="Nairobi",
            )
            db.add(supplier)
            db.flush()

        oil = db.scalar(select(Part).where(Part.sku == "OIL-5W30-4L"))
        if not oil:
            db.add(
                Part(
                    sku="OIL-5W30-4L",
                    name="Engine oil 5W-30 4L",
                    category="Lubricants",
                    item_kind="PART",
                    buy_price=Decimal("1800.00"),
                    sell_price=Decimal("2500.00"),
                    qty_on_hand=Decimal("24"),
                    min_level=Decimal("6"),
                    preferred_supplier_id=supplier.id if supplier else None,
                )
            )
        lift = db.scalar(select(Part).where(Part.sku == "BAY-LIFT-01"))
        if not lift:
            db.add(
                Part(
                    sku="BAY-LIFT-01",
                    name="Two-post lift Bay 1",
                    category="Machinery",
                    item_kind="MACHINERY",
                    operational_status="IN_SERVICE",
                    unit="unit",
                    buy_price=Decimal("0"),
                    sell_price=Decimal("0"),
                    qty_on_hand=Decimal("1"),
                    min_level=Decimal("0"),
                )
            )

        slot_count = db.scalar(select(AvailabilitySlot.id).limit(1))
        if not slot_count:
            owner = db.scalar(select(User).where(User.email == "owner@autobay.co.ke"))
            tomorrow = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
            for hour in (8, 10, 13, 15):
                start = tomorrow.replace(hour=hour)
                db.add(
                    AvailabilitySlot(
                        starts_at=start,
                        ends_at=start + timedelta(hours=1),
                        capacity=2,
                        label=f"Bay queue {hour:02d}:00",
                        status="OPEN",
                        created_by_id=owner.id if owner else None,
                    )
                )

        db.commit()
        logger.info("Demo seed complete")
        print("  owner@autobay.co.ke / ChangeMe123!")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_reference_data()
