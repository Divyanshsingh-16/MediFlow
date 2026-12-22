"""Permission catalogue and default role templates.

Permissions are always enforced server-side. The frontend only uses them to
hide navigation entries; it is never the security boundary.
"""

PERMISSIONS: dict[str, str] = {
    "patients.read": "View patients",
    "patients.create": "Register patients",
    "patients.update": "Update patients",
    "patients.archive": "Archive patients",
    "appointments.read": "View appointments",
    "appointments.create": "Book appointments",
    "appointments.reschedule": "Reschedule appointments",
    "consultations.read": "View consultations",
    "consultations.create": "Create consultations",
    "prescriptions.read": "View prescriptions",
    "prescriptions.create": "Create prescriptions",
    "billing.read": "View billing",
    "billing.create": "Create invoices",
    "payments.record": "Record payments",
    "payments.refund": "Approve refunds",
    "pharmacy.read": "View pharmacy",
    "pharmacy.manage": "Manage pharmacy catalogue and stock",
    "pharmacy.dispense": "Dispense prescriptions",
    "laboratory.read": "View laboratory work",
    "laboratory.manage": "Manage lab orders and samples",
    "laboratory.results.enter": "Enter lab results",
    "laboratory.results.verify": "Verify lab results",
    "admissions.read": "View admissions",
    "admissions.manage": "Manage admissions",
    "beds.manage": "Manage wards, rooms and beds",
    "nursing.notes.create": "Record nursing notes",
    "medications.administer": "Record medication administration",
    "discharge.manage": "Prepare and finalize discharge",
    "doctors.manage": "Manage doctors",
    "staff.manage": "Manage staff and users",
    "reports.read": "View reports",
    "settings.manage": "Manage organization settings",
    "audit.read": "View audit logs",
    "portal.manage": "Manage patient portal accounts",
}

ALL_PERMISSIONS = set(PERMISSIONS)

DEFAULT_ROLES: dict[str, set[str]] = {
    "Hospital Admin": set(ALL_PERMISSIONS),
    "Branch Admin": set(ALL_PERMISSIONS),
    "Doctor": {
        "patients.read", "appointments.read", "consultations.read", "consultations.create",
        "prescriptions.read", "prescriptions.create", "laboratory.read", "admissions.read",
        "billing.read",
    },
    "Receptionist": {
        "patients.read", "patients.create", "patients.update", "appointments.read",
        "appointments.create", "appointments.reschedule", "billing.read", "billing.create",
        "payments.record", "portal.manage",
    },
    "Nurse": {
        "patients.read", "consultations.read", "admissions.read", "nursing.notes.create",
        "medications.administer", "beds.manage",
    },
    "Pharmacist": {"pharmacy.read", "pharmacy.manage", "pharmacy.dispense", "prescriptions.read", "billing.read"},
    "Lab Technician": {
        "laboratory.read", "laboratory.manage", "laboratory.results.enter", "patients.read",
    },
    "Accountant": {"billing.read", "billing.create", "payments.record", "payments.refund", "reports.read"},
    "Patient": set(),
}


def role_permissions(role: str) -> set[str]:
    return DEFAULT_ROLES.get(role, set())
