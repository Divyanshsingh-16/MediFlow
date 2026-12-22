import uuid
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import AuthContext, require_permission
from app.database.session import get_db
from app.modules.appointments.models import Appointment
from app.modules.billing.models import Invoice, Payment, Refund
from app.modules.doctors.models import Doctor
from app.modules.encounters.models import ClinicalNote, Encounter
from app.modules.ipd.models import Admission, Bed, BedAllocation
from app.modules.laboratory.models import LabOrder, LabOrderItem, LabResult, LabTest
from app.modules.opd.models import OpdToken
from app.modules.patients.models import Patient
from app.modules.pharmacy.models import Medicine, MedicineBatch, PharmacySale
from app.modules.prescriptions.models import Prescription
from app.modules.users.models import User

router = APIRouter(prefix="/reports", tags=["reports"])


def _day_start(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=timezone.utc)


@router.get("/dashboard")
def dashboard(
    ctx: AuthContext = Depends(require_permission("reports.read")), db: Session = Depends(get_db)
) -> dict:
    tenant = ctx.tenant_id
    today = date.today()
    branch_filter = ctx.branch_id

    def count(stmt) -> int:
        return int(db.scalar(stmt) or 0)

    appointments_today = select(func.count(Appointment.id)).where(
        Appointment.tenant_id == tenant, Appointment.appointment_date == today
    )
    if branch_filter:
        appointments_today = appointments_today.where(Appointment.branch_id == branch_filter)
    revenue_today = db.scalar(
        select(func.coalesce(func.sum(Payment.amount), 0))
        .join(Invoice, Invoice.id == Payment.invoice_id)
        .where(Invoice.tenant_id == tenant, Payment.paid_at >= _day_start(today))
    )
    pending_payments = db.scalar(
        select(func.coalesce(func.sum(Invoice.balance_amount), 0)).where(
            Invoice.tenant_id == tenant, Invoice.status.in_(["unpaid", "partially_paid"])
        )
    )
    beds_total = count(select(func.count(Bed.id)).where(Bed.tenant_id == tenant))
    beds_occupied = count(
        select(func.count(BedAllocation.id)).where(
            BedAllocation.tenant_id == tenant, BedAllocation.released_at.is_(None)
        )
    )
    low_stock_count = count(
        select(func.count())
        .select_from(
            select(Medicine.id)
            .outerjoin(MedicineBatch, MedicineBatch.medicine_id == Medicine.id)
            .where(Medicine.tenant_id == tenant, Medicine.is_active.is_(True))
            .group_by(Medicine.id, Medicine.reorder_level)
            .having(func.coalesce(func.sum(MedicineBatch.quantity_available), 0) <= Medicine.reorder_level)
            .subquery()
        )
    )
    metrics = {
        "patients_total": count(select(func.count(Patient.id)).where(Patient.tenant_id == tenant)),
        "appointments_today": count(appointments_today),
        "patients_waiting": count(
            select(func.count(OpdToken.id)).where(
                OpdToken.tenant_id == tenant, OpdToken.token_date == today, OpdToken.status == "waiting"
            )
        ),
        "completed_consultations": count(
            select(func.count(Encounter.id)).where(
                Encounter.tenant_id == tenant, Encounter.status == "completed", Encounter.completed_at >= _day_start(today)
            )
        ),
        "active_doctors": count(select(func.count(Doctor.id)).where(Doctor.tenant_id == tenant, Doctor.is_active.is_(True))),
        "revenue_today": revenue_today or Decimal("0"),
        "pending_payments": pending_payments or Decimal("0"),
        "beds_total": beds_total,
        "beds_available": max(beds_total - beds_occupied, 0),
        "beds_occupied": beds_occupied,
        "pending_lab_orders": count(
            select(func.count(LabOrder.id)).where(LabOrder.tenant_id == tenant, LabOrder.status != "completed")
        ),
        "low_stock_count": low_stock_count,
        "dispensed_today": count(
            select(func.count(PharmacySale.id)).where(
                PharmacySale.tenant_id == tenant, PharmacySale.created_at >= _day_start(today)
            )
        ),
        "pending_prescriptions": count(
            select(func.count(Prescription.id)).where(
                Prescription.tenant_id == tenant, Prescription.status.in_(["issued", "partially_dispensed"])
            )
        ),
        "samples_to_collect": count(
            select(func.count(LabOrderItem.id))
            .join(LabOrder, LabOrder.id == LabOrderItem.order_id)
            .where(LabOrder.tenant_id == tenant, LabOrderItem.status == "ordered")
        ),
        "results_awaiting_verification": count(
            select(func.count(LabResult.id)).where(
                LabResult.tenant_id == tenant, LabResult.status == "pending_verification"
            )
        ),
    }
    doctor = db.scalar(select(Doctor).where(Doctor.tenant_id == tenant, Doctor.user_id == ctx.user_id))
    if doctor:
        metrics.update({
            "doctor_appointments_today": count(
                select(func.count(Appointment.id)).where(
                    Appointment.tenant_id == tenant, Appointment.doctor_id == doctor.id,
                    Appointment.appointment_date == today,
                )
            ),
            "doctor_waiting": count(
                select(func.count(OpdToken.id)).where(
                    OpdToken.tenant_id == tenant, OpdToken.doctor_id == doctor.id,
                    OpdToken.token_date == today, OpdToken.status.in_(["waiting", "called"]),
                )
            ),
            "doctor_followups": count(
                select(func.count(ClinicalNote.id)).where(
                    ClinicalNote.tenant_id == tenant, ClinicalNote.follow_up_date >= today
                )
            ),
        })
    return {"date": today.isoformat(), "roles": ctx.roles, **metrics}


@router.get("/revenue")
def revenue(
    date_from: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    date_to: date = Query(default_factory=date.today),
    branch_id: uuid.UUID | None = None,
    ctx: AuthContext = Depends(require_permission("reports.read")),
    db: Session = Depends(get_db),
) -> dict:
    branch = branch_id or ctx.branch_id
    payment_stmt = (
        select(func.date(Payment.paid_at), Payment.payment_method, func.sum(Payment.amount))
        .join(Invoice, Invoice.id == Payment.invoice_id)
        .where(
            Invoice.tenant_id == ctx.tenant_id,
            Payment.paid_at >= _day_start(date_from),
            Payment.paid_at <= datetime.combine(date_to, time.max, tzinfo=timezone.utc),
            Payment.status == "completed",
        )
        .group_by(func.date(Payment.paid_at), Payment.payment_method)
    )
    if branch:
        payment_stmt = payment_stmt.where(Invoice.branch_id == branch)
    rows = db.execute(payment_stmt).all()
    by_day: dict[str, Decimal] = {}
    by_method: dict[str, Decimal] = {}
    total = Decimal("0")
    for day, method, amount in rows:
        amount = Decimal(amount or 0)
        by_day[str(day)] = by_day.get(str(day), Decimal("0")) + amount
        by_method[method] = by_method.get(method, Decimal("0")) + amount
        total += amount
    refunded = db.scalar(
        select(func.coalesce(func.sum(Refund.amount), 0)).where(
            Refund.tenant_id == ctx.tenant_id, Refund.status == "approved",
            Refund.refunded_at >= _day_start(date_from),
            Refund.refunded_at <= datetime.combine(date_to, time.max, tzinfo=timezone.utc),
        )
    ) or Decimal("0")
    return {
        "date_from": date_from.isoformat(), "date_to": date_to.isoformat(),
        "total_collected": total, "total_refunded": refunded, "net": total - refunded,
        "by_day": [{"date": k, "amount": v} for k, v in sorted(by_day.items())],
        "by_method": [{"method": k, "amount": v} for k, v in sorted(by_method.items())],
    }


@router.get("/appointments")
def appointment_report(
    date_from: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    date_to: date = Query(default_factory=date.today),
    ctx: AuthContext = Depends(require_permission("reports.read")),
    db: Session = Depends(get_db),
) -> dict:
    status_rows = db.execute(
        select(Appointment.status, func.count(Appointment.id))
        .where(
            Appointment.tenant_id == ctx.tenant_id,
            Appointment.appointment_date >= date_from, Appointment.appointment_date <= date_to,
        )
        .group_by(Appointment.status)
    ).all()
    doctor_rows = db.execute(
        select(User.full_name, func.count(Appointment.id))
        .join(Doctor, Doctor.id == Appointment.doctor_id)
        .join(User, User.id == Doctor.user_id)
        .where(
            Appointment.tenant_id == ctx.tenant_id,
            Appointment.appointment_date >= date_from, Appointment.appointment_date <= date_to,
        )
        .group_by(User.full_name)
        .order_by(func.count(Appointment.id).desc())
    ).all()
    daily = db.execute(
        select(Appointment.appointment_date, func.count(Appointment.id))
        .where(
            Appointment.tenant_id == ctx.tenant_id,
            Appointment.appointment_date >= date_from, Appointment.appointment_date <= date_to,
        )
        .group_by(Appointment.appointment_date).order_by(Appointment.appointment_date)
    ).all()
    return {
        "by_status": [{"status": s, "count": c} for s, c in status_rows],
        "by_doctor": [{"doctor": d, "count": c} for d, c in doctor_rows],
        "by_day": [{"date": str(d), "count": c} for d, c in daily],
        "total": sum(c for _, c in status_rows),
    }


@router.get("/patients")
def patient_report(
    date_from: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    date_to: date = Query(default_factory=date.today),
    ctx: AuthContext = Depends(require_permission("reports.read")),
    db: Session = Depends(get_db),
) -> dict:
    total = int(db.scalar(select(func.count(Patient.id)).where(Patient.tenant_id == ctx.tenant_id)) or 0)
    daily = db.execute(
        select(Patient.registration_date, func.count(Patient.id))
        .where(
            Patient.tenant_id == ctx.tenant_id,
            Patient.registration_date >= date_from, Patient.registration_date <= date_to,
        )
        .group_by(Patient.registration_date).order_by(Patient.registration_date)
    ).all()
    gender = db.execute(
        select(Patient.gender, func.count(Patient.id))
        .where(Patient.tenant_id == ctx.tenant_id).group_by(Patient.gender)
    ).all()
    new_total = sum(c for _, c in daily)
    return {
        "total_patients": total, "new_patients": new_total,
        "by_day": [{"date": str(d), "count": c} for d, c in daily],
        "by_gender": [{"gender": g or "unspecified", "count": c} for g, c in gender],
    }


@router.get("/pharmacy")
def pharmacy_report(
    date_from: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    date_to: date = Query(default_factory=date.today),
    ctx: AuthContext = Depends(require_permission("reports.read")),
    db: Session = Depends(get_db),
) -> dict:
    stock_value = db.scalar(
        select(func.coalesce(func.sum(MedicineBatch.quantity_available * MedicineBatch.selling_price), 0)).where(
            MedicineBatch.tenant_id == ctx.tenant_id
        )
    )
    expiring = int(
        db.scalar(
            select(func.count(MedicineBatch.id)).where(
                MedicineBatch.tenant_id == ctx.tenant_id,
                MedicineBatch.quantity_available > 0,
                MedicineBatch.expiry_date <= date.today() + timedelta(days=30),
            )
        ) or 0
    )
    sales = db.scalar(
        select(func.coalesce(func.sum(PharmacySale.total_amount), 0)).where(
            PharmacySale.tenant_id == ctx.tenant_id,
            PharmacySale.sale_date >= date_from, PharmacySale.sale_date <= date_to,
        )
    )
    return {"stock_value": stock_value or Decimal("0"), "expiring_30_days": expiring, "sales_total": sales or Decimal("0")}


@router.get("/laboratory")
def laboratory_report(
    date_from: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    date_to: date = Query(default_factory=date.today),
    ctx: AuthContext = Depends(require_permission("reports.read")),
    db: Session = Depends(get_db),
) -> dict:
    pending = int(
        db.scalar(select(func.count(LabOrder.id)).where(LabOrder.tenant_id == ctx.tenant_id, LabOrder.status != "completed")) or 0
    )
    completed = int(
        db.scalar(
            select(func.count(LabOrder.id)).where(
                LabOrder.tenant_id == ctx.tenant_id, LabOrder.status == "completed",
                LabOrder.created_at >= _day_start(date_from),
            )
        ) or 0
    )
    by_test = db.execute(
        select(LabTest.name, func.count(LabOrderItem.id), func.coalesce(func.sum(LabOrderItem.price), 0))
        .join(LabOrderItem, LabOrderItem.lab_test_id == LabTest.id)
        .join(LabOrder, LabOrder.id == LabOrderItem.order_id)
        .where(
            LabTest.tenant_id == ctx.tenant_id,
            LabOrder.created_at >= _day_start(date_from),
            LabOrder.created_at <= datetime.combine(date_to, time.max, tzinfo=timezone.utc),
        )
        .group_by(LabTest.name)
    ).all()
    return {
        "pending_orders": pending, "completed_orders": completed,
        "by_test": [{"test": t, "count": c, "revenue": r} for t, c, r in by_test],
    }


@router.get("/bed-occupancy")
def bed_occupancy(
    ctx: AuthContext = Depends(require_permission("reports.read")), db: Session = Depends(get_db)
) -> dict:
    from app.modules.ipd.models import Room, Ward

    total = int(db.scalar(select(func.count(Bed.id)).where(Bed.tenant_id == ctx.tenant_id)) or 0)
    occupied = int(
        db.scalar(
            select(func.count(BedAllocation.id)).where(
                BedAllocation.tenant_id == ctx.tenant_id, BedAllocation.released_at.is_(None)
            )
        ) or 0
    )
    by_ward = db.execute(
        select(Ward.name, func.count(Bed.id))
        .join(Room, Room.ward_id == Ward.id)
        .join(Bed, Bed.room_id == Room.id)
        .where(Ward.tenant_id == ctx.tenant_id)
        .group_by(Ward.name)
    ).all()
    return {
        "total_beds": total, "occupied_beds": occupied, "available_beds": max(total - occupied, 0),
        "occupancy_percentage": round((occupied / total) * 100, 1) if total else 0,
        "by_ward": [{"ward": w, "beds": c} for w, c in by_ward],
    }
