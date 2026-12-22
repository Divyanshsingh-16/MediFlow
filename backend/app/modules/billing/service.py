import uuid
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.numbers import next_number
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.modules.billing.models import Invoice, InvoiceItem, Payment, Refund
from app.modules.patients.models import Patient

CENT = Decimal("0.01")


def money(value: Decimal | int | float | str) -> Decimal:
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def get_invoice(db: Session, tenant_id: uuid.UUID, invoice_id: uuid.UUID, *, lock: bool = False) -> Invoice:
    stmt = select(Invoice).where(Invoice.id == invoice_id, Invoice.tenant_id == tenant_id)
    if lock:
        stmt = stmt.with_for_update()
    invoice = db.scalar(stmt)
    if invoice is None:
        raise NotFound("Invoice not found")
    return invoice


def compute_totals(items, invoice_discount: Decimal, invoice_tax: Decimal) -> dict:
    subtotal = Decimal("0")
    item_discounts = Decimal("0")
    item_taxes = Decimal("0")
    line_totals = []
    for item in items:
        gross = money(item.quantity * item.unit_price)
        line_total = money(gross - item.discount_amount + item.tax_amount)
        if line_total < 0:
            raise ValidationFailed("Invoice item total cannot be negative")
        subtotal += gross
        item_discounts += item.discount_amount
        item_taxes += item.tax_amount
        line_totals.append(line_total)
    subtotal = money(subtotal)
    discount = money(item_discounts + invoice_discount)
    tax = money(item_taxes + invoice_tax)
    total = money(subtotal - discount + tax)
    if total < 0:
        raise ValidationFailed("Invoice total cannot be negative")
    return {"subtotal": subtotal, "discount": discount, "tax": tax, "total": total, "line_totals": line_totals}


def create_invoice(db: Session, tenant_id: uuid.UUID, payload) -> Invoice:
    patient = db.scalar(select(Patient).where(Patient.id == payload.patient_id, Patient.tenant_id == tenant_id))
    if patient is None:
        raise NotFound("Patient not found")
    computed = compute_totals(payload.items, payload.discount_amount, payload.tax_amount)
    invoice = Invoice(
        tenant_id=tenant_id,
        branch_id=payload.branch_id,
        patient_id=payload.patient_id,
        encounter_id=payload.encounter_id,
        admission_id=payload.admission_id,
        invoice_number=next_number(db, tenant_id, "invoice", "INV"),
        subtotal=computed["subtotal"],
        discount_amount=computed["discount"],
        tax_amount=computed["tax"],
        total_amount=computed["total"],
        paid_amount=Decimal("0"),
        balance_amount=computed["total"],
        status="unpaid",
        notes=payload.notes,
    )
    db.add(invoice)
    db.flush()
    for item, line_total in zip(payload.items, computed["line_totals"]):
        db.add(
            InvoiceItem(
                tenant_id=tenant_id,
                invoice_id=invoice.id,
                item_type=item.item_type,
                description=item.description,
                quantity=item.quantity,
                unit_price=item.unit_price,
                discount_amount=item.discount_amount,
                tax_amount=item.tax_amount,
                total_amount=line_total,
            )
        )
    db.flush()
    return invoice


def _refresh_status(invoice: Invoice) -> None:
    if invoice.paid_amount <= 0:
        invoice.status = "unpaid"
    elif invoice.paid_amount < invoice.total_amount:
        invoice.status = "partially_paid"
    else:
        invoice.status = "paid"


def record_payment(db: Session, tenant_id: uuid.UUID, invoice_id: uuid.UUID, payload, received_by: uuid.UUID) -> Payment:
    invoice = get_invoice(db, tenant_id, invoice_id, lock=True)
    if invoice.status in {"cancelled", "refunded"}:
        raise Conflict(f"Cannot accept payment for a {invoice.status} invoice")
    amount = money(payload.amount)
    if amount > money(invoice.balance_amount):
        raise ValidationFailed("Payment exceeds the outstanding balance")
    payment = Payment(
        tenant_id=tenant_id,
        invoice_id=invoice.id,
        receipt_number=next_number(db, tenant_id, "receipt", "RCPT"),
        amount=amount,
        payment_method=payload.payment_method,
        transaction_reference=payload.transaction_reference,
        status="completed",
        received_by=received_by,
        paid_at=datetime.now(timezone.utc),
    )
    db.add(payment)
    invoice.paid_amount = money(invoice.paid_amount + amount)
    invoice.balance_amount = money(invoice.total_amount - invoice.paid_amount)
    _refresh_status(invoice)
    db.flush()
    return payment


def get_payment(db: Session, tenant_id: uuid.UUID, payment_id: uuid.UUID, *, lock: bool = False) -> Payment:
    stmt = (
        select(Payment)
        .join(Invoice, Invoice.id == Payment.invoice_id)
        .where(Payment.id == payment_id, Invoice.tenant_id == tenant_id)
    )
    if lock:
        stmt = stmt.with_for_update()
    payment = db.scalar(stmt)
    if payment is None:
        raise NotFound("Payment not found")
    return payment


def request_refund(db: Session, tenant_id: uuid.UUID, payment_id: uuid.UUID, payload, requested_by: uuid.UUID) -> Refund:
    payment = get_payment(db, tenant_id, payment_id, lock=True)
    reserved = sum(
        (r.amount for r in db.scalars(select(Refund).where(Refund.payment_id == payment.id, Refund.status.in_(["pending", "approved"])))),
        Decimal("0"),
    )
    if money(payload.amount) + reserved > money(payment.amount):
        raise ValidationFailed("Refund exceeds the refundable amount")
    refund = Refund(
        tenant_id=tenant_id, payment_id=payment.id, amount=money(payload.amount), reason=payload.reason, status="pending"
    )
    db.add(refund)
    db.flush()
    return refund


def get_refund(db: Session, tenant_id: uuid.UUID, refund_id: uuid.UUID, *, lock: bool = False) -> Refund:
    stmt = select(Refund).where(Refund.id == refund_id, Refund.tenant_id == tenant_id)
    if lock:
        stmt = stmt.with_for_update()
    refund = db.scalar(stmt)
    if refund is None:
        raise NotFound("Refund not found")
    return refund


def approve_refund(db: Session, tenant_id: uuid.UUID, refund_id: uuid.UUID, approver: uuid.UUID) -> Refund:
    refund = get_refund(db, tenant_id, refund_id, lock=True)
    if refund.status != "pending":
        raise Conflict("Only pending refunds can be approved")
    payment = db.get(Payment, refund.payment_id)
    invoice = get_invoice(db, tenant_id, payment.invoice_id, lock=True)
    if money(refund.amount) > money(invoice.paid_amount):
        raise ValidationFailed("Refund exceeds the amount paid on the invoice")
    refund.status = "approved"
    refund.approved_by = approver
    refund.refunded_at = datetime.now(timezone.utc)
    invoice.paid_amount = money(invoice.paid_amount - refund.amount)
    invoice.balance_amount = money(invoice.total_amount - invoice.paid_amount)
    _refresh_status(invoice)
    db.flush()
    return refund


def reject_refund(db: Session, tenant_id: uuid.UUID, refund_id: uuid.UUID) -> Refund:
    refund = get_refund(db, tenant_id, refund_id, lock=True)
    if refund.status != "pending":
        raise Conflict("Only pending refunds can be rejected")
    refund.status = "rejected"
    db.flush()
    return refund


def invoice_out(db: Session, invoice: Invoice) -> dict:
    patient = db.get(Patient, invoice.patient_id)
    items = list(db.scalars(select(InvoiceItem).where(InvoiceItem.invoice_id == invoice.id)))
    payments = list(db.scalars(select(Payment).where(Payment.invoice_id == invoice.id).order_by(Payment.created_at)))
    payment_ids = [payment.id for payment in payments]
    refunds = list(db.scalars(select(Refund).where(Refund.payment_id.in_(payment_ids)))) if payment_ids else []
    return {
        "id": invoice.id,
        "invoice_number": invoice.invoice_number,
        "branch_id": invoice.branch_id,
        "patient_id": invoice.patient_id,
        "patient_name": f"{patient.first_name} {patient.last_name}" if patient else "",
        "encounter_id": invoice.encounter_id,
        "admission_id": invoice.admission_id,
        "invoice_date": invoice.invoice_date,
        "subtotal": invoice.subtotal,
        "discount_amount": invoice.discount_amount,
        "tax_amount": invoice.tax_amount,
        "total_amount": invoice.total_amount,
        "paid_amount": invoice.paid_amount,
        "balance_amount": invoice.balance_amount,
        "status": invoice.status,
        "notes": invoice.notes,
        "created_at": invoice.created_at,
        "items": items,
        "payments": payments,
        "refunds": refunds,
    }
