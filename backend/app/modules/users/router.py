import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.audit import record_audit
from app.core.deps import AuthContext, require_permission
from app.core.errors import Conflict, NotFound
from app.core.security import hash_password
from app.database.session import get_db
from app.modules.organizations.models import Branch
from app.modules.rbac.models import MembershipRole, Permission, Role, RolePermission
from app.modules.rbac.service import sync_permissions
from app.modules.users.models import Membership, RefreshToken, User
from app.modules.users.schemas import (
    MemberCreate,
    MemberCreated,
    MemberOut,
    MemberUpdate,
    PermissionOut,
    RoleCreate,
    RoleOut,
    RoleUpdate,
)
from app.modules.users.service import (
    create_member,
    generate_temporary_password,
    membership_roles,
    set_membership_roles,
)

router = APIRouter(tags=["users and roles"])


def _member_out(db: Session, membership: Membership) -> MemberOut:
    user = db.get(User, membership.user_id)
    return MemberOut(
        membership_id=membership.id,
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        phone=user.phone,
        roles=membership_roles(db, membership.id),
        branch_id=membership.branch_id,
        is_active=membership.is_active,
        last_login_at=user.last_login_at,
        created_at=membership.created_at,
    )


def _role_out(db: Session, role: Role) -> RoleOut:
    permissions = list(
        db.scalars(
            select(Permission.key)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .where(RolePermission.role_id == role.id)
        )
    )
    member_count = len(
        list(db.scalars(select(MembershipRole).where(MembershipRole.role_id == role.id)))
    )
    return RoleOut(
        id=role.id, name=role.name, description=role.description,
        permissions=sorted(permissions), member_count=member_count,
    )


@router.get("/users", response_model=list[MemberOut])
def list_users(
    ctx: AuthContext = Depends(require_permission("staff.manage")), db: Session = Depends(get_db)
) -> list[MemberOut]:
    rows = db.scalars(
        select(Membership).where(Membership.tenant_id == ctx.tenant_id).order_by(Membership.created_at)
    )
    return [_member_out(db, m) for m in rows]


@router.post("/users", response_model=MemberCreated, status_code=201)
def create_user(
    payload: MemberCreate,
    ctx: AuthContext = Depends(require_permission("staff.manage")),
    db: Session = Depends(get_db),
) -> MemberCreated:
    _user, membership, temp = create_member(
        db, ctx.tenant_id, full_name=payload.full_name, email=payload.email, phone=payload.phone,
        role_name=payload.role_names[0], password=payload.password, branch_id=payload.branch_id,
    )
    if len(payload.role_names) > 1:
        set_membership_roles(db, ctx.tenant_id, membership, payload.role_names)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="user.created",
        resource_type="membership", resource_id=membership.id,
    )
    db.commit()
    db.refresh(membership)
    return MemberCreated(**_member_out(db, membership).model_dump(), temporary_password=temp)


@router.patch("/users/{membership_id}", response_model=MemberCreated)
def update_user(
    membership_id: uuid.UUID,
    payload: MemberUpdate,
    ctx: AuthContext = Depends(require_permission("staff.manage")),
    db: Session = Depends(get_db),
) -> MemberCreated:
    membership = db.scalar(
        select(Membership).where(Membership.id == membership_id, Membership.tenant_id == ctx.tenant_id)
    )
    if membership is None:
        raise NotFound("Membership not found")
    if membership.user_id == ctx.user_id and payload.is_active is False:
        raise Conflict("You cannot deactivate your own membership")
    if payload.branch_id is not None:
        branch = db.scalar(
            select(Branch).where(Branch.id == payload.branch_id, Branch.tenant_id == ctx.tenant_id)
        )
        if branch is None:
            raise NotFound("Branch not found")
        membership.branch_id = payload.branch_id
    if payload.is_active is not None:
        membership.is_active = payload.is_active
    if payload.role_names is not None:
        if not payload.role_names:
            raise Conflict("A membership must have at least one role")
        set_membership_roles(db, ctx.tenant_id, membership, payload.role_names)
    temp = None
    if payload.reset_password:
        user = db.get(User, membership.user_id)
        temp = generate_temporary_password()
        user.password_hash = hash_password(temp)
        for token in db.scalars(
            select(RefreshToken).where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        ):
            token.revoked_at = datetime.now(timezone.utc)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="user.updated",
        resource_type="membership", resource_id=membership.id,
        metadata={"fields": list(payload.model_dump(exclude_unset=True))},
    )
    db.commit()
    db.refresh(membership)
    return MemberCreated(**_member_out(db, membership).model_dump(), temporary_password=temp)


@router.get("/permissions", response_model=list[PermissionOut])
def list_permissions(
    ctx: AuthContext = Depends(require_permission("staff.manage")), db: Session = Depends(get_db)
) -> list[PermissionOut]:
    sync_permissions(db)
    db.commit()
    rows = db.scalars(select(Permission).order_by(Permission.key))
    return [PermissionOut(key=p.key, description=p.description) for p in rows]


@router.get("/roles", response_model=list[RoleOut])
def list_roles(
    ctx: AuthContext = Depends(require_permission("staff.manage")), db: Session = Depends(get_db)
) -> list[RoleOut]:
    rows = db.scalars(select(Role).where(Role.tenant_id == ctx.tenant_id).order_by(Role.name))
    return [_role_out(db, r) for r in rows]


@router.post("/roles", response_model=RoleOut, status_code=201)
def create_role(
    payload: RoleCreate,
    ctx: AuthContext = Depends(require_permission("staff.manage")),
    db: Session = Depends(get_db),
) -> RoleOut:
    if db.scalar(select(Role).where(Role.tenant_id == ctx.tenant_id, Role.name == payload.name)):
        raise Conflict("Role name already exists")
    permissions = sync_permissions(db)
    unknown = set(payload.permissions) - set(permissions)
    if unknown:
        raise NotFound(f"Unknown permissions: {', '.join(sorted(unknown))}")
    role = Role(tenant_id=ctx.tenant_id, name=payload.name, description=payload.description)
    db.add(role)
    db.flush()
    for key in payload.permissions:
        db.add(RolePermission(role_id=role.id, permission_id=permissions[key].id))
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="role.created",
        resource_type="role", resource_id=role.id, metadata={"permissions": payload.permissions},
    )
    db.commit()
    db.refresh(role)
    return _role_out(db, role)


@router.patch("/roles/{role_id}", response_model=RoleOut)
def update_role(
    role_id: uuid.UUID,
    payload: RoleUpdate,
    ctx: AuthContext = Depends(require_permission("staff.manage")),
    db: Session = Depends(get_db),
) -> RoleOut:
    role = db.scalar(select(Role).where(Role.id == role_id, Role.tenant_id == ctx.tenant_id))
    if role is None:
        raise NotFound("Role not found")
    if payload.description is not None:
        role.description = payload.description
    if payload.permissions is not None:
        permissions = sync_permissions(db)
        unknown = set(payload.permissions) - set(permissions)
        if unknown:
            raise NotFound(f"Unknown permissions: {', '.join(sorted(unknown))}")
        for link in db.scalars(select(RolePermission).where(RolePermission.role_id == role.id)):
            db.delete(link)
        for key in payload.permissions:
            db.add(RolePermission(role_id=role.id, permission_id=permissions[key].id))
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="role.updated",
        resource_type="role", resource_id=role.id,
    )
    db.commit()
    db.refresh(role)
    return _role_out(db, role)
