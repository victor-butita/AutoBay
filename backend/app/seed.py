"""Seed roles, permissions and default accounts."""

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.customer import Customer
from app.models.role import Permission, Role
from app.models.user import User

PERMISSIONS = [
    ("system.admin", "Full system administration"),
    ("staff.read", "View staff accounts"),
    ("staff.create", "Create staff accounts"),
    ("staff.update", "Update staff accounts"),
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
    ("portal.self", "Access own customer portal data"),
]

ROLE_PERMISSIONS = {
    "garage_owner": [code for code, _ in PERMISSIONS],
    "garage_admin": [
        "staff.read",
        "staff.create",
        "staff.update",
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

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed_reference_data()
    print("Seed complete.")
    print("  owner@autobay.co.ke / ChangeMe123!")
    print("  advisor@autobay.co.ke / ChangeMe123!")
    print("  jane@example.com / ChangeMe123! (customer portal)")
