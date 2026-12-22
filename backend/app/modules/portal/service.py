import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import Forbidden, NotFound
from app.modules.portal.models import PatientPortalAccount
from app.modules.patients.models import Patient


def get_portal_account(db: Session, tenant_id: uuid.UUID, user_id: uuid.UUID) -> PatientPortalAccount:
    account = db.scalar(
        select(PatientPortalAccount).where(
            PatientPortalAccount.tenant_id == tenant_id,
            PatientPortalAccount.user_id == user_id,
            PatientPortalAccount.status == "active",
        )
    )
    if account is None:
        raise Forbidden("No patient portal account is linked to this user")
    patient = db.scalar(
        select(Patient).where(Patient.id == account.patient_id, Patient.tenant_id == tenant_id)
    )
    if patient is None:
        raise NotFound("Linked patient record not found")
    return account
