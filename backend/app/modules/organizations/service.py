import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.organizations.constants import default_modules
from app.modules.organizations.models import Branch, Organization, OrganizationModule, Subscription, SubscriptionPlan


def enable_modules(db: Session, tenant_id: uuid.UUID, module_keys: list[str]) -> list[OrganizationModule]:
    rows = [
        OrganizationModule(tenant_id=tenant_id, module_key=key, is_enabled=True, configuration_json={})
        for key in module_keys
    ]
    db.add_all(rows)
    return rows


def enabled_module_keys(db: Session, tenant_id: uuid.UUID) -> list[str]:
    return list(
        db.scalars(
            select(OrganizationModule.module_key).where(
                OrganizationModule.tenant_id == tenant_id, OrganizationModule.is_enabled.is_(True)
            )
        )
    )


def get_or_create_default_plan(db: Session) -> SubscriptionPlan:
    plan = db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.name == "Trial"))
    if plan is None:
        plan = SubscriptionPlan(
            name="Trial",
            description="30-day trial with all modules enabled",
            limits_json={"users": 20, "branches": 2},
            modules_json=list(default_modules("hospital")),
            price_monthly=0,
        )
        db.add(plan)
        db.flush()
    return plan


def create_trial_subscription(db: Session, tenant_id: uuid.UUID, plan: SubscriptionPlan) -> Subscription:
    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone.utc)
    subscription = Subscription(
        tenant_id=tenant_id,
        plan_id=plan.id,
        status="trialing",
        starts_at=now,
        trial_ends_at=now + timedelta(days=30),
        expires_at=now + timedelta(days=30),
    )
    db.add(subscription)
    return subscription


def create_branch(db: Session, tenant_id: uuid.UUID, *, name: str, branch_code: str, **kwargs) -> Branch:
    branch = Branch(tenant_id=tenant_id, name=name, branch_code=branch_code, **kwargs)
    db.add(branch)
    db.flush()
    return branch
