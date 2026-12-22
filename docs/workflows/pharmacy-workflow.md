# Pharmacy Workflow

## Catalogue and purchasing

1. Pharmacist creates medicines (codes are generated per tenant) and suppliers.
2. A purchase is received against a supplier. Each purchase line names a
   medicine, batch number, expiry date, quantity, cost and selling price.
3. A new batch is created, or the existing batch is locked and incremented only
   if its expiry date matches.
4. Every quantity change writes a `stock_transactions` row (`purchase`). The
   ledger is the auditable source of stock movement.

## FEFO dispensing

1. Pharmacist opens a pending prescription (`issued` or
   `partially_dispensed`).
2. MediFlow resolves each prescription item to a catalogue medicine.
3. Batches with available quantity are locked in `expiry_date, created_at`
   order.
4. Expired batches are excluded. If only expired stock exists, dispensing is
   rejected with `409`.
5. If total usable stock is insufficient, dispensing is rejected and the whole
   transaction rolls back.
6. Allocated quantities decrement `quantity_available`, create sale items and
   write `dispense` ledger rows.
7. `dispensed_quantity` is updated on the prescription item; the prescription
   becomes `dispensed` or `partially_dispensed`.
8. Optionally an unpaid invoice is created for the dispensed items so billing
   history stays consistent.

Original prescription fields are never modified by pharmacy staff.

## Sales and returns

Counter sales lock the selected batch, reject expired or insufficient stock,
decrement the batch and write the ledger. Returns/refunds should be recorded as
positive stock adjustments with a reason (or through the billing refund
workflow for the financial side); historical ledger rows are never deleted.

## Adjustments and alerts

- A stock adjustment requires a non-zero quantity and a reason, cannot make the
  batch negative, and writes an `adjustment` ledger row plus an audit entry.
- Low-stock is computed from batch totals against each medicine's reorder level.
- Expiring batches are those with stock expiring within a chosen window.
- Celery jobs notify pharmacists about expiring batches and low stock daily.
