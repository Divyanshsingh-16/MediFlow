import uuid

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import AuthContext, client_meta, get_auth_context
from app.database.session import get_db
from app.modules.auth import service
from app.modules.auth.schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    MeOut,
    MembershipOption,
    MessageOut,
    RefreshRequest,
    RegisterOrganizationRequest,
    ResetPasswordRequest,
    SessionOut,
)
from app.modules.organizations.models import Organization
from app.modules.rbac.service import membership_role_names
from app.modules.users.models import Membership

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_COOKIE = "mediflow_refresh"


def _set_refresh_cookie(response: Response, token: str | None) -> None:
    if not token:
        return
    response.set_cookie(
        REFRESH_COOKIE,
        token,
        max_age=settings.refresh_token_days * 86400,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/api/v1/auth",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(REFRESH_COOKIE, path="/api/v1/auth")


@router.post("/register-organization", response_model=SessionOut, status_code=201)
def register_organization(
    payload: RegisterOrganizationRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> SessionOut:
    try:
        session = service.register_organization(db, payload, client_meta(request))
    except Exception:
        db.rollback()
        raise
    _set_refresh_cookie(response, session.get("refresh_token"))
    return SessionOut.model_validate(session)


@router.post("/login", response_model=SessionOut)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)) -> SessionOut:
    try:
        session = service.authenticate(
            db, payload.email, payload.password, payload.organization_slug, client_meta(request)
        )
    except Exception:
        db.rollback()
        raise
    _set_refresh_cookie(response, session.get("refresh_token"))
    return SessionOut.model_validate(session)


@router.post("/refresh", response_model=SessionOut)
def refresh(
    payload: RefreshRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> SessionOut:
    raw = payload.refresh_token or request.cookies.get(REFRESH_COOKIE)
    if not raw:
        _clear_refresh_cookie(response)
        from app.core.errors import Unauthorized

        raise Unauthorized("Refresh token is required")
    try:
        session = service.rotate_refresh_token(db, raw, client_meta(request))
    except Exception:
        db.rollback()
        _clear_refresh_cookie(response)
        raise
    _set_refresh_cookie(response, session.get("refresh_token"))
    return SessionOut.model_validate(session)


@router.post("/logout", response_model=MessageOut)
def logout(
    payload: LogoutRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> MessageOut:
    raw = payload.refresh_token or request.cookies.get(REFRESH_COOKIE)
    if raw:
        service.revoke_refresh_token(db, raw, client_meta(request))
    _clear_refresh_cookie(response)
    return MessageOut(message="Logged out")


@router.post("/forgot-password", response_model=MessageOut)
def forgot_password(
    payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)
) -> MessageOut:
    service.request_password_reset(db, payload.email, client_meta(request))
    return MessageOut(message="If the account exists, a password reset link has been sent")


@router.post("/reset-password", response_model=MessageOut)
def reset_password(payload: ResetPasswordRequest, request: Request, db: Session = Depends(get_db)) -> MessageOut:
    service.reset_password(db, payload.token, payload.new_password, client_meta(request))
    return MessageOut(message="Password has been reset")


@router.get("/me", response_model=MeOut)
def me(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)) -> MeOut:
    session = service.build_session_payload(db, ctx.user, ctx.membership)
    return MeOut(
        user=session["user"],
        organization=session["organization"],
        membership_id=session["membership_id"],
        branch_id=session["branch_id"],
        roles=session["roles"],
        permissions=session["permissions"],
        modules=session["modules"],
        branches=session["branches"],
        is_platform_admin=ctx.user.is_platform_admin,
    )


@router.get("/memberships", response_model=list[MembershipOption])
def memberships(
    ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)
) -> list[MembershipOption]:
    rows = db.execute(
        select(Membership, Organization)
        .join(Organization, Organization.id == Membership.tenant_id)
        .where(Membership.user_id == ctx.user.id, Membership.is_active.is_(True))
    ).all()
    return [
        MembershipOption(
            organization_id=org.id,
            organization_name=org.name,
            organization_slug=org.slug,
            membership_id=membership.id,
            roles=membership_role_names(db, membership.id),
        )
        for membership, org in rows
    ]
