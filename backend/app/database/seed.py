"""Safe, fictitious demo data for local development.

Run after migrations:  python -m app.database.seed
All names, patients and credentials below are fictitious demo values only.
"""

import logging
from datetime import date, time, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.modules.appointments.models import Appointment
from app.modules.appointments.schemas import AppointmentCreate
from app.modules.appointments.service import create_appointment
from app.modules.auth.schemas import RegisterOrganizationRequest
from app.modules.auth.service import register_organization
from app.modules.doctors.models import Department, Doctor, DoctorSchedule
from app.modules.ipd.models import Bed, Room, Ward
from app.modules.ipd.schemas import AdmissionCreate
from app.modules.ipd.service import create_admission
from app.modules.laboratory.models import LabTest
from app.modules.organizations.models import Branch, Organization, SubscriptionPlan
from app.modules.patients.models import Patient
from app.modules.pharmacy.models import Supplier
from app.modules.pharmacy.schemas import PurchaseCreate, PurchaseItemCreate
from app.modules.pharmacy.service import create_purchase
from app.modules.portal.models import PatientPortalAccount
from app.modules.users.models import Membership, User
from app.modules.users.service import create_member

logger = logging.getLogger("mediflow.seed")

DEMO_PASSWORD = "Demo1234!"
PLATFORM_PASSWORD = "Platform123!"


def _get_or_skip_org(db: Session, slug: str) -> Organization | None:
    return db.scalar(select(Organization).where(Organization.slug == slug))


def _create_org(db: Session, *, name: str, slug: str, org_type: str, admin_name: str) -> tuple[Organization, Branch]:
    existing = _get_or_skip_org(db, slug)
    if existing:
        branch = db.scalar(select(Branch).where(Branch.tenant_id == existing.id))
        return existing, branch
    payload = RegisterOrganizationRequest(
        organization_name=name, slug=slug, organization_type=org_type,
        organization_email=f"info@{slug}.example.com", organization_phone="+919800000000",
        branch_name="Main Branch", admin_full_name=admin_name,
        admin_email=f"admin@{slug}.example.com", admin_password=DEMO_PASSWORD,
    )
    register_organization(db, payload, {"ip_address": "127.0.0.1", "user_agent": "seed-script"})
    org = _get_or_skip_org(db, slug)
    branch = db.scalar(select(Branch).where(Branch.tenant_id == org.id))
    print(f"  created {name} ({slug})")
    return org, branch


def _add_staff(db: Session, org: Organization, branch: Branch, *, full_name, email, role, designation=None):
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        return existing
    user, _membership, _temp = create_member(
        db, org.id, full_name=full_name, email=email, role_name=role,
        password=DEMO_PASSWORD, branch_id=branch.id,
    )
    db.commit()
    return user


def _add_doctor(db: Session, org, branch, department, name, email, specialty):
    user = _add_staff(db, org, branch, full_name=name, email=email, role="Doctor", designation=specialty)
    doctor = db.scalar(select(Doctor).where(Doctor.tenant_id == org.id, Doctor.user_id == user.id))
    if doctor is None:
        doctor = Doctor(
            tenant_id=org.id, user_id=user.id, department_id=department.id, specialty=specialty,
            qualifications="MBBS, MD", registration_number=f"REG-{user.id.hex[:8].upper()}",
            consultation_fee=Decimal("500.00"),
        )
        db.add(doctor)
        db.flush()
    if not db.scalar(select(DoctorSchedule).where(DoctorSchedule.doctor_id == doctor.id)):
        for weekday in range(0, 6):
            db.add(
                DoctorSchedule(
                    tenant_id=org.id, doctor_id=doctor.id, branch_id=branch.id, weekday=weekday,
                    start_time=time(9, 0), end_time=time(17, 0), slot_duration_minutes=15,
                )
            )
    db.commit()
    return doctor


def _add_patients(db: Session, org, count, prefix):
    patients = []
    for index in range(count):
        existing = db.scalar(select(Patient).where(Patient.tenant_id == org.id, Patient.first_name == f"{prefix}{index}"))
        if existing:
            patients.append(existing)
            continue
        from app.common.numbers import next_number

        patient = Patient(
            tenant_id=org.id, patient_number=next_number(db, org.id, "patient", "PAT"),
            first_name=f"{prefix}{index}", last_name="Demo", gender=["male", "female", "other"][index % 3],
            date_of_birth=date(1980 + index, 1 + (index % 12), 1 + index),
            phone=f"+91987654{index:04d}", email=f"patient{index}@{org.slug}.example.com",
            address=f"{index + 1} Demo Street, Pune, Maharashtra", blood_group=["O+", "A+", "B+", "AB+"][index % 4],
        )
        db.add(patient)
        patients.append(patient)
    db.commit()
    return patients


def _seed_hospital(db: Session):
    org, branch = _create_org(
        db, name="CityCare Demo Hospital", slug="citycare-demo", org_type="hospital", admin_name="Meena Sharma"
    )
    department = db.scalar(select(Department).where(Department.tenant_id == org.id, Department.name == "General Medicine"))
    if department is None:
        department = Department(tenant_id=org.id, name="General Medicine")
        db.add(department)
        db.commit()

    _add_staff(db, org, branch, full_name="Rohit Reception", email="reception@citycare-demo.example.com", role="Receptionist")
    _add_staff(db, org, branch, full_name="Nurse Kavita", email="nurse@citycare-demo.example.com", role="Nurse")
    _add_staff(db, org, branch, full_name="Pharma Priya", email="pharmacist@citycare-demo.example.com", role="Pharmacist")
    _add_staff(db, org, branch, full_name="Lab Laban", email="lab@citycare-demo.example.com", role="Lab Technician")
    _add_staff(db, org, branch, full_name="Accountant Arun", email="accounts@citycare-demo.example.com", role="Accountant")

    doctors = [
        _add_doctor(db, org, branch, department, "Dr. Ananya Rao", "dr.ananya@citycare-demo.example.com", "General Medicine"),
        _add_doctor(db, org, branch, department, "Dr. Vikram Menon", "dr.vikram@citycare-demo.example.com", "Cardiology"),
    ]
    patients = _add_patients(db, org, 6, "DemoPatient")

    admin = db.scalar(select(User).where(User.email == "admin@citycare-demo.example.com"))
    if not db.scalar(select(Appointment).where(Appointment.tenant_id == org.id)):
        for index in range(8):
            doctor = doctors[index % len(doctors)]
            day = date.today() + timedelta(days=index % 3)
            start_hour = 9 + index
            try:
                create_appointment(
                    db, org.id,
                    AppointmentCreate(
                        branch_id=branch.id, patient_id=patients[index % len(patients)].id, doctor_id=doctor.id,
                        appointment_date=day, start_time=time(start_hour, 0), end_time=time(start_hour, 30),
                        reason="Routine consultation",
                    ),
                    admin.id,
                )
                db.commit()
            except Exception as exc:  # demo conflict / past slot
                db.rollback()
                logger.debug("skipped demo appointment: %s", exc)

    supplier = db.scalar(select(Supplier).where(Supplier.tenant_id == org.id))
    if supplier is None:
        supplier = Supplier(tenant_id=org.id, name="Demo Pharma Distributors", phone="+919800000001")
        db.add(supplier)
        db.commit()

    from app.modules.pharmacy.models import Medicine, MedicineBatch

    if not db.scalar(select(Medicine).where(Medicine.tenant_id == org.id)):
        catalogue = [
            ("Paracetamol 500mg", "Paracetamol", "tablet", 20),
            ("Amoxicillin 500mg", "Amoxicillin", "capsule", 10),
            ("Cetirizine 10mg", "Cetirizine", "tablet", 15),
            ("ORS Sachet", "Oral rehydration salts", "sachet", 5),
        ]
        for name, generic, form, reorder in catalogue:
            medicine = Medicine(
                tenant_id=org.id, medicine_code=f"MED-{name[:3].upper()}-{len(name)}", name=name,
                generic_name=generic, dosage_form=form, unit="unit", reorder_level=reorder,
            )
            db.add(medicine)
        db.commit()
        medicines = list(db.scalars(select(Medicine).where(Medicine.tenant_id == org.id)))
        items = [
            PurchaseItemCreate(
                medicine_id=m.id, batch_number=f"B-{index + 1}-{date.today().year}",
                expiry_date=date.today() + timedelta(days=45 if index == 0 else 365),
                quantity=30 if index == 0 else 100, unit_cost=Decimal("5.00"), selling_price=Decimal("10.00"),
            )
            for index, m in enumerate(medicines)
        ]
        create_purchase(db, org.id, PurchaseCreate(supplier_id=supplier.id, items=items), admin.id)
        db.commit()

    if not db.scalar(select(LabTest).where(LabTest.tenant_id == org.id)):
        for code, name, sample, price in [
            ("CBC", "Complete Blood Count", "blood", "350.00"),
            ("LFT", "Liver Function Test", "blood", "600.00"),
            ("URINE", "Urine Routine", "urine", "200.00"),
            ("TSH", "Thyroid Stimulating Hormone", "blood", "450.00"),
        ]:
            db.add(LabTest(tenant_id=org.id, test_code=code, name=name, sample_type=sample, price=Decimal(price)))
        db.commit()

    if not db.scalar(select(Ward).where(Ward.tenant_id == org.id)):
        general = Ward(tenant_id=org.id, branch_id=branch.id, name="General Ward", ward_type="general", floor="1")
        icu = Ward(tenant_id=org.id, branch_id=branch.id, name="ICU", ward_type="icu", floor="2")
        db.add_all([general, icu])
        db.commit()
        for ward in (general, icu):
            room = Room(tenant_id=org.id, ward_id=ward.id, room_number=f"{ward.name[:3]}-101", capacity=2)
            db.add(room)
            db.commit()
            db.add_all([
                Bed(tenant_id=org.id, room_id=room.id, bed_number="A", status="available"),
                Bed(tenant_id=org.id, room_id=room.id, bed_number="B", status="available"),
            ])
            db.commit()
        bed = db.scalar(select(Bed).where(Bed.tenant_id == org.id, Bed.status == "available"))
        try:
            create_admission(
                db, org.id,
                AdmissionCreate(
                    branch_id=branch.id, patient_id=patients[0].id, attending_doctor_id=doctors[0].id,
                    bed_id=bed.id, admission_reason="Observation for fever",
                ),
                admin.id,
            )
            db.commit()
        except Exception as exc:
            db.rollback()
            logger.warning("could not seed demo admission: %s", exc)

    patient = patients[1]
    if not db.scalar(select(PatientPortalAccount).where(PatientPortalAccount.patient_id == patient.id)):
        try:
            user, _membership, _temp = create_member(
                db, org.id, full_name=f"{patient.first_name} {patient.last_name}",
                email="patient.portal@citycare-demo.example.com", role_name="Patient", password=DEMO_PASSWORD,
            )
            db.add(
                PatientPortalAccount(
                    tenant_id=org.id, patient_id=patient.id, user_id=user.id, status="active",
                    linked_at=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
                )
            )
            db.commit()
        except Exception as exc:
            db.rollback()
            logger.warning("could not seed portal user: %s", exc)
    return org


def _seed_clinic(db: Session):
    org, branch = _create_org(
        db, name="GreenLeaf Demo Clinic", slug="greenleaf-demo", org_type="clinic", admin_name="Sanjay Iyer"
    )
    department = db.scalar(select(Department).where(Department.tenant_id == org.id, Department.name == "Family Medicine"))
    if department is None:
        department = Department(tenant_id=org.id, name="Family Medicine")
        db.add(department)
        db.commit()
    _add_staff(db, org, branch, full_name="Leena Frontdesk", email="reception@greenleaf-demo.example.com", role="Receptionist")
    _add_doctor(db, org, branch, department, "Dr. Farah Khan", "dr.farah@greenleaf-demo.example.com", "Family Medicine")
    _add_patients(db, org, 3, "ClinicPatient")
    return org


def seed_database() -> None:
    db = SessionLocal()
    try:
        platform = db.scalar(select(User).where(User.email == "platform@mediflow.example.com"))
        if platform is None:
            db.add(
                User(
                    email="platform@mediflow.example.com", full_name="Platform Admin",
                    password_hash=hash_password(PLATFORM_PASSWORD), is_platform_admin=True,
                )
            )
            db.commit()
        for name, price in (("Starter", "999.00"), ("Professional", "4999.00")):
            if not db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.name == name)):
                db.add(SubscriptionPlan(name=name, price_monthly=Decimal(price), limits_json={"users": 50}))
        db.commit()

        print("Seeding MediFlow demo data (all data is fictitious)...")
        _seed_hospital(db)
        _seed_clinic(db)
        print("Seed complete.\n")
        print("Demo credentials (local development only):")
        print(f"  Platform admin      platform@mediflow.example.com / {PLATFORM_PASSWORD}")
        print(f"  Hospital admin      admin@citycare-demo.example.com / {DEMO_PASSWORD}")
        print(f"  Clinic admin        admin@greenleaf-demo.example.com / {DEMO_PASSWORD}")
        print(f"  Doctor              dr.ananya@citycare-demo.example.com / {DEMO_PASSWORD}")
        print(f"  Receptionist        reception@citycare-demo.example.com / {DEMO_PASSWORD}")
        print(f"  Nurse               nurse@citycare-demo.example.com / {DEMO_PASSWORD}")
        print(f"  Pharmacist          pharmacist@citycare-demo.example.com / {DEMO_PASSWORD}")
        print(f"  Lab technician      lab@citycare-demo.example.com / {DEMO_PASSWORD}")
        print(f"  Accountant          accounts@citycare-demo.example.com / {DEMO_PASSWORD}")
        print(f"  Patient portal      patient.portal@citycare-demo.example.com / {DEMO_PASSWORD}")
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    seed_database()
