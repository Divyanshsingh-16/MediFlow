import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.common.audit import record_audit
from app.common.pagination import PageParams, page_params, paginate
from app.common.schemas import Page
from app.core.deps import client_meta, require_platform_admin
from app.core.errors import Conflict, NotFound
from app.database.session import get_db
from app.modules.appointments.models import Appointment
from app.modules.audit.models import AuditLog
from app.modules.audit.schemas import AuditLogOut
from app.modules.ipd.models import Admission
from app.modules.organizations.models import Branch, Organization, OrganizationModule, Subscription, SubscriptionPlan
from app.modules.patients.models import Patient
from app.modules.superadmin.schemas import (
    ModuleAdminOut,
    OrganizationAdminDetail,
    OrganizationAdminOut,
    OrganizationStatusUpdate,
    PlanCreate,
    PlanOut,
    PlanUpdate,
    PlatformStats,
    SubscriptionAdminOut,
)
from app.modules.users.models import Membership, User

router = APIRouter(prefix="/super-admin", tags=["super admin"])


def _org_out(db: Session, org: Organization) -> OrganizationAdminOut:
    subscription = db.scalar(
        select(Subscription).where(Subscription.tenant_id == org.id).order_by(Subscription.created_at.desc())
    )
    plan = db.get(SubscriptionPlan, subscription.plan_id) if subscription else None
    return OrganizationAdminOut(
        id=org.id, name=org.name, slug=org.slug, organization_type=org.organization_type, email=org.email,
        status=org.status, created_at=org.created_at,
        branch_count=int(db.scalar(select(func.count(Branch.id)).where(Branch.tenant_id == org.id)) or 0),
        user_count=int(db.scalar(select(func.count(Membership.id)).where(Membership.tenant_id == org.id)) or 0),
        patient_count=int(db.scalar(select(func.count(Patient.id)).where(Patient.tenant_id == org.id)) or 0),
        plan_name=plan.name if plan else None, subscription_status=subscription.status if subscription else None,
    )


@router.get("/organizations", response_model=Page[OrganizationAdminOut])
def list_organizations(
    params: PageParams = Depends(page_params),
    status: str | None = Query(None),
    organization_type: str | None = Query(None),
    _admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
) -> Page[OrganizationAdminOut]:
    stmt = select(Organization)
    if params.q:
        like = f"%{params.q.lower()}%"
        stmt = stmt.where(Organization.name.ilike(like) | Organization.slug.ilike(like))
    if status:
        stmt = stmt.where(Organization.status == status)
    if organization_type:
        stmt = stmt.where(Organization.organization_type == organization_type)
    stmt = stmt.order_by(Organization.created_at.desc())
    page = paginate(db, stmt, params)
    page["items"] = [_org_out(db, o) for o in page["items"]]
    return page


@router.get("/organizations/{organization_id}", response_model=OrganizationAdminDetail)
def organization_detail(
    organization_id: uuid.UUID,
    _admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
) -> OrganizationAdminDetail:
    org = db.get(Organization, organization_id)
    if org is None:
        raise NotFound("Organization not found")
    base = _org_out(db, org)
    modules = db.scalars(select(OrganizationModule).where(OrganizationModule.tenant_id == org.id))
    subscription = db.scalar(
        select(Subscription).where(Subscription.tenant_id == org.id).order_by(Subscription.created_at.desc())
    )
    plan = db.get(SubscriptionPlan, subscription.plan_id) if subscription else None
    return OrganizationAdminDetail(
        **base.model_dump(), phone=org.phone, address=org.address, timezone=org.timezone, currency=org.currency,
        modules=[ModuleAdminOut(module_key=m.module_key, is_enabled=m.is_enabled) for m in modules],
        subscription=SubscriptionAdminOut(
            plan_name=plan.name if plan else "-", status=subscription.status, starts_at=subscription.starts_at,
            expires_at=subscription.expires_at, trial_ends_at=subscription.trial_ends_at,
        ) if subscription else None,
    )


@router.patch("/organizations/{organization_id}/status", response_model=OrganizationAdminOut)
def set_organization_status(
    organization_id: uuid.UUID,
    payload: OrganizationStatusUpdate,
    request: Request,
    admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
) -> OrganizationAdminOut:
    org = db.get(Organization, organization_id)
    if org is None:
        raise NotFound("Organization not found")
    if org.status == payload.status:
        raise Conflict(f"Organization is already {payload.status}")
    previous = org.status
    org.status = payload.status
    record_audit(
        db, tenant_id=org.id, actor_user_id=admin.id,
        action=f"platform.organization_{'suspended' if payload.status == 'suspended' else 'activated'}",
        resource_type="organization", resource_id=org.id,
        metadata={"previous": previous, "reason": payload.reason, "platform_admin": True},
        **client_meta(request),
    )
    db.commit()
    db.refresh(org)
    return _org_out(db, org)


@router.get("/plans", response_model=list[PlanOut])
def list_plans(
    _admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)
) -> list[PlanOut]:
    return [PlanOut.model_validate(p) for p in db.scalars(select(SubscriptionPlan).order_by(SubscriptionPlan.name))]


@router.post("/plans", response_model=PlanOut, status_code=201)
def create_plan(
    payload: PlanCreate,
    request: Request,
    admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
) -> PlanOut:
    if db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.name == payload.name)):
        raise Conflict("A plan with this name already exists")
    plan = SubscriptionPlan(**payload.model_dump())
    db.add(plan)
    record_audit(
        db, tenant_id=None, actor_user_id=admin.id, action="platform.plan_created",
        resource_type="subscription_plan", resource_id=plan.id, metadata={"name": payload.name},
        **client_meta(request),
    )
    db.commit()
    db.refresh(plan)
    return PlanOut.model_validate(plan)


@router.patch("/plans/{plan_id}", response_model=PlanOut)
def update_plan(
    plan_id: uuid.UUID,
    payload: PlanUpdate,
    admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
) -> PlanOut:
    plan = db.get(SubscriptionPlan, plan_id)
    if plan is None:
        raise NotFound("Plan not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(plan, field, value)
    record_audit(
        db, tenant_id=None, actor_user_id=admin.id, action="platform.plan_updated",
        resource_type="subscription_plan", resource_id=plan.id,
    )
    db.commit()
    db.refresh(plan)
    return PlanOut.model_validate(plan)


@router.get("/stats", response_model=PlatformStats)
def platform_stats(
    _admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)
) -> PlatformStats:
    def count(model, *conditions) -> int:
        stmt = select(func.count(model.id))
        for condition in conditions:
            stmt = stmt.where(condition)
        return int(db.scalar(stmt) or 0)

    return PlatformStats(
        organizations=count(Organization),
        active_organizations=count(Organization, Organization.status == "active"),
        suspended_organizations=count(Organization, Organization.status == "suspended"),
        hospitals=count(Organization, Organization.organization_type == "hospital"),
        clinics=count(Organization, Organization.organization_type == "clinic"),
        nursing_homes=count(Organization, Organization.organization_type == "nursing_home"),
        users=count(User),
        patients=count(Patient),
        appointments=count(Appointment),
        active_admissions=count(Admission, Admission.status == "admitted"),
    )


@router.get("/audit-logs", response_model=Page[AuditLogOut])
def platform_audit(
    params: PageParams = Depends(page_params),
    tenant_id: uuid.UUID | None = None,
    action: str | None = None,
    _admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
) -> Page[AuditLogOut]:
    stmt = select(AuditLog)
    if tenant_id:
        stmt = stmt.where(AuditLog.tenant_id == tenant_id)
    if action:
        stmt = stmt.where(AuditLog.action.ilike(f"%{action}%"))
    return paginate(db, stmt.order_by(AuditLog.created_at.desc()), params)
