import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import DEFAULT_ROLES, PERMISSIONS
from app.modules.rbac.models import MembershipRole, Permission, Role, RolePermission


def sync_permissions(db: Session) -> dict[str, Permission]:
    existing = {p.key: p for p in db.scalars(select(Permission))}
    for key, description in PERMISSIONS.items():
        if key not in existing:
            permission = Permission(key=key, description=description)
            db.add(permission)
            existing[key] = permission
    db.flush()
    return existing


def create_default_roles(db: Session, tenant_id: uuid.UUID) -> dict[str, Role]:
    permissions = sync_permissions(db)
    roles: dict[str, Role] = {}
    for role_name, permission_keys in DEFAULT_ROLES.items():
        role = Role(tenant_id=tenant_id, name=role_name)
        db.add(role)
        db.flush()
        for key in permission_keys:
            db.add(RolePermission(role_id=role.id, permission_id=permissions[key].id))
        roles[role_name] = role
    db.flush()
    return roles


def membership_permission_keys(db: Session, membership_id: uuid.UUID) -> set[str]:
    rows = db.execute(
        select(Permission.key)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(MembershipRole, MembershipRole.role_id == RolePermission.role_id)
        .where(MembershipRole.membership_id == membership_id)
    ).scalars()
    return set(rows)


def membership_role_names(db: Session, membership_id: uuid.UUID) -> list[str]:
    return list(
        db.execute(
            select(Role.name)
            .join(MembershipRole, MembershipRole.role_id == Role.id)
            .where(MembershipRole.membership_id == membership_id)
        ).scalars()
    )
