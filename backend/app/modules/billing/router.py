import uuid
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query, Request, Response
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Spacer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.audit import record_audit
from app.common.pagination import PageParams, apply_sort, page_params, paginate
from app.common.pdf import BODY, SECTION, build_pdf, data_table
from app.common.schemas import Page
from app.core.deps import AuthContext, client_meta, enforce_branch, require_permission
from app.database.session import get_db
from app.modules.billing.models import Invoice, Payment, Refund
from app.modules.billing.schemas import (
    InvoiceCreate,
    InvoiceOut,
    PaymentCreate,
    PaymentOut,
    RefundCreate,
    RefundOut,
)
from app.modules.billing.service import (
    approve_refund,
    create_invoice,
    get_invoice,
    get_payment,
    invoice_out,
    record_payment,
    reject_refund,
    request_refund,
)
from app.modules.branches_helpers import branch_label
from app.modules.organizations.models import Branch
from app.modules.patients.models import Patient

router = APIRouter(tags=["billing"])


@router.get("/invoices", response_model=Page[InvoiceOut])
def list_invoices(
    params: PageParams = Depends(page_params),
    status: str | None = Query(None),
    patient_id: uuid.UUID | None = Query(None),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    ctx: AuthContext = Depends(require_permission("billing.read")),
    db: Session = Depends(get_db),
) -> Page[InvoiceOut]:
    stmt = select(Invoice).where(Invoice.tenant_id == ctx.tenant_id)
    if status:
        stmt = stmt.where(Invoice.status == status)
    if patient_id:
        stmt = stmt.where(Invoice.patient_id == patient_id)
    if date_from:
        stmt = stmt.where(Invoice.invoice_date >= date_from)
    if date_to:
        stmt = stmt.where(Invoice.invoice_date <= date_to)
    if ctx.branch_id:
        stmt = stmt.where(Invoice.branch_id == ctx.branch_id)
    stmt = apply_sort(stmt, Invoice, params, {"invoice_date", "created_at", "total_amount"}, Invoice.created_at)
    page = paginate(db, stmt, params)
    page["items"] = [invoice_out(db, i) for i in page["items"]]
    return page


@router.post("/invoices", response_model=InvoiceOut, status_code=201)
def add_invoice(
    payload: InvoiceCreate,
    request: Request,
    ctx: AuthContext = Depends(require_permission("billing.create")),
    db: Session = Depends(get_db),
) -> InvoiceOut:
    enforce_branch(ctx, payload.branch_id)
    invoice = create_invoice(db, ctx.tenant_id, payload)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="invoice.created",
        resource_type="invoice", resource_id=invoice.id, metadata={"total": str(invoice.total_amount)},
        **client_meta(request),
    )
    db.commit()
    db.refresh(invoice)
    return InvoiceOut(**invoice_out(db, invoice))


@router.get("/invoices/{invoice_id}", response_model=InvoiceOut)
def read_invoice(
    invoice_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("billing.read")),
    db: Session = Depends(get_db),
) -> InvoiceOut:
    return InvoiceOut(**invoice_out(db, get_invoice(db, ctx.tenant_id, invoice_id)))


@router.post("/invoices/{invoice_id}/payments", response_model=PaymentOut, status_code=201)
def add_payment(
    invoice_id: uuid.UUID,
    payload: PaymentCreate,
    request: Request,
    ctx: AuthContext = Depends(require_permission("payments.record")),
    db: Session = Depends(get_db),
) -> PaymentOut:
    payment = record_payment(db, ctx.tenant_id, invoice_id, payload, ctx.user_id)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="payment.recorded",
        resource_type="payment", resource_id=payment.id,
        metadata={"invoice_id": str(invoice_id), "amount": str(payment.amount), "method": payment.payment_method},
        **client_meta(request),
    )
    db.commit()
    db.refresh(payment)
    return PaymentOut.model_validate(payment)


@router.get("/invoices/{invoice_id}/payments", response_model=list[PaymentOut])
def list_payments(
    invoice_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("billing.read")),
    db: Session = Depends(get_db),
) -> list[PaymentOut]:
    invoice = get_invoice(db, ctx.tenant_id, invoice_id)
    rows = db.scalars(select(Payment).where(Payment.invoice_id == invoice.id).order_by(Payment.created_at))
    return [PaymentOut.model_validate(p) for p in rows]


@router.post("/payments/{payment_id}/refunds", response_model=RefundOut, status_code=201)
def create_refund(
    payment_id: uuid.UUID,
    payload: RefundCreate,
    request: Request,
    ctx: AuthContext = Depends(require_permission("payments.record")),
    db: Session = Depends(get_db),
) -> RefundOut:
    refund = request_refund(db, ctx.tenant_id, payment_id, payload, ctx.user_id)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="refund.requested",
        resource_type="refund", resource_id=refund.id, metadata={"payment_id": str(payment_id), "amount": str(refund.amount)},
        **client_meta(request),
    )
    db.commit()
    db.refresh(refund)
    return RefundOut.model_validate(refund)


@router.post("/refunds/{refund_id}/approve", response_model=RefundOut)
def approve(
    refund_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(require_permission("payments.refund")),
    db: Session = Depends(get_db),
) -> RefundOut:
    refund = approve_refund(db, ctx.tenant_id, refund_id, ctx.user_id)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="refund.approved",
        resource_type="refund", resource_id=refund.id, metadata={"amount": str(refund.amount)},
        **client_meta(request),
    )
    db.commit()
    db.refresh(refund)
    return RefundOut.model_validate(refund)


@router.post("/refunds/{refund_id}/reject", response_model=RefundOut)
def reject(
    refund_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("payments.refund")),
    db: Session = Depends(get_db),
) -> RefundOut:
    refund = reject_refund(db, ctx.tenant_id, refund_id)
    db.commit()
    db.refresh(refund)
    return RefundOut.model_validate(refund)


def _receipt_story(db: Session, invoice: Invoice) -> list:
    payments = list(db.scalars(select(Payment).where(Payment.invoice_id == invoice.id).order_by(Payment.created_at)))
    refunds = list(db.scalars(select(Refund).where(Refund.payment_id.in_([p.id for p in payments])))) if payments else []
    item_rows = [["Description", "Qty", "Rate", "Discount", "Tax", "Amount"]]
    for item in invoice_out(db, invoice)["items"]:
        item_rows.append([
            item.description, str(item.quantity), str(item.unit_price), str(item.discount_amount),
            str(item.tax_amount), str(item.total_amount),
        ])
    payment_rows = [["Receipt", "Date", "Method", "Amount", "Status"]]
    for payment in payments:
        payment_rows.append([
            payment.receipt_number, payment.paid_at.strftime("%d %b %Y %H:%M") if payment.paid_at else "-",
            payment.payment_method, str(payment.amount), payment.status,
        ])
    story = [
        Paragraph("Charges", SECTION),
        data_table(item_rows, [62 * mm, 14 * mm, 22 * mm, 22 * mm, 18 * mm, 24 * mm]),
        Spacer(1, 8),
        Paragraph(
            f"Subtotal: {invoice.subtotal} | Discount: {invoice.discount_amount} | Tax: {invoice.tax_amount} | "
            f"Total: {invoice.total_amount} | Paid: {invoice.paid_amount} | Balance: {invoice.balance_amount}", BODY,
        ),
        Spacer(1, 10),
        Paragraph("Payments", SECTION),
        data_table(payment_rows, [32 * mm, 38 * mm, 26 * mm, 28 * mm, 30 * mm]),
    ]
    if refunds:
        story += [
            Paragraph("Refunds", SECTION),
            data_table(
                [["Receipt", "Amount", "Status", "Reason"]]
                + [[r.payment_id.hex[:8], str(r.amount), r.status, r.reason] for r in refunds],
                [30 * mm, 26 * mm, 24 * mm, 80 * mm],
            ),
        ]
    return story


@router.get("/invoices/{invoice_id}/receipt")
def invoice_receipt(
    invoice_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("billing.read")),
    db: Session = Depends(get_db),
) -> Response:
    invoice = get_invoice(db, ctx.tenant_id, invoice_id)
    patient = db.get(Patient, invoice.patient_id)
    branch = db.get(Branch, invoice.branch_id)
    pdf = build_pdf(
        title=f"Receipt / Invoice {invoice.invoice_number}",
        organization=ctx.tenant.name,
        subtitle=branch_label(branch),
        meta_rows=[
            ("Invoice No", invoice.invoice_number),
            ("Invoice Date", invoice.invoice_date.strftime("%d %b %Y")),
            ("Patient", f"{patient.first_name} {patient.last_name}" if patient else "-"),
            ("Status", invoice.status),
        ],
        story=_receipt_story(db, invoice),
        footer_text="This is a computer generated receipt. Preserve it for your records.",
    )
    return Response(
        content=pdf, media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{invoice.invoice_number}.pdf"'},
    )


@router.get("/payments/{payment_id}/receipt")
def payment_receipt(
    payment_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("billing.read")),
    db: Session = Depends(get_db),
) -> Response:
    payment = get_payment(db, ctx.tenant_id, payment_id)
    invoice = db.get(Invoice, payment.invoice_id)
    patient = db.get(Patient, invoice.patient_id)
    pdf = build_pdf(
        title=f"Payment Receipt {payment.receipt_number}",
        organization=ctx.tenant.name,
        meta_rows=[
            ("Receipt No", payment.receipt_number),
            ("Date", payment.paid_at.strftime("%d %b %Y %H:%M") if payment.paid_at else "-"),
            ("Patient", f"{patient.first_name} {patient.last_name}" if patient else "-"),
            ("Invoice", invoice.invoice_number),
            ("Method", payment.payment_method),
            ("Reference", payment.transaction_reference or "-"),
            ("Amount", str(payment.amount)),
        ],
        story=[Paragraph("Payment is recorded against the invoice above.", BODY)],
    )
    return Response(
        content=pdf, media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{payment.receipt_number}.pdf"'},
    )
