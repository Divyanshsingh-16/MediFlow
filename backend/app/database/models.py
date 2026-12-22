"""Import every model so SQLAlchemy metadata (and Alembic) sees the full schema."""

from app.common.models import NumberSequence
from app.modules.appointments.models import Appointment
from app.modules.audit.models import AuditLog
from app.modules.billing.models import Invoice, InvoiceItem, Payment, Refund
from app.modules.doctors.models import Department, Doctor, DoctorSchedule, Staff
from app.modules.encounters.models import ClinicalNote, ClinicalNoteVersion, Diagnosis, Encounter, Vitals
from app.modules.ipd.models import (
    Admission,
    Bed,
    BedAllocation,
    DischargeSummary,
    MedicationAdministration,
    NursingNote,
    Room,
    Ward,
)
from app.modules.laboratory.models import (
    LabOrder,
    LabOrderItem,
    LabResult,
    LabResultAmendment,
    LabResultFile,
    LabSample,
    LabTest,
)
from app.modules.notifications.models import Notification
from app.modules.opd.models import OpdToken, WaitingQueueEvent
from app.modules.organizations.models import Branch, Organization, OrganizationModule, Subscription, SubscriptionPlan
from app.modules.patients.models import (
    Patient,
    PatientAllergy,
    PatientConsent,
    PatientContact,
    PatientDocument,
    PatientIdentifier,
)
from app.modules.pharmacy.models import (
    Medicine,
    MedicineBatch,
    MedicineCategory,
    PharmacyPurchase,
    PharmacyPurchaseItem,
    PharmacySale,
    PharmacySaleItem,
    StockTransaction,
    Supplier,
)
from app.modules.portal.models import PatientCorrectionRequest, PatientPortalAccount
from app.modules.prescriptions.models import Prescription, PrescriptionItem
from app.modules.rbac.models import MembershipRole, Permission, Role, RolePermission
from app.modules.users.models import Membership, PasswordResetToken, RefreshToken, User

__all__ = [
    "NumberSequence", "Appointment", "AuditLog", "Invoice", "InvoiceItem", "Payment", "Refund",
    "Department", "Doctor", "DoctorSchedule", "Staff", "ClinicalNote", "ClinicalNoteVersion",
    "Diagnosis", "Encounter", "Vitals", "Admission", "Bed", "BedAllocation", "DischargeSummary",
    "MedicationAdministration", "NursingNote", "Room", "Ward", "LabOrder", "LabOrderItem",
    "LabResult", "LabResultAmendment", "LabResultFile", "LabSample", "LabTest", "Notification",
    "OpdToken", "WaitingQueueEvent", "Branch", "Organization", "OrganizationModule",
    "Subscription", "SubscriptionPlan", "Patient", "PatientAllergy", "PatientConsent",
    "PatientContact", "PatientDocument", "PatientIdentifier", "Medicine", "MedicineBatch",
    "MedicineCategory", "PharmacyPurchase", "PharmacyPurchaseItem", "PharmacySale",
    "PharmacySaleItem", "StockTransaction", "Supplier", "PatientPortalAccount", "PatientCorrectionRequest",
    "Prescription", "PrescriptionItem", "MembershipRole", "Permission", "Role",
    "RolePermission", "Membership", "PasswordResetToken", "RefreshToken", "User",
]
