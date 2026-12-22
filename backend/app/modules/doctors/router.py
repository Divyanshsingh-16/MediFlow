import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.common.audit import record_audit
from app.common.pagination import PageParams, apply_sort, page_params, paginate
from app.common.schemas import Page
from app.core.deps import AuthContext, require_permission
from app.core.errors import Conflict, NotFound
from app.database.session import get_db
from app.modules.doctors.models import Department, Doctor, DoctorSchedule, Staff
from app.modules.doctors.schemas import (
    DepartmentCreate,
    DepartmentOut,
    DoctorCreate,
    DoctorCreated,
    DoctorOut,
    DoctorUpdate,
    ScheduleCreate,
    ScheduleOut,
    StaffCreate,
    StaffCreated,
    StaffOut,
    StaffUpdate,
)
from app.modules.organizations.models import Branch
from app.modules.users.models import Membership, User
from app.modules.users.service import create_member, membership_roles

router = APIRouter(tags=["doctors and staff"])


def _doctor_out(db: Session, doctor: Doctor) -> DoctorOut:
    user = db.get(User, doctor.user_id)
    department = db.get(Department, doctor.department_id) if doctor.department_id else None
    return DoctorOut(
        id=doctor.id,
        user_id=doctor.user_id,
        full_name=user.full_name,
        email=user.email,
        phone=user.phone,
        department_id=doctor.department_id,
        department_name=department.name if department else None,
        registration_number=doctor.registration_number,
        specialty=doctor.specialty,
        qualifications=doctor.qualifications,
        consultation_fee=doctor.consultation_fee,
        is_active=doctor.is_active,
    )


def _staff_out(db: Session, staff: Staff) -> StaffOut:
    user = db.get(User, staff.user_id)
    membership = db.scalar(
        select(Membership).where(Membership.tenant_id == staff.tenant_id, Membership.user_id == staff.user_id)
    )
    return StaffOut(
        id=staff.id,
        user_id=staff.user_id,
        membership_id=membership.id if membership else None,
        full_name=user.full_name,
        email=user.email,
        phone=user.phone,
        designation=staff.designation,
        department_id=staff.department_id,
        employee_code=staff.employee_code,
        employment_status=staff.employment_status,
        roles=membership_roles(db, membership.id) if membership else [],
    )


@router.get("/departments", response_model=list[DepartmentOut])
def list_departments(
    ctx: AuthContext = Depends(require_permission("patients.read")), db: Session = Depends(get_db)
) -> list[DepartmentOut]:
    rows = db.scalars(select(Department).where(Department.tenant_id == ctx.tenant_id).order_by(Department.name))
    return [DepartmentOut.model_validate(d) for d in rows]


@router.post("/departments", response_model=DepartmentOut, status_code=201)
def create_department(
    payload: DepartmentCreate,
    ctx: AuthContext = Depends(require_permission("settings.manage")),
    db: Session = Depends(get_db),
) -> DepartmentOut:
    department = Department(tenant_id=ctx.tenant_id, **payload.model_dump())
    db.add(department)
    db.commit()
    db.refresh(department)
    return DepartmentOut.model_validate(department)


@router.get("/doctors", response_model=Page[DoctorOut])
def list_doctors(
    params: PageParams = Depends(page_params),
    active_only: bool = Query(False),
    ctx: AuthContext = Depends(require_permission("appointments.read")),
    db: Session = Depends(get_db),
) -> Page[DoctorOut]:
    stmt = (
        select(Doctor)
        .join(User, User.id == Doctor.user_id)
        .where(Doctor.tenant_id == ctx.tenant_id)
    )
    if params.q:
        like = f"%{params.q.lower()}%"
        stmt = stmt.where(or_(User.full_name.ilike(like), User.email.ilike(like), Doctor.specialty.ilike(like)))
    if active_only:
        stmt = stmt.where(Doctor.is_active.is_(True))
    stmt = apply_sort(stmt, Doctor, params, {"consultation_fee", "created_at"}, Doctor.created_at)
    page = paginate(db, stmt, params)
    page["items"] = [_doctor_out(db, d) for d in page["items"]]
    return page


@router.post("/doctors", response_model=DoctorCreated, status_code=201)
def create_doctor(
    payload: DoctorCreate,
    ctx: AuthContext = Depends(require_permission("doctors.manage")),
    db: Session = Depends(get_db),
) -> DoctorCreated:
    if payload.department_id and db.get(Department, payload.department_id) is None:
        raise NotFound("Department not found")
    user, _membership, temporary_password = create_member(
        db, ctx.tenant_id, full_name=payload.full_name, email=payload.email, phone=payload.phone,
        role_name="Doctor", password=payload.password,
    )
    doctor = Doctor(
        tenant_id=ctx.tenant_id, user_id=user.id, department_id=payload.department_id,
        registration_number=payload.registration_number, specialty=payload.specialty,
        qualifications=payload.qualifications, consultation_fee=payload.consultation_fee,
    )
    db.add(doctor)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="doctor.created",
        resource_type="doctor", resource_id=doctor.id,
    )
    db.commit()
    db.refresh(doctor)
    return DoctorCreated(**_doctor_out(db, doctor).model_dump(), temporary_password=temporary_password)


@router.patch("/doctors/{doctor_id}", response_model=DoctorOut)
def update_doctor(
    doctor_id: uuid.UUID,
    payload: DoctorUpdate,
    ctx: AuthContext = Depends(require_permission("doctors.manage")),
    db: Session = Depends(get_db),
) -> DoctorOut:
    doctor = db.scalar(select(Doctor).where(Doctor.id == doctor_id, Doctor.tenant_id == ctx.tenant_id))
    if doctor is None:
        raise NotFound("Doctor not found")
    user = db.get(User, doctor.user_id)
    data = payload.model_dump(exclude_unset=True)
    for field in ("full_name", "phone"):
        if field in data:
            setattr(user, field, data.pop(field))
    for field, value in data.items():
        setattr(doctor, field, value)
    db.commit()
    db.refresh(doctor)
    return _doctor_out(db, doctor)


@router.get("/doctors/{doctor_id}/schedules", response_model=list[ScheduleOut])
def list_schedules(
    doctor_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("appointments.read")),
    db: Session = Depends(get_db),
) -> list[ScheduleOut]:
    doctor = db.scalar(select(Doctor).where(Doctor.id == doctor_id, Doctor.tenant_id == ctx.tenant_id))
    if doctor is None:
        raise NotFound("Doctor not found")
    rows = db.scalars(select(DoctorSchedule).where(DoctorSchedule.doctor_id == doctor_id))
    return [ScheduleOut.model_validate(s) for s in rows]


@router.post("/doctors/{doctor_id}/schedules", response_model=ScheduleOut, status_code=201)
def create_schedule(
    doctor_id: uuid.UUID,
    payload: ScheduleCreate,
    ctx: AuthContext = Depends(require_permission("doctors.manage")),
    db: Session = Depends(get_db),
) -> ScheduleOut:
    doctor = db.scalar(select(Doctor).where(Doctor.id == doctor_id, Doctor.tenant_id == ctx.tenant_id))
    if doctor is None:
        raise NotFound("Doctor not found")
    branch = db.scalar(select(Branch).where(Branch.id == payload.branch_id, Branch.tenant_id == ctx.tenant_id))
    if branch is None:
        raise NotFound("Branch not found")
    overlap = db.scalar(
        select(DoctorSchedule).where(
            DoctorSchedule.doctor_id == doctor_id,
            DoctorSchedule.branch_id == payload.branch_id,
            DoctorSchedule.weekday == payload.weekday,
            DoctorSchedule.start_time < payload.end_time,
            DoctorSchedule.end_time > payload.start_time,
        )
    )
    if overlap:
        raise Conflict("Schedule overlaps an existing schedule")
    schedule = DoctorSchedule(tenant_id=ctx.tenant_id, doctor_id=doctor_id, **payload.model_dump())
    db.add(schedule)
    db.commit()
    db.refresh(schedule)
    return ScheduleOut.model_validate(schedule)


@router.get("/staff", response_model=Page[StaffOut])
def list_staff(
    params: PageParams = Depends(page_params),
    ctx: AuthContext = Depends(require_permission("staff.manage")),
    db: Session = Depends(get_db),
) -> Page[StaffOut]:
    stmt = (
        select(Staff).join(User, User.id == Staff.user_id).where(Staff.tenant_id == ctx.tenant_id)
    )
    if params.q:
        like = f"%{params.q.lower()}%"
        stmt = stmt.where(or_(User.full_name.ilike(like), User.email.ilike(like), Staff.designation.ilike(like)))
    stmt = apply_sort(stmt, Staff, params, {"created_at"}, Staff.created_at)
    page = paginate(db, stmt, params)
    page["items"] = [_staff_out(db, s) for s in page["items"]]
    return page


@router.post("/staff", response_model=StaffCreated, status_code=201)
def create_staff(
    payload: StaffCreate,
    ctx: AuthContext = Depends(require_permission("staff.manage")),
    db: Session = Depends(get_db),
) -> StaffCreated:
    user, membership, temporary_password = create_member(
        db, ctx.tenant_id, full_name=payload.full_name, email=payload.email, phone=payload.phone,
        role_name=payload.role_name, password=payload.password, branch_id=payload.branch_id,
    )
    staff = Staff(
        tenant_id=ctx.tenant_id, user_id=user.id, department_id=payload.department_id,
        designation=payload.designation, employee_code=payload.employee_code, employment_status="active",
    )
    db.add(staff)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="staff.created",
        resource_type="staff", resource_id=staff.id, metadata={"role": payload.role_name},
    )
    db.commit()
    db.refresh(staff)
    return StaffCreated(**_staff_out(db, staff).model_dump(), temporary_password=temporary_password)


@router.patch("/staff/{staff_id}", response_model=StaffOut)
def update_staff(
    staff_id: uuid.UUID,
    payload: StaffUpdate,
    ctx: AuthContext = Depends(require_permission("staff.manage")),
    db: Session = Depends(get_db),
) -> StaffOut:
    staff = db.scalar(select(Staff).where(Staff.id == staff_id, Staff.tenant_id == ctx.tenant_id))
    if staff is None:
        raise NotFound("Staff not found")
    user = db.get(User, staff.user_id)
    data = payload.model_dump(exclude_unset=True)
    for field in ("full_name", "phone"):
        if field in data:
            setattr(user, field, data.pop(field))
    for field, value in data.items():
        setattr(staff, field, value)
    db.commit()
    db.refresh(staff)
    return _staff_out(db, staff)
