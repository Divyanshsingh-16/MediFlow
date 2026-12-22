import uuid
from dataclasses import dataclass

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import Forbidden, Unauthorized
from app.core.security import decode_access_token
from app.database.session import get_db
from app.modules.organizations.models import Organization, OrganizationModule
from app.modules.rbac.models import MembershipRole, Permission, Role, RolePermission
from app.modules.users.models import Membership, User

bearer_scheme = HTTPBearer(auto_error=False)


def get_token_payload(credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)) -> dict:
    if credentials is None:
        raise Unauthorized("Authentication required")
    return decode_access_token(credentials.credentials)


def get_current_user(payload: dict = Depends(get_token_payload), db: Session = Depends(get_db)) -> User:
    try:
        user_id = uuid.UUID(payload["sub"])
    except (KeyError, ValueError) as exc:
        raise Unauthorized("Invalid token subject") from exc
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise Unauthorized("User not found or inactive")
    return user


@dataclass
class AuthContext:
    user: User
    membership: Membership | None
    tenant: Organization | None
    permissions: set[str]
    roles: list[str]
    branch_id: uuid.UUID | None

    @property
    def tenant_id(self) -> uuid.UUID:
        if self.tenant is None:
            raise Forbidden("An organization context is required")
        return self.tenant.id

    @property
    def user_id(self) -> uuid.UUID:
        return self.user.id


def get_auth_context(
    payload: dict = Depends(get_token_payload),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AuthContext:
    membership_id = payload.get("membership_id")
    if not membership_id:
        return AuthContext(user=user, membership=None, tenant=None, permissions=set(), roles=[], branch_id=None)
    try:
        membership = db.get(Membership, uuid.UUID(membership_id))
    except ValueError as exc:
        raise Unauthorized("Invalid membership") from exc
    if membership is None or membership.user_id != user.id or not membership.is_active:
        raise Forbidden("Membership is not active")
    tenant = db.get(Organization, membership.tenant_id)
    if tenant is None or tenant.status != "active":
        raise Forbidden("Organization is not active")

    role_rows = db.execute(
        select(Role.name)
        .join(MembershipRole, MembershipRole.role_id == Role.id)
        .where(MembershipRole.membership_id == membership.id)
    ).scalars().all()
    permission_rows = db.execute(
        select(Permission.key)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(MembershipRole, MembershipRole.role_id == RolePermission.role_id)
        .where(MembershipRole.membership_id == membership.id)
    ).scalars().all()
    return AuthContext(
        user=user,
        membership=membership,
        tenant=tenant,
        permissions=set(permission_rows),
        roles=list(role_rows),
        branch_id=membership.branch_id,
    )


def require_platform_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_platform_admin:
        raise Forbidden("Platform administrator access required")
    return user


def require_permission(*required: str):
    def dependency(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
        missing = set(required) - ctx.permissions
        if missing:
            raise Forbidden(f"Missing permission: {', '.join(sorted(missing))}")
        return ctx

    return dependency


def module_enabled(db: Session, tenant_id: uuid.UUID, module_key: str) -> bool:
    row = db.scalar(
        select(OrganizationModule).where(
            OrganizationModule.tenant_id == tenant_id, OrganizationModule.module_key == module_key
        )
    )
    return bool(row and row.is_enabled)


def require_access(permission: str | None = None, module: str | None = None):
    def dependency(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)) -> AuthContext:
        if permission and permission not in ctx.permissions:
            raise Forbidden(f"Missing permission: {permission}")
        if module and not module_enabled(db, ctx.tenant_id, module):
            raise Forbidden(f"Module not enabled: {module}")
        return ctx

    return dependency


def enforce_branch(ctx: AuthContext, branch_id: uuid.UUID | None) -> None:
    if branch_id is not None and ctx.branch_id is not None and branch_id != ctx.branch_id:
        raise Forbidden("You do not have access to this branch")


def client_meta(request: Request) -> dict:
    forwarded = request.headers.get("x-forwarded-for")
    ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else None)
    return {"ip_address": ip, "user_agent": request.headers.get("user-agent")}


def require_any_permission(*required: str):
    def dependency(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if not (set(required) & ctx.permissions):
            raise Forbidden(f"Requires one of: {', '.join(required)}")
        return ctx

    return dependency
