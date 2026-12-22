import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.numbers import next_number
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.modules.laboratory.models import (
    LabOrder,
    LabOrderItem,
    LabResult,
    LabResultAmendment,
    LabSample,
    LabTest,
)
from app.modules.patients.models import Patient


def _now() -> datetime:
    return datetime.now(timezone.utc)


def get_test(db: Session, tenant_id: uuid.UUID, test_id: uuid.UUID) -> LabTest:
    test = db.scalar(select(LabTest).where(LabTest.id == test_id, LabTest.tenant_id == tenant_id))
    if test is None:
        raise NotFound("Lab test not found")
    return test


def get_order(db: Session, tenant_id: uuid.UUID, order_id: uuid.UUID) -> LabOrder:
    order = db.scalar(select(LabOrder).where(LabOrder.id == order_id, LabOrder.tenant_id == tenant_id))
    if order is None:
        raise NotFound("Lab order not found")
    return order


def get_order_item(db: Session, tenant_id: uuid.UUID, item_id: uuid.UUID) -> LabOrderItem:
    item = db.scalar(
        select(LabOrderItem)
        .join(LabOrder, LabOrder.id == LabOrderItem.order_id)
        .where(LabOrderItem.id == item_id, LabOrder.tenant_id == tenant_id)
    )
    if item is None:
        raise NotFound("Lab order item not found")
    return item


def get_result(db: Session, tenant_id: uuid.UUID, result_id: uuid.UUID) -> LabResult:
    result = db.scalar(
        select(LabResult).where(LabResult.id == result_id, LabResult.tenant_id == tenant_id)
    )
    if result is None:
        raise NotFound("Lab result not found")
    return result


def create_order(db: Session, tenant_id: uuid.UUID, *, patient_id, encounter_id, doctor_id, priority, test_ids) -> LabOrder:
    patient = db.scalar(select(Patient).where(Patient.id == patient_id, Patient.tenant_id == tenant_id))
    if patient is None:
        raise NotFound("Patient not found")
    tests = [get_test(db, tenant_id, test_id) for test_id in test_ids]
    order = LabOrder(
        tenant_id=tenant_id, patient_id=patient_id, encounter_id=encounter_id, doctor_id=doctor_id,
        order_number=next_number(db, tenant_id, "lab_order", "LAB"), priority=priority,
        status="ordered", ordered_at=_now(),
    )
    db.add(order)
    db.flush()
    for test in tests:
        db.add(
            LabOrderItem(tenant_id=tenant_id, order_id=order.id, lab_test_id=test.id, status="ordered", price=test.price)
        )
    db.flush()
    return order


def collect_sample(db: Session, tenant_id: uuid.UUID, *, order_item_id, sample_type, collected_by) -> LabSample:
    item = get_order_item(db, tenant_id, order_item_id)
    if item.status not in {"ordered", "result_entered"}:
        if item.status in {"sample_collected", "verified", "completed"}:
            raise Conflict("Sample already collected")
    existing = db.scalar(select(LabSample).where(LabSample.order_item_id == item.id))
    if existing:
        raise Conflict("Sample already collected")
    sample = LabSample(
        tenant_id=tenant_id, order_item_id=item.id,
        sample_number=next_number(db, tenant_id, "lab_sample", "SMP"),
        sample_type=sample_type, collected_by=collected_by, collected_at=_now(), status="collected",
    )
    db.add(sample)
    item.status = "sample_collected"
    order = db.get(LabOrder, item.order_id)
    if order.status == "ordered":
        order.status = "in_progress"
    db.flush()
    return sample


def enter_result(db: Session, tenant_id: uuid.UUID, *, order_item_id, entered_by, **values) -> LabResult:
    item = get_order_item(db, tenant_id, order_item_id)
    if item.status == "verified":
        raise Conflict("Verified results must be amended, not re-entered")
    existing = db.scalar(select(LabResult).where(LabResult.order_item_id == item.id))
    if existing is not None:
        raise Conflict("A result already exists for this item; amend it instead")
    result = LabResult(
        tenant_id=tenant_id, order_item_id=item.id, entered_by=entered_by,
        status="pending_verification", **values,
    )
    db.add(result)
    item.status = "result_entered"
    order = db.get(LabOrder, item.order_id)
    order.status = "in_progress"
    db.flush()
    return result


def amend_result(db: Session, tenant_id: uuid.UUID, result: LabResult, payload, amended_by: uuid.UUID) -> LabResult:
    if result.status == "verified" and not payload.reason:
        raise ValidationFailed("A reason is required to amend a verified result")
    db.add(
        LabResultAmendment(
            tenant_id=tenant_id, lab_result_id=result.id, previous_value=result.result_value,
            new_value=payload.result_value, reason=payload.reason, amended_by=amended_by,
        )
    )
    result.result_value = payload.result_value
    result.result_unit = payload.result_unit
    result.reference_range = payload.reference_range
    result.interpretation = payload.interpretation
    if result.status == "verified":
        result.status = "pending_verification"
        result.verified_by = None
        result.verified_at = None
    db.flush()
    return result


def verify_result(db: Session, tenant_id: uuid.UUID, result: LabResult, verifier: uuid.UUID) -> LabResult:
    if result.status != "pending_verification":
        raise Conflict(f"Result cannot be verified from status {result.status}")
    result.status = "verified"
    result.verified_by = verifier
    result.verified_at = _now()
    item = db.get(LabOrderItem, result.order_item_id)
    item.status = "verified"
    order = db.get(LabOrder, item.order_id)
    remaining = list(
        db.scalars(
            select(LabOrderItem).where(
                LabOrderItem.order_id == order.id, LabOrderItem.status.notin_(["verified", "completed"])
            )
        )
    )
    if not remaining:
        order.status = "completed"
    db.flush()
    return result
