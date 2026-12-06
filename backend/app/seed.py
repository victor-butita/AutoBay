"""Seed roles, permissions and a default garage owner account."""

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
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
                full_name="AutoBay Owner",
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

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed_reference_data()
    print("Seed complete. Default owner: owner@autobay.co.ke / ChangeMe123!")
