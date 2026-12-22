import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import AuthContext, require_permission
from app.core.errors import NotFound
from app.database.session import get_db
from app.modules.organizations.models import Branch, OrganizationModule, Subscription, SubscriptionPlan
from app.modules.organizations.schemas import (
    BranchCreate,
    BranchOut,
    BranchUpdate,
    ModuleOut,
    ModuleUpdate,
    OrganizationDetail,
    OrganizationUpdate,
    SubscriptionOut,
)

router = APIRouter(prefix="/organizations", tags=["organizations"])


def _detail(db: Session, ctx: AuthContext) -> OrganizationDetail:
    organization = ctx.tenant
    branches = list(
        db.scalars(select(Branch).where(Branch.tenant_id == organization.id).order_by(Branch.name))
    )
    modules = list(
        db.scalars(
            select(OrganizationModule)
            .where(OrganizationModule.tenant_id == organization.id)
            .order_by(OrganizationModule.module_key)
        )
    )
    return OrganizationDetail(
        **{c: getattr(organization, c) for c in (
            "id", "name", "slug", "organization_type", "registration_number", "email", "phone",
            "address", "logo_url", "timezone", "currency", "status", "created_at",
        )},
        branches=[BranchOut.model_validate(b) for b in branches],
        modules=[ModuleOut.model_validate(m) for m in modules],
    )


@router.get("/current", response_model=OrganizationDetail)
def get_current(ctx: AuthContext = Depends(require_permission()), db: Session = Depends(get_db)) -> OrganizationDetail:
    return _detail(db, ctx)


@router.patch("/current", response_model=OrganizationDetail)
def update_current(
    payload: OrganizationUpdate,
    ctx: AuthContext = Depends(require_permission("settings.manage")),
    db: Session = Depends(get_db),
) -> OrganizationDetail:
    organization = ctx.tenant
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(organization, field, value)
    db.commit()
    db.refresh(organization)
    return _detail(db, ctx)


@router.get("/current/modules", response_model=list[ModuleOut])
def list_modules(
    ctx: AuthContext = Depends(require_permission()), db: Session = Depends(get_db)
) -> list[ModuleOut]:
    rows = db.scalars(
        select(OrganizationModule)
        .where(OrganizationModule.tenant_id == ctx.tenant_id)
        .order_by(OrganizationModule.module_key)
    )
    return [ModuleOut.model_validate(row) for row in rows]


@router.patch("/current/modules", response_model=list[ModuleOut])
def update_modules(
    payload: list[ModuleUpdate],
    ctx: AuthContext = Depends(require_permission("settings.manage")),
    db: Session = Depends(get_db),
) -> list[ModuleOut]:
    for item in payload:
        row = db.scalar(
            select(OrganizationModule).where(
                OrganizationModule.tenant_id == ctx.tenant_id,
                OrganizationModule.module_key == item.module_key,
            )
        )
        if row is None:
            row = OrganizationModule(tenant_id=ctx.tenant_id, module_key=item.module_key)
            db.add(row)
        row.is_enabled = item.is_enabled
        row.configuration_json = item.configuration_json
    db.commit()
    return list_modules(ctx, db)


@router.get("/current/branches", response_model=list[BranchOut])
def list_branches(
    ctx: AuthContext = Depends(require_permission()), db: Session = Depends(get_db)
) -> list[BranchOut]:
    stmt = select(Branch).where(Branch.tenant_id == ctx.tenant_id)
    if ctx.branch_id:
        stmt = stmt.where(Branch.id == ctx.branch_id)
    return [BranchOut.model_validate(b) for b in db.scalars(stmt.order_by(Branch.name))]


@router.post("/current/branches", response_model=BranchOut, status_code=201)
def create_branch_endpoint(
    payload: BranchCreate,
    ctx: AuthContext = Depends(require_permission("settings.manage")),
    db: Session = Depends(get_db),
) -> BranchOut:
    branch = Branch(tenant_id=ctx.tenant_id, **payload.model_dump())
    db.add(branch)
    db.commit()
    db.refresh(branch)
    return BranchOut.model_validate(branch)


@router.patch("/current/branches/{branch_id}", response_model=BranchOut)
def update_branch(
    branch_id: uuid.UUID,
    payload: BranchUpdate,
    ctx: AuthContext = Depends(require_permission("settings.manage")),
    db: Session = Depends(get_db),
) -> BranchOut:
    branch = db.scalar(select(Branch).where(Branch.id == branch_id, Branch.tenant_id == ctx.tenant_id))
    if branch is None:
        raise NotFound("Branch not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(branch, field, value)
    db.commit()
    db.refresh(branch)
    return BranchOut.model_validate(branch)


@router.get("/current/subscription", response_model=SubscriptionOut)
def get_subscription(
    ctx: AuthContext = Depends(require_permission()), db: Session = Depends(get_db)
) -> SubscriptionOut:
    row = db.execute(
        select(Subscription, SubscriptionPlan)
        .join(SubscriptionPlan, SubscriptionPlan.id == Subscription.plan_id)
        .where(Subscription.tenant_id == ctx.tenant_id)
        .order_by(Subscription.created_at.desc())
    ).first()
    if row is None:
        raise NotFound("No subscription found")
    subscription, plan = row
    return SubscriptionOut(
        id=subscription.id,
        plan_name=plan.name,
        status=subscription.status,
        starts_at=subscription.starts_at,
        expires_at=subscription.expires_at,
        trial_ends_at=subscription.trial_ends_at,
        price_monthly=plan.price_monthly,
    )
