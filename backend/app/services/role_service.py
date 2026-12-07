from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ForbiddenError, NotFoundError, ValidationAppError
from app.models.role import Permission, Role
from app.models.user import User
from app.schemas.role import PermissionOut, RoleMatrixOut, RoleOut
from app.services.audit import write_audit


PROTECTED_OWNER_PERMS = {"system.admin", "staff.read", "staff.create", "staff.update", "roles.manage"}
PROTECTED_CUSTOMER_PERMS = {"portal.self"}


def _role_out(role: Role) -> RoleOut:
    return RoleOut(
        id=role.id,
        code=role.code,
        name=role.name,
        description=role.description,
        is_system=role.is_system,
        permission_codes=sorted(p.code for p in role.permissions),
    )


def get_matrix(db: Session) -> RoleMatrixOut:
    roles = db.scalars(
        select(Role).options(selectinload(Role.permissions)).order_by(Role.name.asc())
    ).all()
    permissions = db.scalars(select(Permission).order_by(Permission.code.asc())).all()
    return RoleMatrixOut(
        roles=[_role_out(role) for role in roles],
        permissions=[
            PermissionOut(id=p.id, code=p.code, description=p.description) for p in permissions
        ],
    )


def update_role_permissions(
    db: Session,
    role_id: int,
    permission_codes: List[str],
    *,
    actor: User,
) -> RoleOut:
    role = db.scalar(
        select(Role).options(selectinload(Role.permissions)).where(Role.id == role_id)
    )
    if not role:
        raise NotFoundError("Role not found")

    unique_codes = sorted(set(permission_codes))
    if not unique_codes:
        raise ValidationAppError("A role must keep at least one permission")

    perms = db.scalars(select(Permission).where(Permission.code.in_(unique_codes))).all()
    found = {p.code for p in perms}
    missing = set(unique_codes) - found
    if missing:
        raise NotFoundError(f"Unknown permissions: {', '.join(sorted(missing))}")

    if role.code == "garage_owner":
        missing_required = PROTECTED_OWNER_PERMS - found
        if missing_required:
            raise ForbiddenError(
                "Owner role must keep: " + ", ".join(sorted(missing_required))
            )
    if role.code == "customer":
        missing_required = PROTECTED_CUSTOMER_PERMS - found
        if missing_required:
            raise ForbiddenError("Customer role must keep portal.self")

    role.permissions = list(perms)
    write_audit(
        db,
        action="roles.matrix_updated",
        actor_user_id=actor.id,
        entity_type="role",
        entity_id=str(role.id),
        summary=f"Updated permissions for role {role.code}",
    )
    db.flush()
    return _role_out(role)
