import uuid
from datetime import date, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.common.audit import record_audit
from app.common.pagination import PageParams, apply_sort, page_params, paginate
from app.common.schemas import Page
from app.core.deps import AuthContext, client_meta, require_access
from app.core.errors import NotFound, ValidationFailed
from app.database.session import get_db
from app.modules.pharmacy.models import (
    Medicine,
    MedicineBatch,
    MedicineCategory,
    PharmacyPurchase,
    PharmacyPurchaseItem,
    PharmacySale,
    PharmacySaleItem,
    StockTransaction,
    Supplier,
)
from app.modules.pharmacy.schemas import (
    BatchOut,
    CategoryCreate,
    CategoryOut,
    DispenseRequest,
    DispenseResult,
    LowStockItem,
    MedicineCreate,
    MedicineOut,
    MedicineUpdate,
    PurchaseCreate,
    PurchaseOut,
    SaleCreate,
    SaleOut,
    StockAdjustmentCreate,
    StockSummary,
    StockTransactionOut,
    SupplierCreate,
    SupplierOut,
)
from app.modules.pharmacy.service import (
    adjust_stock,
    available_stock,
    batch_out,
    create_purchase,
    create_sale,
    dispense_prescription,
    get_medicine,
)

router = APIRouter(prefix="/pharmacy", tags=["pharmacy"])


def _medicine_out(db: Session, medicine: Medicine) -> MedicineOut:
    category = db.get(MedicineCategory, medicine.category_id) if medicine.category_id else None
    return MedicineOut(
        **{c: getattr(medicine, c) for c in (
            "id", "medicine_code", "name", "generic_name", "category_id", "manufacturer",
            "dosage_form", "strength", "unit", "reorder_level", "is_active",
        )},
        category_name=category.name if category else None,
        stock_available=available_stock(db, medicine.tenant_id, medicine.id),
    )


def _purchase_out(db: Session, purchase: PharmacyPurchase) -> PurchaseOut:
    items = list(db.scalars(select(PharmacyPurchaseItem).where(PharmacyPurchaseItem.purchase_id == purchase.id)))
    return PurchaseOut(
        id=purchase.id, purchase_number=purchase.purchase_number, supplier_id=purchase.supplier_id,
        purchase_date=purchase.purchase_date, total_amount=purchase.total_amount, status=purchase.status,
        items=items,
    )


def _sale_out(db: Session, sale: PharmacySale) -> SaleOut:
    items = list(db.scalars(select(PharmacySaleItem).where(PharmacySaleItem.sale_id == sale.id)))
    return SaleOut(
        id=sale.id, sale_number=sale.sale_number, patient_id=sale.patient_id, invoice_id=sale.invoice_id,
        prescription_id=sale.prescription_id, sale_date=sale.sale_date, total_amount=sale.total_amount,
        status=sale.status, items=items,
    )


@router.get("/medicines", response_model=Page[MedicineOut])
def list_medicines(
    params: PageParams = Depends(page_params),
    category_id: uuid.UUID | None = None,
    include_inactive: bool = False,
    ctx: AuthContext = Depends(require_access("pharmacy.read", module="pharmacy")),
    db: Session = Depends(get_db),
) -> Page[MedicineOut]:
    stmt = select(Medicine).where(Medicine.tenant_id == ctx.tenant_id)
    if params.q:
        like = f"%{params.q.lower()}%"
        stmt = stmt.where(or_(Medicine.name.ilike(like), Medicine.generic_name.ilike(like), Medicine.medicine_code.ilike(like)))
    if category_id:
        stmt = stmt.where(Medicine.category_id == category_id)
    if not include_inactive:
        stmt = stmt.where(Medicine.is_active.is_(True))
    stmt = apply_sort(stmt, Medicine, params, {"name", "created_at"}, Medicine.name)
    page = paginate(db, stmt, params)
    page["items"] = [_medicine_out(db, m) for m in page["items"]]
    return page


@router.post("/medicines", response_model=MedicineOut, status_code=201)
def add_medicine(
    payload: MedicineCreate,
    request: Request,
    ctx: AuthContext = Depends(require_access("pharmacy.manage", module="pharmacy")),
    db: Session = Depends(get_db),
) -> MedicineOut:
    from app.common.numbers import next_number

    code = payload.medicine_code or next_number(db, ctx.tenant_id, "medicine", "MED")
    medicine = Medicine(tenant_id=ctx.tenant_id, **payload.model_dump(exclude={"medicine_code"}), medicine_code=code)
    db.add(medicine)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="pharmacy.medicine_created",
        resource_type="medicine", resource_id=medicine.id, **client_meta(request),
    )
    db.commit()
    db.refresh(medicine)
    return _medicine_out(db, medicine)


@router.patch("/medicines/{medicine_id}", response_model=MedicineOut)
def edit_medicine(
    medicine_id: uuid.UUID,
    payload: MedicineUpdate,
    ctx: AuthContext = Depends(require_access("pharmacy.manage", module="pharmacy")),
    db: Session = Depends(get_db),
) -> MedicineOut:
    medicine = get_medicine(db, ctx.tenant_id, medicine_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(medicine, field, value)
    db.commit()
    db.refresh(medicine)
    return _medicine_out(db, medicine)


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(
    ctx: AuthContext = Depends(require_access("pharmacy.read", module="pharmacy")),
    db: Session = Depends(get_db),
) -> list[CategoryOut]:
    rows = db.scalars(select(MedicineCategory).where(MedicineCategory.tenant_id == ctx.tenant_id))
    return [CategoryOut.model_validate(c) for c in rows]


@router.post("/categories", response_model=CategoryOut, status_code=201)
def add_category(
    payload: CategoryCreate,
    ctx: AuthContext = Depends(require_access("pharmacy.manage", module="pharmacy")),
    db: Session = Depends(get_db),
) -> CategoryOut:
    category = MedicineCategory(tenant_id=ctx.tenant_id, name=payload.name)
    db.add(category)
    db.commit()
    db.refresh(category)
    return CategoryOut.model_validate(category)


@router.get("/suppliers", response_model=list[SupplierOut])
def list_suppliers(
    ctx: AuthContext = Depends(require_access("pharmacy.read", module="pharmacy")),
    db: Session = Depends(get_db),
) -> list[SupplierOut]:
    rows = db.scalars(select(Supplier).where(Supplier.tenant_id == ctx.tenant_id).order_by(Supplier.name))
    return [SupplierOut.model_validate(s) for s in rows]


@router.post("/suppliers", response_model=SupplierOut, status_code=201)
def add_supplier(
    payload: SupplierCreate,
    ctx: AuthContext = Depends(require_access("pharmacy.manage", module="pharmacy")),
    db: Session = Depends(get_db),
) -> SupplierOut:
    supplier = Supplier(tenant_id=ctx.tenant_id, **payload.model_dump())
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return SupplierOut.model_validate(supplier)


@router.get("/batches", response_model=list[BatchOut])
def list_batches(
    medicine_id: uuid.UUID | None = None,
    expiring_before: date | None = None,
    available_only: bool = True,
    limit: int = Query(100, le=500),
    ctx: AuthContext = Depends(require_access("pharmacy.read", module="pharmacy")),
    db: Session = Depends(get_db),
) -> list[BatchOut]:
    stmt = select(MedicineBatch).where(MedicineBatch.tenant_id == ctx.tenant_id)
    if medicine_id:
        stmt = stmt.where(MedicineBatch.medicine_id == medicine_id)
    if expiring_before:
        stmt = stmt.where(MedicineBatch.expiry_date <= expiring_before)
    if available_only:
        stmt = stmt.where(MedicineBatch.quantity_available > 0)
    rows = db.scalars(stmt.order_by(MedicineBatch.expiry_date).limit(limit))
    result = []
    for batch in rows:
        medicine = db.get(Medicine, batch.medicine_id)
        result.append(BatchOut(**batch_out(batch, medicine.name if medicine else "")))
    return result


@router.post("/purchases", response_model=PurchaseOut, status_code=201)
def add_purchase(
    payload: PurchaseCreate,
    request: Request,
    ctx: AuthContext = Depends(require_access("pharmacy.manage", module="pharmacy")),
    db: Session = Depends(get_db),
) -> PurchaseOut:
    purchase = create_purchase(db, ctx.tenant_id, payload, ctx.user_id)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="pharmacy.purchase_created",
        resource_type="pharmacy_purchase", resource_id=purchase.id,
        metadata={"total": str(purchase.total_amount)}, **client_meta(request),
    )
    db.commit()
    db.refresh(purchase)
    return _purchase_out(db, purchase)


@router.get("/purchases", response_model=Page[PurchaseOut])
def list_purchases(
    params: PageParams = Depends(page_params),
    ctx: AuthContext = Depends(require_access("pharmacy.read", module="pharmacy")),
    db: Session = Depends(get_db),
) -> Page[PurchaseOut]:
    stmt = select(PharmacyPurchase).where(PharmacyPurchase.tenant_id == ctx.tenant_id).order_by(PharmacyPurchase.created_at.desc())
    page = paginate(db, stmt, params)
    page["items"] = [_purchase_out(db, p) for p in page["items"]]
    return page


@router.post("/sales", response_model=SaleOut, status_code=201)
def add_sale(
    payload: SaleCreate,
    request: Request,
    ctx: AuthContext = Depends(require_access("pharmacy.dispense", module="pharmacy")),
    db: Session = Depends(get_db),
) -> SaleOut:
    sale = create_sale(db, ctx.tenant_id, payload, ctx.user_id)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="pharmacy.sale_created",
        resource_type="pharmacy_sale", resource_id=sale.id, metadata={"total": str(sale.total_amount)},
        **client_meta(request),
    )
    db.commit()
    db.refresh(sale)
    return _sale_out(db, sale)


@router.get("/sales", response_model=Page[SaleOut])
def list_sales(
    params: PageParams = Depends(page_params),
    ctx: AuthContext = Depends(require_access("pharmacy.read", module="pharmacy")),
    db: Session = Depends(get_db),
) -> Page[SaleOut]:
    stmt = select(PharmacySale).where(PharmacySale.tenant_id == ctx.tenant_id).order_by(PharmacySale.created_at.desc())
    page = paginate(db, stmt, params)
    page["items"] = [_sale_out(db, s) for s in page["items"]]
    return page


@router.post("/dispense", response_model=DispenseResult)
def dispense(
    payload: DispenseRequest,
    request: Request,
    ctx: AuthContext = Depends(require_access("pharmacy.dispense", module="pharmacy")),
    db: Session = Depends(get_db),
) -> DispenseResult:
    result = dispense_prescription(
        db, ctx.tenant_id, payload.prescription_id, ctx.user_id, payload.create_invoice
    )
    sale = result["sale"]
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="pharmacy.prescription_dispensed",
        resource_type="pharmacy_sale", resource_id=sale.id,
        metadata={"prescription_id": str(payload.prescription_id), "invoice_id": str(result["invoice_id"]) if result["invoice_id"] else None},
        **client_meta(request),
    )
    db.commit()
    db.refresh(sale)
    return DispenseResult(
        sale=_sale_out(db, sale), invoice_id=result["invoice_id"], prescription_status=result["prescription_status"]
    )


@router.post("/stock-adjustments", response_model=BatchOut)
def stock_adjustment(
    payload: StockAdjustmentCreate,
    request: Request,
    ctx: AuthContext = Depends(require_access("pharmacy.manage", module="pharmacy")),
    db: Session = Depends(get_db),
) -> BatchOut:
    batch = adjust_stock(
        db, ctx.tenant_id, batch_id=payload.batch_id, quantity=payload.quantity,
        reason=payload.reason, performed_by=ctx.user_id,
    )
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="pharmacy.stock_adjusted",
        resource_type="medicine_batch", resource_id=batch.id,
        metadata={"quantity": payload.quantity, "reason": payload.reason}, **client_meta(request),
    )
    db.commit()
    db.refresh(batch)
    medicine = db.get(Medicine, batch.medicine_id)
    return BatchOut(**batch_out(batch, medicine.name if medicine else ""))


@router.get("/stock", response_model=list[StockSummary])
def stock_summary(
    ctx: AuthContext = Depends(require_access("pharmacy.read", module="pharmacy")),
    db: Session = Depends(get_db),
) -> list[StockSummary]:
    rows = db.execute(
        select(
            Medicine.id, Medicine.name, Medicine.reorder_level,
            func.coalesce(func.sum(MedicineBatch.quantity_available), 0),
            func.count(MedicineBatch.id),
        )
        .outerjoin(
            MedicineBatch,
            (MedicineBatch.medicine_id == Medicine.id) & (MedicineBatch.tenant_id == Medicine.tenant_id),
        )
        .where(Medicine.tenant_id == ctx.tenant_id, Medicine.is_active.is_(True))
        .group_by(Medicine.id, Medicine.name, Medicine.reorder_level)
        .order_by(Medicine.name)
    ).all()
    return [
        StockSummary(
            medicine_id=row[0], medicine_name=row[1], total_available=int(row[3]),
            reorder_level=row[2], batches=int(row[4]),
        )
        for row in rows
    ]


@router.get("/low-stock", response_model=list[LowStockItem])
def low_stock(
    ctx: AuthContext = Depends(require_access("pharmacy.read", module="pharmacy")),
    db: Session = Depends(get_db),
) -> list[LowStockItem]:
    rows = db.execute(
        select(Medicine.id, Medicine.name, func.coalesce(func.sum(MedicineBatch.quantity_available), 0), Medicine.reorder_level)
        .outerjoin(MedicineBatch, (MedicineBatch.medicine_id == Medicine.id) & (MedicineBatch.tenant_id == Medicine.tenant_id))
        .where(Medicine.tenant_id == ctx.tenant_id, Medicine.is_active.is_(True))
        .group_by(Medicine.id, Medicine.name, Medicine.reorder_level)
        .having(func.coalesce(func.sum(MedicineBatch.quantity_available), 0) <= Medicine.reorder_level)
        .order_by(Medicine.name)
    ).all()
    return [LowStockItem(medicine_id=r[0], name=r[1], total_available=int(r[2]), reorder_level=r[3]) for r in rows]


@router.get("/expiring", response_model=list[BatchOut])
def expiring_batches(
    days: int = Query(90, ge=0, le=730),
    ctx: AuthContext = Depends(require_access("pharmacy.read", module="pharmacy")),
    db: Session = Depends(get_db),
) -> list[BatchOut]:
    cutoff = date.today() + timedelta(days=days)
    rows = db.scalars(
        select(MedicineBatch)
        .where(MedicineBatch.tenant_id == ctx.tenant_id, MedicineBatch.quantity_available > 0, MedicineBatch.expiry_date <= cutoff)
        .order_by(MedicineBatch.expiry_date)
    )
    result = []
    for batch in rows:
        medicine = db.get(Medicine, batch.medicine_id)
        result.append(BatchOut(**batch_out(batch, medicine.name if medicine else "")))
    return result


@router.get("/stock-transactions", response_model=Page[StockTransactionOut])
def stock_transactions(
    params: PageParams = Depends(page_params),
    medicine_id: uuid.UUID | None = None,
    batch_id: uuid.UUID | None = None,
    ctx: AuthContext = Depends(require_access("pharmacy.read", module="pharmacy")),
    db: Session = Depends(get_db),
) -> Page[StockTransactionOut]:
    stmt = select(StockTransaction).where(StockTransaction.tenant_id == ctx.tenant_id)
    if medicine_id:
        stmt = stmt.where(StockTransaction.medicine_id == medicine_id)
    if batch_id:
        stmt = stmt.where(StockTransaction.batch_id == batch_id)
    stmt = stmt.order_by(StockTransaction.created_at.desc())
    return paginate(db, stmt, params)
