import logging
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.audit import record_audit
from app.core.config import settings
from app.core.errors import Conflict, Forbidden, RateLimited, Unauthorized, ValidationFailed
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    generate_refresh_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.modules.auth.schemas import RegisterOrganizationRequest
from app.modules.organizations.constants import default_modules
from app.modules.organizations.models import Branch, Organization, OrganizationModule
from app.modules.organizations.service import (
    create_branch,
    create_trial_subscription,
    enabled_module_keys,
    get_or_create_default_plan,
)
from app.modules.rbac.models import MembershipRole
from app.modules.rbac.service import create_default_roles, membership_permission_keys, membership_role_names, sync_permissions
from app.modules.users.models import Membership, PasswordResetToken, RefreshToken, User

logger = logging.getLogger(__name__)

MAX_FAILED_LOGINS = settings.login_max_attempts


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def build_session_payload(
    db: Session,
    user: User,
    membership: Membership | None,
    *,
    access_token: str | None = None,
    refresh_token: str | None = None,
) -> dict:
    organization = db.get(Organization, membership.tenant_id) if membership else None
    roles = membership_role_names(db, membership.id) if membership else []
    permissions = sorted(membership_permission_keys(db, membership.id)) if membership else []
    modules = enabled_module_keys(db, organization.id) if organization else []
    branches = (
        list(
            db.scalars(
                select(Branch).where(Branch.tenant_id == organization.id, Branch.is_active.is_(True)).order_by(Branch.name)
            )
        )
        if organization
        else []
    )
    if membership and membership.branch_id:
        branches = [b for b in branches if b.id == membership.branch_id]
    return {
        "access_token": access_token or "",
        "token_type": "bearer",
        "expires_in": settings.access_token_minutes * 60,
        "refresh_token": refresh_token,
        "user": user,
        "organization": organization,
        "membership_id": membership.id if membership else None,
        "branch_id": membership.branch_id if membership else None,
        "roles": roles,
        "permissions": permissions,
        "modules": modules,
        "branches": branches,
    }


def register_organization(db: Session, data: RegisterOrganizationRequest, meta: dict) -> dict:
    email = data.admin_email.lower()
    if db.scalar(select(Organization).where(Organization.slug == data.slug)):
        raise Conflict("Organization slug is already taken")
    if db.scalar(select(User).where(User.email == email)):
        raise Conflict("A user with this email already exists")

    organization = Organization(
        name=data.organization_name,
        slug=data.slug,
        organization_type=data.organization_type,
        email=data.organization_email.lower(),
        phone=data.organization_phone,
        timezone=data.timezone,
        currency=data.currency,
        status="active",
    )
    db.add(organization)
    db.flush()

    branch = create_branch(
        db,
        organization.id,
        name=data.branch_name or "Main Branch",
        branch_code="MAIN",
        email=organization.email,
        phone=organization.phone,
    )

    user = User(
        email=email,
        full_name=data.admin_full_name,
        password_hash=hash_password(data.admin_password),
        is_active=True,
    )
    db.add(user)
    db.flush()

    membership = Membership(tenant_id=organization.id, user_id=user.id, branch_id=None, is_active=True)
    db.add(membership)
    db.flush()

    sync_permissions(db)
    roles = create_default_roles(db, organization.id)
    db.add(MembershipRole(membership_id=membership.id, role_id=roles["Hospital Admin"].id))

    for module_key in default_modules(data.organization_type):
        db.add(OrganizationModule(tenant_id=organization.id, module_key=module_key, is_enabled=True, configuration_json={}))

    plan = get_or_create_default_plan(db)
    create_trial_subscription(db, organization.id, plan)

    record_audit(
        db,
        tenant_id=organization.id,
        actor_user_id=user.id,
        action="auth.organization_registered",
        resource_type="organization",
        resource_id=organization.id,
        metadata={"slug": organization.slug, "branch_id": str(branch.id)},
        **meta,
    )
    refresh_token = _issue_refresh_token(db, user, organization.id, meta)
    access_token = create_access_token(user_id=user.id, membership_id=membership.id, tenant_id=organization.id)
    db.commit()
    db.refresh(user)
    return build_session_payload(db, user, membership, access_token=access_token, refresh_token=refresh_token)


def _issue_refresh_token(db: Session, user: User, tenant_id: uuid.UUID | None, meta: dict) -> str:
    raw = generate_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            tenant_id=tenant_id,
            token_hash=hash_token(raw),
            expires_at=_now() + timedelta(days=settings.refresh_token_days),
            ip_address=meta.get("ip_address"),
            user_agent=meta.get("user_agent"),
        )
    )
    return raw


def _select_membership(db: Session, user: User, organization_slug: str | None) -> Membership:
    stmt = (
        select(Membership)
        .join(Organization, Organization.id == Membership.tenant_id)
        .where(
            Membership.user_id == user.id,
            Membership.is_active.is_(True),
            Organization.status == "active",
        )
    )
    if organization_slug:
        stmt = stmt.where(Organization.slug == organization_slug)
    memberships = list(db.scalars(stmt))
    if not memberships:
        raise Forbidden("No active organization membership for this account")
    if len(memberships) > 1:
        options = [
            {"slug": db.get(Organization, m.tenant_id).slug, "name": db.get(Organization, m.tenant_id).name}
            for m in memberships
        ]
        raise ValidationFailed("Multiple organizations available; select one", details={"organizations": options})
    return memberships[0]


def authenticate(db: Session, email: str, password: str, organization_slug: str | None, meta: dict) -> dict:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is None:
        record_audit(db, tenant_id=None, actor_user_id=None, action="auth.login_failed", metadata={"email": email}, **meta)
        db.commit()
        raise Unauthorized("Invalid email or password")
    locked_until = _aware(user.locked_until)
    if locked_until and locked_until > _now():
        raise RateLimited("Account temporarily locked after repeated failed logins")
    if not user.is_active or not verify_password(password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= MAX_FAILED_LOGINS:
            user.locked_until = _now() + timedelta(minutes=settings.login_lockout_minutes)
            user.failed_login_attempts = 0
        record_audit(db, tenant_id=None, actor_user_id=user.id, action="auth.login_failed", **meta)
        db.commit()
        raise Unauthorized("Invalid email or password")

    if user.is_platform_admin:
        try:
            membership = _select_membership(db, user, organization_slug)
        except Forbidden:
            membership = None
    else:
        membership = _select_membership(db, user, organization_slug)
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = _now()
    refresh = _issue_refresh_token(db, user, membership.tenant_id if membership else None, meta)
    access = create_access_token(
        user_id=user.id, membership_id=membership.id if membership else None,
        tenant_id=membership.tenant_id if membership else None,
    )
    record_audit(
        db,
        tenant_id=membership.tenant_id if membership else None,
        actor_user_id=user.id,
        action="auth.login",
        resource_type="user",
        resource_id=user.id,
        **meta,
    )
    db.commit()
    return build_session_payload(db, user, membership, access_token=access, refresh_token=refresh)


def rotate_refresh_token(db: Session, raw_token: str, meta: dict) -> dict:
    token = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_token)))
    if token is None or token.revoked_at is not None or _aware(token.expires_at) <= _now():
        raise Unauthorized("Refresh token is invalid or expired")
    user = db.get(User, token.user_id)
    if user is None or not user.is_active:
        raise Unauthorized("User is not active")
    membership = None
    if token.tenant_id:
        membership = db.scalar(
            select(Membership).where(
                Membership.user_id == user.id, Membership.tenant_id == token.tenant_id, Membership.is_active.is_(True)
            )
        )
        if membership is None:
            raise Forbidden("Membership is no longer active")
        organization = db.get(Organization, token.tenant_id)
        if organization is None or organization.status != "active":
            raise Forbidden("Organization is not active")

    token.revoked_at = _now()
    new_refresh = _issue_refresh_token(db, user, token.tenant_id, meta)
    access = create_access_token(
        user_id=user.id,
        membership_id=membership.id if membership else None,
        tenant_id=token.tenant_id,
    )
    record_audit(
        db,
        tenant_id=token.tenant_id,
        actor_user_id=user.id,
        action="auth.refresh",
        resource_type="refresh_token",
        resource_id=token.id,
        **meta,
    )
    db.commit()
    return build_session_payload(db, user, membership, access_token=access, refresh_token=new_refresh)


def revoke_refresh_token(db: Session, raw_token: str, meta: dict) -> None:
    token = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_token)))
    if token and token.revoked_at is None:
        token.revoked_at = _now()
        record_audit(
            db,
            tenant_id=token.tenant_id,
            actor_user_id=token.user_id,
            action="auth.logout",
            resource_type="refresh_token",
            resource_id=token.id,
            **meta,
        )
        db.commit()


def request_password_reset(db: Session, email: str, meta: dict) -> None:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is None:
        return
    raw, hashed = generate_opaque_token()
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hashed,
            expires_at=_now() + timedelta(minutes=settings.password_reset_minutes),
        )
    )
    record_audit(db, tenant_id=None, actor_user_id=user.id, action="auth.password_reset_requested", **meta)
    db.commit()
    if settings.environment != "production":
        logger.warning("development password reset token for %s: %s", user.email, raw)


def reset_password(db: Session, raw_token: str, new_password: str, meta: dict) -> None:
    token = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_token(raw_token)))
    if token is None or token.used_at is not None or _aware(token.expires_at) <= _now():
        raise Unauthorized("Password reset token is invalid or expired")
    user = db.get(User, token.user_id)
    if user is None:
        raise Unauthorized("User not found")
    user.password_hash = hash_password(new_password)
    user.failed_login_attempts = 0
    user.locked_until = None
    token.used_at = _now()
    for refresh in db.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))):
        refresh.revoked_at = _now()
    record_audit(db, tenant_id=None, actor_user_id=user.id, action="auth.password_reset", **meta)
    db.commit()
