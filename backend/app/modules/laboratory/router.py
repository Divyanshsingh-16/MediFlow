import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query, Request, Response
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Spacer
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.common.audit import record_audit
from app.common.pagination import PageParams, page_params, paginate
from app.common.pdf import BODY, SECTION, build_pdf, data_table
from app.common.schemas import Page
from app.core.deps import AuthContext, client_meta, get_auth_context, module_enabled, require_access
from app.core.errors import Conflict, Forbidden, NotFound
from app.database.session import get_db
from app.modules.doctors.models import Doctor
from app.modules.laboratory.models import (
    LabOrder,
    LabOrderItem,
    LabResult,
    LabResultAmendment,
    LabSample,
    LabTest,
)
from app.modules.laboratory.schemas import (
    AmendmentOut,
    LabOrderCreate,
    LabOrderItemOut,
    LabOrderOut,
    LabResultCreate,
    LabResultOut,
    LabResultUpdate,
    LabTestCreate,
    LabTestOut,
    LabTestUpdate,
    SampleCollectRequest,
    SampleOut,
)
from app.modules.laboratory.service import (
    amend_result,
    collect_sample,
    create_order,
    enter_result,
    get_order,
    get_result,
    get_test,
    verify_result,
)
from app.modules.patients.models import Patient
from app.modules.users.models import User

router = APIRouter(prefix="/laboratory", tags=["laboratory"])


def _require_module(ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)) -> AuthContext:
    if not module_enabled(db, ctx.tenant_id, "laboratory"):
        raise Forbidden("Laboratory module is not enabled")
    return ctx


def _order_out(db: Session, order: LabOrder) -> LabOrderOut:
    patient = db.get(Patient, order.patient_id)
    items = list(db.scalars(select(LabOrderItem).where(LabOrderItem.order_id == order.id)))
    item_out = []
    for item in items:
        test = db.get(LabTest, item.lab_test_id)
        sample = db.scalar(select(LabSample).where(LabSample.order_item_id == item.id))
        result = db.scalar(select(LabResult).where(LabResult.order_item_id == item.id))
        item_out.append(
            LabOrderItemOut(
                id=item.id, lab_test_id=item.lab_test_id, test_code=test.test_code if test else "",
                test_name=test.name if test else "", status=item.status, price=item.price,
                sample=SampleOut.model_validate(sample) if sample else None,
                result=LabResultOut.model_validate(result) if result else None,
            )
        )
    return LabOrderOut(
        id=order.id, order_number=order.order_number, patient_id=order.patient_id,
        patient_name=f"{patient.first_name} {patient.last_name}" if patient else "",
        encounter_id=order.encounter_id, doctor_id=order.doctor_id, priority=order.priority,
        status=order.status, ordered_at=order.ordered_at, created_at=order.created_at, items=item_out,
    )


@router.get("/tests", response_model=list[LabTestOut])
def list_tests(
    q: str | None = None,
    ctx: AuthContext = Depends(require_access("laboratory.read", module="laboratory")),
    db: Session = Depends(get_db),
) -> list[LabTestOut]:
    stmt = select(LabTest).where(LabTest.tenant_id == ctx.tenant_id, LabTest.is_active.is_(True))
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(LabTest.name.ilike(like), LabTest.test_code.ilike(like)))
    return [LabTestOut.model_validate(t) for t in db.scalars(stmt.order_by(LabTest.name))]


@router.post("/tests", response_model=LabTestOut, status_code=201)
def add_test(
    payload: LabTestCreate,
    ctx: AuthContext = Depends(require_access("laboratory.manage", module="laboratory")),
    db: Session = Depends(get_db),
) -> LabTestOut:
    from app.common.numbers import next_number

    code = payload.test_code or next_number(db, ctx.tenant_id, "lab_test", "TEST")
    test = LabTest(tenant_id=ctx.tenant_id, **payload.model_dump(exclude={"test_code"}), test_code=code)
    db.add(test)
    db.commit()
    db.refresh(test)
    return LabTestOut.model_validate(test)


@router.patch("/tests/{test_id}", response_model=LabTestOut)
def edit_test(
    test_id: uuid.UUID,
    payload: LabTestUpdate,
    ctx: AuthContext = Depends(require_access("laboratory.manage", module="laboratory")),
    db: Session = Depends(get_db),
) -> LabTestOut:
    test = get_test(db, ctx.tenant_id, test_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(test, field, value)
    db.commit()
    db.refresh(test)
    return LabTestOut.model_validate(test)


@router.post("/orders", response_model=LabOrderOut, status_code=201)
def place_order(
    payload: LabOrderCreate,
    request: Request,
    ctx: AuthContext = Depends(_require_module),
    db: Session = Depends(get_db),
) -> LabOrderOut:
    if not ({"laboratory.manage", "consultations.create"} & ctx.permissions):
        raise Forbidden("Missing permission to order lab tests")
    order = create_order(
        db, ctx.tenant_id, patient_id=payload.patient_id, encounter_id=payload.encounter_id,
        doctor_id=payload.doctor_id, priority=payload.priority, test_ids=payload.test_ids,
    )
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="laboratory.order_created",
        resource_type="lab_order", resource_id=order.id, **client_meta(request),
    )
    db.commit()
    db.refresh(order)
    return _order_out(db, order)


@router.get("/orders", response_model=Page[LabOrderOut])
def list_orders(
    params: PageParams = Depends(page_params),
    status: str | None = None,
    patient_id: uuid.UUID | None = None,
    ctx: AuthContext = Depends(require_access("laboratory.read", module="laboratory")),
    db: Session = Depends(get_db),
) -> Page[LabOrderOut]:
    stmt = select(LabOrder).where(LabOrder.tenant_id == ctx.tenant_id)
    if status:
        stmt = stmt.where(LabOrder.status == status)
    if patient_id:
        stmt = stmt.where(LabOrder.patient_id == patient_id)
    stmt = stmt.order_by(LabOrder.created_at.desc())
    page = paginate(db, stmt, params)
    page["items"] = [_order_out(db, o) for o in page["items"]]
    return page


@router.get("/orders/{order_id}", response_model=LabOrderOut)
def read_order(
    order_id: uuid.UUID,
    ctx: AuthContext = Depends(require_access("laboratory.read", module="laboratory")),
    db: Session = Depends(get_db),
) -> LabOrderOut:
    return _order_out(db, get_order(db, ctx.tenant_id, order_id))


@router.post("/samples/collect", response_model=SampleOut, status_code=201)
def collect(
    payload: SampleCollectRequest,
    ctx: AuthContext = Depends(require_access("laboratory.manage", module="laboratory")),
    db: Session = Depends(get_db),
) -> SampleOut:
    sample = collect_sample(
        db, ctx.tenant_id, order_item_id=payload.order_item_id, sample_type=payload.sample_type,
        collected_by=ctx.user_id,
    )
    db.commit()
    db.refresh(sample)
    return SampleOut.model_validate(sample)


@router.post("/results", response_model=LabResultOut, status_code=201)
def add_result(
    payload: LabResultCreate,
    request: Request,
    ctx: AuthContext = Depends(require_access("laboratory.results.enter", module="laboratory")),
    db: Session = Depends(get_db),
) -> LabResultOut:
    result = enter_result(
        db, ctx.tenant_id, order_item_id=payload.order_item_id, entered_by=ctx.user_id,
        result_value=payload.result_value, result_unit=payload.result_unit,
        reference_range=payload.reference_range, interpretation=payload.interpretation,
    )
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="laboratory.result_entered",
        resource_type="lab_result", resource_id=result.id, **client_meta(request),
    )
    db.commit()
    db.refresh(result)
    return LabResultOut.model_validate(result)


@router.patch("/results/{result_id}", response_model=LabResultOut)
def amend(
    result_id: uuid.UUID,
    payload: LabResultUpdate,
    request: Request,
    ctx: AuthContext = Depends(require_access("laboratory.results.enter", module="laboratory")),
    db: Session = Depends(get_db),
) -> LabResultOut:
    result = get_result(db, ctx.tenant_id, result_id)
    amend_result(db, ctx.tenant_id, result, payload, ctx.user_id)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="laboratory.result_amended",
        resource_type="lab_result", resource_id=result.id, metadata={"reason": payload.reason},
        **client_meta(request),
    )
    db.commit()
    db.refresh(result)
    return LabResultOut.model_validate(result)


@router.post("/results/{result_id}/verify", response_model=LabResultOut)
def verify(
    result_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(require_access("laboratory.results.verify", module="laboratory")),
    db: Session = Depends(get_db),
) -> LabResultOut:
    result = get_result(db, ctx.tenant_id, result_id)
    verify_result(db, ctx.tenant_id, result, ctx.user_id)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="laboratory.result_verified",
        resource_type="lab_result", resource_id=result.id, **client_meta(request),
    )
    db.commit()
    db.refresh(result)
    return LabResultOut.model_validate(result)


@router.post("/results/{result_id}/release", response_model=LabResultOut)
def release(
    result_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(require_access("laboratory.results.verify", module="laboratory")),
    db: Session = Depends(get_db),
) -> LabResultOut:
    result = get_result(db, ctx.tenant_id, result_id)
    if result.status != "verified":
        raise Conflict("Only verified results can be released to the patient")
    result.released_to_patient = True
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="laboratory.result_released",
        resource_type="lab_result", resource_id=result.id, **client_meta(request),
    )
    db.commit()
    db.refresh(result)
    return LabResultOut.model_validate(result)


@router.get("/results/{result_id}/amendments", response_model=list[AmendmentOut])
def amendments(
    result_id: uuid.UUID,
    ctx: AuthContext = Depends(require_access("laboratory.read", module="laboratory")),
    db: Session = Depends(get_db),
) -> list[AmendmentOut]:
    get_result(db, ctx.tenant_id, result_id)
    rows = db.scalars(select(LabResultAmendment).where(LabResultAmendment.lab_result_id == result_id))
    return [AmendmentOut.model_validate(a) for a in rows]


@router.get("/results/{result_id}/report")
def result_report(
    result_id: uuid.UUID,
    ctx: AuthContext = Depends(require_access("laboratory.read", module="laboratory")),
    db: Session = Depends(get_db),
) -> Response:
    result = get_result(db, ctx.tenant_id, result_id)
    item = db.get(LabOrderItem, result.order_item_id)
    test = db.get(LabTest, item.lab_test_id)
    order = db.get(LabOrder, item.order_id)
    patient = db.get(Patient, order.patient_id)
    doctor = db.get(Doctor, order.doctor_id) if order.doctor_id else None
    doctor_user = db.get(User, doctor.user_id) if doctor else None
    verifier = db.get(User, result.verified_by) if result.verified_by else None
    story = [
        Paragraph("Result", SECTION),
        data_table(
            [["Test", "Result", "Unit", "Reference range", "Interpretation"],
             [test.name if test else "-", result.result_value, result.result_unit or "-",
              result.reference_range or "-", result.interpretation or "-"]],
            [45 * mm, 32 * mm, 20 * mm, 38 * mm, 35 * mm],
        ),
        Spacer(1, 12),
        Paragraph(
            f"Verified by: {verifier.full_name if verifier else '-'} | "
            f"Verified at: {result.verified_at.strftime('%d %b %Y %H:%M') if result.verified_at else '-'}", BODY,
        ),
        Paragraph(f"Order: {order.order_number} | Priority: {order.priority}", BODY),
    ]
    pdf = build_pdf(
        title="Laboratory Report",
        organization=ctx.tenant.name,
        subtitle="Diagnostic report",
        meta_rows=[
            ("Patient", f"{patient.first_name} {patient.last_name} ({patient.patient_number})" if patient else "-"),
            ("Age / Gender", f"{patient.date_of_birth or '-'} / {patient.gender or '-'}" if patient else "-"),
            ("Ordered by", doctor_user.full_name if doctor_user else "-"),
            ("Status", result.status),
        ],
        story=story,
        footer_text="Results are only valid when verified by an authorized laboratory professional.",
    )
    return Response(
        content=pdf, media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="lab-{result.id}.pdf"'},
    )
