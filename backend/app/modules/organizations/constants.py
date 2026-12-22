MODULES: dict[str, str] = {
    "dashboard": "Dashboard and analytics",
    "patients": "Patient management",
    "appointments": "Appointment management",
    "opd": "OPD and token queue",
    "consultations": "Doctor consultation and EMR",
    "prescriptions": "Prescription management",
    "billing": "Billing and payments",
    "pharmacy": "Pharmacy management",
    "laboratory": "Laboratory management",
    "ipd": "IPD and admissions",
    "wards": "Wards and rooms",
    "beds": "Bed management",
    "nursing": "Nursing management",
    "discharge": "Discharge management",
    "patient_portal": "Patient portal",
    "notifications": "Notifications",
    "reports": "Reports and exports",
    "audit": "Audit logs",
    "settings": "Organization settings",
}

CLINIC_MODULES = [
    "dashboard", "patients", "appointments", "opd", "consultations", "prescriptions",
    "billing", "pharmacy", "laboratory", "patient_portal", "notifications", "reports",
    "audit", "settings",
]

HOSPITAL_MODULES = list(MODULES)


def default_modules(organization_type: str) -> list[str]:
    if organization_type in {"hospital", "nursing_home"}:
        return HOSPITAL_MODULES
    return CLINIC_MODULES
