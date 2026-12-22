import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.common.numbers import next_number
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.modules.billing.models import Invoice
from app.modules.billing.schemas import InvoiceCreate, InvoiceItemCreate
from app.modules.billing.service import create_invoice
from app.modules.pharmacy.models import (
    Medicine,
    MedicineBatch,
    PharmacyPurchase,
    PharmacyPurchaseItem,
    PharmacySale,
    PharmacySaleItem,
    StockTransaction,
)
from app.modules.prescriptions.models import Prescription, PrescriptionItem


def _now() -> datetime:
    return datetime.now(timezone.utc)


def get_medicine(db: Session, tenant_id: uuid.UUID, medicine_id: uuid.UUID) -> Medicine:
    medicine = db.scalar(select(Medicine).where(Medicine.id == medicine_id, Medicine.tenant_id == tenant_id))
    if medicine is None:
        raise NotFound("Medicine not found")
    return medicine


def available_stock(db: Session, tenant_id: uuid.UUID, medicine_id: uuid.UUID) -> int:
    return int(
        db.scalar(
            select(func.coalesce(func.sum(MedicineBatch.quantity_available), 0)).where(
                MedicineBatch.tenant_id == tenant_id, MedicineBatch.medicine_id == medicine_id
            )
        )
        or 0
    )


def _ledger(
    db: Session, *, batch: MedicineBatch, quantity: int, transaction_type: str,
    reference_type: str | None, reference_id: uuid.UUID | None, performed_by: uuid.UUID | None,
    notes: str | None = None,
) -> None:
    db.add(
        StockTransaction(
            tenant_id=batch.tenant_id, medicine_id=batch.medicine_id, batch_id=batch.id,
            transaction_type=transaction_type, quantity=quantity, reference_type=reference_type,
            reference_id=reference_id, performed_by=performed_by, notes=notes,
        )
    )


def create_purchase(db: Session, tenant_id: uuid.UUID, payload, performed_by: uuid.UUID) -> PharmacyPurchase:
    purchase = PharmacyPurchase(
        tenant_id=tenant_id,
        supplier_id=payload.supplier_id,
        purchase_number=next_number(db, tenant_id, "pharmacy_purchase", "PUR"),
        purchase_date=payload.purchase_date or date.today(),
        total_amount=Decimal("0"),
        status="completed",
    )
    db.add(purchase)
    db.flush()
    total = Decimal("0")
    for item in payload.items:
        medicine = get_medicine(db, tenant_id, item.medicine_id)
        batch = db.scalar(
            select(MedicineBatch)
            .where(
                MedicineBatch.tenant_id == tenant_id,
                MedicineBatch.medicine_id == medicine.id,
                MedicineBatch.batch_number == item.batch_number,
            )
            .with_for_update()
        )
        if batch is None:
            batch = MedicineBatch(
                tenant_id=tenant_id, medicine_id=medicine.id, batch_number=item.batch_number,
                supplier_id=payload.supplier_id, purchase_date=purchase.purchase_date,
                expiry_date=item.expiry_date, purchase_price=item.unit_cost,
                selling_price=item.selling_price, quantity_received=item.quantity,
                quantity_available=item.quantity,
            )
            db.add(batch)
            db.flush()
        else:
            if batch.expiry_date != item.expiry_date:
                raise Conflict("Batch exists with a different expiry date")
            batch.quantity_received += item.quantity
            batch.quantity_available += item.quantity
        _ledger(
            db, batch=batch, quantity=item.quantity, transaction_type="purchase",
            reference_type="pharmacy_purchase", reference_id=purchase.id, performed_by=performed_by,
        )
        line_total = (item.unit_cost * item.quantity).quantize(Decimal("0.01"))
        total += line_total
        db.add(
            PharmacyPurchaseItem(
                tenant_id=tenant_id, purchase_id=purchase.id, medicine_id=medicine.id,
                batch_id=batch.id, quantity=item.quantity, unit_cost=item.unit_cost, total_cost=line_total,
            )
        )
    purchase.total_amount = total
    db.flush()
    return purchase


def fefo_allocate(
    db: Session, tenant_id: uuid.UUID, medicine_id: uuid.UUID, required: int, *, today: date | None = None
) -> list[tuple[MedicineBatch, int]]:
    """First-expiry-first-out allocation with row locks. Expired batches are never used."""
    today = today or date.today()
    batches = list(
        db.scalars(
            select(MedicineBatch)
            .where(
                MedicineBatch.tenant_id == tenant_id,
                MedicineBatch.medicine_id == medicine_id,
                MedicineBatch.quantity_available > 0,
            )
            .order_by(MedicineBatch.expiry_date, MedicineBatch.created_at)
            .with_for_update()
        )
    )
    usable = [b for b in batches if b.expiry_date >= today]
    if sum(b.quantity_available for b in usable) < required:
        if batches and not usable:
            raise Conflict("Only expired stock is available for this medicine")
        raise Conflict("Insufficient stock for this medicine")
    allocation: list[tuple[MedicineBatch, int]] = []
    remaining = required
    for batch in usable:
        if remaining <= 0:
            break
        take = min(batch.quantity_available, remaining)
        allocation.append((batch, take))
        remaining -= take
    return allocation


def _dispense_line(
    db: Session, tenant_id: uuid.UUID, medicine_id: uuid.UUID, quantity: int,
    prescription_id: uuid.UUID, performed_by: uuid.UUID, today: date,
) -> tuple[Decimal, list[dict]]:
    allocations = fefo_allocate(db, tenant_id, medicine_id, quantity, today=today)
    total = Decimal("0")
    lines: list[dict] = []
    for batch, take in allocations:
        batch.quantity_available -= take
        _ledger(
            db, batch=batch, quantity=-take, transaction_type="dispense",
            reference_type="prescription", reference_id=prescription_id, performed_by=performed_by,
        )
        line_total = (batch.selling_price * take).quantize(Decimal("0.01"))
        total += line_total
        lines.append({"batch": batch, "quantity": take, "total": line_total})
    return total, lines


def dispense_prescription(
    db: Session, tenant_id: uuid.UUID, prescription_id: uuid.UUID, performed_by: uuid.UUID, create_invoice_flag: bool
) -> dict:
    prescription = db.scalar(
        select(Prescription).where(Prescription.id == prescription_id, Prescription.tenant_id == tenant_id).with_for_update()
    )
    if prescription is None:
        raise NotFound("Prescription not found")
    if prescription.status in {"cancelled"}:
        raise Conflict("Prescription is cancelled")
    items = list(db.scalars(select(PrescriptionItem).where(PrescriptionItem.prescription_id == prescription.id)))
    pending = [i for i in items if i.dispensed_quantity < i.quantity]
    if not pending:
        raise Conflict("Prescription is already fully dispensed")

    sale = PharmacySale(
        tenant_id=tenant_id,
        patient_id=prescription.patient_id,
        prescription_id=prescription.id,
        sale_number=next_number(db, tenant_id, "pharmacy_sale", "SALE"),
        sale_date=date.today(),
        total_amount=Decimal("0"),
        status="completed",
    )
    db.add(sale)
    db.flush()

    total = Decimal("0")
    invoice_lines: list[InvoiceItemCreate] = []
    for item in pending:
        medicine = None
        if item.medicine_id:
            medicine = get_medicine(db, tenant_id, item.medicine_id)
        else:
            medicine = db.scalar(
                select(Medicine).where(Medicine.tenant_id == tenant_id, Medicine.name.ilike(item.medicine_name))
            )
        if medicine is None:
            raise Conflict(f"Medicine not found in catalogue: {item.medicine_name}")
        remaining = item.quantity - item.dispensed_quantity
        line_total, lines = _dispense_line(
            db, tenant_id, medicine.id, remaining, prescription.id, performed_by, date.today()
        )
        for line in lines:
            batch = line["batch"]
            db.add(
                PharmacySaleItem(
                    tenant_id=tenant_id, sale_id=sale.id, medicine_id=medicine.id, batch_id=batch.id,
                    quantity=line["quantity"], unit_price=batch.selling_price, total_amount=line["total"],
                )
            )
        item.dispensed_quantity += remaining
        total += line_total
        invoice_lines.append(
            InvoiceItemCreate(
                item_type="pharmacy", description=f"{medicine.name} x {remaining}",
                quantity=Decimal(remaining), unit_price=(line_total / remaining).quantize(Decimal("0.01")),
            )
        )

    sale.total_amount = total
    remaining_items = [i for i in items if i.dispensed_quantity < i.quantity]
    prescription.status = "partially_dispensed" if remaining_items else "dispensed"

    invoice_id = None
    if create_invoice_flag and total > 0:
        from app.modules.encounters.models import Encounter

        encounter = db.get(Encounter, prescription.encounter_id)
        invoice = create_invoice(
            db, tenant_id,
            InvoiceCreate(
                branch_id=encounter.branch_id, patient_id=prescription.patient_id,
                encounter_id=prescription.encounter_id, items=invoice_lines,
            ),
        )
        sale.invoice_id = invoice.id
        invoice_id = invoice.id
    db.flush()
    return {"sale": sale, "invoice_id": invoice_id, "prescription_status": prescription.status}


def create_sale(db: Session, tenant_id: uuid.UUID, payload, performed_by: uuid.UUID) -> PharmacySale:
    sale = PharmacySale(
        tenant_id=tenant_id, patient_id=payload.patient_id,
        sale_number=next_number(db, tenant_id, "pharmacy_sale", "SALE"),
        sale_date=date.today(), total_amount=Decimal("0"), status="completed",
    )
    db.add(sale)
    db.flush()
    total = Decimal("0")
    for item in payload.items:
        batch = db.scalar(
            select(MedicineBatch)
            .where(MedicineBatch.id == item.batch_id, MedicineBatch.tenant_id == tenant_id)
            .with_for_update()
        )
        if batch is None:
            raise NotFound("Batch not found")
        if batch.expiry_date < date.today():
            raise Conflict("Cannot sell an expired batch")
        if batch.quantity_available < item.quantity:
            raise Conflict("Insufficient batch stock")
        batch.quantity_available -= item.quantity
        _ledger(
            db, batch=batch, quantity=-item.quantity, transaction_type="sale",
            reference_type="pharmacy_sale", reference_id=sale.id, performed_by=performed_by,
        )
        line_total = (batch.selling_price * item.quantity).quantize(Decimal("0.01"))
        total += line_total
        db.add(
            PharmacySaleItem(
                tenant_id=tenant_id, sale_id=sale.id, medicine_id=batch.medicine_id, batch_id=batch.id,
                quantity=item.quantity, unit_price=batch.selling_price, total_amount=line_total,
            )
        )
    sale.total_amount = total
    db.flush()
    return sale


def adjust_stock(
    db: Session, tenant_id: uuid.UUID, *, batch_id: uuid.UUID, quantity: int, reason: str, performed_by: uuid.UUID
) -> MedicineBatch:
    if quantity == 0:
        raise ValidationFailed("Adjustment quantity cannot be zero")
    batch = db.scalar(
        select(MedicineBatch).where(MedicineBatch.id == batch_id, MedicineBatch.tenant_id == tenant_id).with_for_update()
    )
    if batch is None:
        raise NotFound("Batch not found")
    if batch.quantity_available + quantity < 0:
        raise Conflict("Adjustment would make batch stock negative")
    batch.quantity_available += quantity
    _ledger(
        db, batch=batch, quantity=quantity, transaction_type="adjustment",
        reference_type="manual_adjustment", reference_id=None, performed_by=performed_by, notes=reason,
    )
    db.flush()
    return batch


def batch_out(batch: MedicineBatch, medicine_name: str) -> dict:
    return {
        "id": batch.id, "medicine_id": batch.medicine_id, "medicine_name": medicine_name,
        "batch_number": batch.batch_number, "supplier_id": batch.supplier_id,
        "purchase_date": batch.purchase_date, "expiry_date": batch.expiry_date,
        "purchase_price": batch.purchase_price, "selling_price": batch.selling_price,
        "quantity_received": batch.quantity_received, "quantity_available": batch.quantity_available,
        "is_expired": batch.expiry_date < date.today(),
    }
