import secrets
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound
from app.core.security import hash_password
from app.modules.rbac.models import MembershipRole, Role
from app.modules.users.models import Membership, User


def get_tenant_role(db: Session, tenant_id: uuid.UUID, role_name: str) -> Role:
    role = db.scalar(select(Role).where(Role.tenant_id == tenant_id, Role.name == role_name))
    if role is None:
        raise NotFound(f"Role not found: {role_name}")
    return role


def generate_temporary_password() -> str:
    return secrets.token_urlsafe(9) + "a1"


def create_member(
    db: Session,
    tenant_id: uuid.UUID,
    *,
    full_name: str,
    email: str,
    role_name: str,
    password: str | None = None,
    phone: str | None = None,
    branch_id: uuid.UUID | None = None,
) -> tuple[User, Membership, str | None]:
    email = email.lower()
    temporary_password = None
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        temporary_password = password or generate_temporary_password()
        user = User(
            email=email,
            full_name=full_name,
            phone=phone,
            password_hash=hash_password(temporary_password),
            is_active=True,
        )
        db.add(user)
        db.flush()
    else:
        existing = db.scalar(select(Membership).where(Membership.tenant_id == tenant_id, Membership.user_id == user.id))
        if existing is not None:
            raise Conflict("User is already a member of this organization")

    membership = Membership(tenant_id=tenant_id, user_id=user.id, branch_id=branch_id, is_active=True)
    db.add(membership)
    db.flush()
    role = get_tenant_role(db, tenant_id, role_name)
    db.add(MembershipRole(membership_id=membership.id, role_id=role.id))
    db.flush()
    return user, membership, temporary_password


def set_membership_roles(db: Session, tenant_id: uuid.UUID, membership: Membership, role_names: list[str]) -> None:
    for link in db.scalars(select(MembershipRole).where(MembershipRole.membership_id == membership.id)):
        db.delete(link)
    for name in role_names:
        role = get_tenant_role(db, tenant_id, name)
        db.add(MembershipRole(membership_id=membership.id, role_id=role.id))
    db.flush()


def membership_roles(db: Session, membership_id: uuid.UUID) -> list[str]:
    return list(
        db.scalars(
            select(Role.name).join(MembershipRole, MembershipRole.role_id == Role.id).where(
                MembershipRole.membership_id == membership_id
            )
        )
    )
