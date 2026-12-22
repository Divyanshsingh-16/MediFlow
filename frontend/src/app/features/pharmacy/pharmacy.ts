import { Component, inject, signal } from '@angular/core';
import { FormArray, FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';

import { ApiService } from '../../core/api.service';
import { Medicine, MedicineBatch, Page, Patient, Prescription, StockSummary } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { formatDate, inr, todayIso } from '../../shared/format';
import { EmptyState, PageHeader, Spinner, StatusBadge, Tabs } from '../../shared/ui';

interface Supplier { id: string; name: string; phone?: string | null; }
interface Sale { id: string; sale_number: string; patient_id?: string | null; invoice_id?: string | null; sale_date: string; total_amount: string; status: string; }
interface Purchase { id: string; purchase_number: string; purchase_date: string; total_amount: string; status: string; }
interface LowStock { medicine_id: string; name: string; total_available: number; reorder_level: number; }

@Component({
  selector: 'app-pharmacy',
  imports: [ReactiveFormsModule, MatIconModule, PageHeader, StatusBadge, EmptyState, Spinner, Tabs],
  template: `
    <ui-page-header title="Pharmacy" subtitle="Catalogue, batch inventory, purchasing and FEFO dispensing.">
      <div class="flex flex-wrap gap-2">
        <span class="rounded-full bg-rose-50 px-3 py-1 text-xs font-semibold text-rose-700">{{ lowStock().length }} low stock</span>
        <span class="rounded-full bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-700">{{ expiring().length }} expiring</span>
      </div>
    </ui-page-header>

    <div class="mf-card overflow-hidden">
      <div class="px-3 pt-2">
        <ui-tabs [tabs]="tabs" [active]="tab()" (tabChange)="tab.set($event)" />
      </div>

      @switch (tab()) {
        @case ('catalogue') {
          <div class="p-4">
            <form class="mb-4 grid gap-2 rounded-xl bg-slate-50 p-3 md:grid-cols-6" [formGroup]="medicineForm" (ngSubmit)="addMedicine()">
              <input class="mf-input md:col-span-2" placeholder="Medicine name *" formControlName="name" />
              <input class="mf-input" placeholder="Generic name" formControlName="generic_name" />
              <input class="mf-input" placeholder="Form (tablet)" formControlName="dosage_form" />
              <input class="mf-input" placeholder="Strength" formControlName="strength" />
              <input class="mf-input" type="number" placeholder="Reorder level" formControlName="reorder_level" />
              <button type="submit" class="mf-btn-primary md:col-span-6 md:justify-self-end" [disabled]="medicineForm.invalid || saving()">Add medicine</button>
            </form>
            @if (loading()) { <ui-spinner /> } @else {
              <div class="overflow-x-auto">
                <table class="mf-table">
                  <thead><tr><th>Code</th><th>Medicine</th><th>Generic</th><th>Form</th><th>Stock</th><th>Reorder at</th><th>Status</th></tr></thead>
                  <tbody>
                    @for (medicine of medicines(); track medicine.id) {
                      <tr>
                        <td class="font-mono text-xs">{{ medicine.medicine_code }}</td>
                        <td class="font-medium">{{ medicine.name }}</td>
                        <td class="text-xs">{{ medicine.generic_name || '-' }}</td>
                        <td class="text-xs">{{ medicine.dosage_form || '-' }} {{ medicine.strength || '' }}</td>
                        <td><span class="rounded-full px-2 py-0.5 text-xs font-semibold" [class]="medicine.stock_available <= medicine.reorder_level ? 'bg-rose-50 text-rose-700' : 'bg-emerald-50 text-emerald-700'">{{ medicine.stock_available }}</span></td>
                        <td>{{ medicine.reorder_level }}</td>
                        <td><ui-status-badge [status]="medicine.is_active ? 'active' : 'inactive'" /></td>
                      </tr>
                    } @empty {
                      <tr><td colspan="7" class="py-8 text-center text-xs text-slate-400">No medicines yet.</td></tr>
                    }
                  </tbody>
                </table>
              </div>
            }
          </div>
        }

        @case ('inventory') {
          <div class="p-4">
            <div class="mb-4 grid gap-3 md:grid-cols-3">
              @for (item of stock(); track item.medicine_id) {
                <div class="rounded-xl border border-slate-200 p-3">
                  <p class="text-sm font-medium text-slate-800">{{ item.medicine_name }}</p>
                  <p class="mt-1 text-2xl font-bold" [class]="item.total_available <= item.reorder_level ? 'text-rose-600' : 'text-teal-700'">{{ item.total_available }}</p>
                  <p class="text-[11px] text-slate-400">{{ item.batches }} batches · reorder at {{ item.reorder_level }}</p>
                </div>
              }
            </div>
            <p class="mb-2 text-sm font-semibold">Batches (expiry order)</p>
            <div class="overflow-x-auto">
              <table class="mf-table">
                <thead><tr><th>Medicine</th><th>Batch</th><th>Expiry</th><th>Available</th><th>MRP</th><th></th></tr></thead>
                <tbody>
                  @for (batch of batches(); track batch.id) {
                    <tr [class.bg-rose-50/40]="batch.is_expired">
                      <td>{{ batch.medicine_name }}</td>
                      <td class="font-mono text-xs">{{ batch.batch_number }}</td>
                      <td [class.text-rose-600]="batch.is_expired">{{ formatDate(batch.expiry_date) }}</td>
                      <td class="font-medium">{{ batch.quantity_available }}</td>
                      <td>{{ inr(batch.selling_price) }}</td>
                      <td class="text-right"><button type="button" class="text-[11px] font-semibold text-teal-700" (click)="beginAdjust(batch)">Adjust</button></td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
            @if (adjustingBatch()) {
              <form class="mt-3 flex flex-wrap items-end gap-2 rounded-xl bg-amber-50 p-3" [formGroup]="adjustForm" (ngSubmit)="saveAdjustment()">
                <p class="w-full text-xs font-semibold text-amber-800">Adjust {{ adjustingBatch()!.medicine_name }} · {{ adjustingBatch()!.batch_number }}</p>
                <div><label class="mf-label">Quantity (+/-)</label><input class="mf-input w-28" type="number" formControlName="quantity" /></div>
                <div class="flex-1"><label class="mf-label">Reason</label><input class="mf-input" formControlName="reason" /></div>
                <button type="submit" class="mf-btn-primary" [disabled]="adjustForm.invalid">Post adjustment</button>
              </form>
            }
          </div>
        }

        @case ('purchase') {
          <div class="p-4">
            <div class="mb-3 flex flex-wrap items-center gap-2">
              <select class="mf-input w-64" [value]="supplierId()" (change)="supplierId.set($any($event.target).value)">
                <option value="">Select supplier (optional)</option>
                @for (supplier of suppliers(); track supplier.id) { <option [value]="supplier.id">{{ supplier.name }}</option> }
              </select>
              <input class="mf-input w-48" placeholder="New supplier name" [formControl]="newSupplier" />
              <button type="button" class="mf-btn-secondary" (click)="addSupplier()">Add supplier</button>
            </div>
            <form [formGroup]="purchaseForm" (ngSubmit)="savePurchase()">
              <div class="mb-2 flex items-center justify-between"><p class="text-xs font-bold uppercase tracking-wide text-slate-400">Purchase lines</p><button type="button" class="mf-btn-ghost px-2 py-1 text-xs" (click)="addPurchaseItem()">Add line</button></div>
              <div formArrayName="items" class="space-y-2">
                @for (item of purchaseItems.controls; track item; let i = $index) {
                  <div class="grid gap-2 rounded-xl border border-slate-200 p-2 md:grid-cols-12" [formGroupName]="i">
                    <select class="mf-input md:col-span-3" formControlName="medicine_id"><option value="">Medicine</option>@for (medicine of medicines(); track medicine.id) { <option [value]="medicine.id">{{ medicine.name }}</option> }</select>
                    <input class="mf-input md:col-span-2" placeholder="Batch no *" formControlName="batch_number" />
                    <input class="mf-input md:col-span-2" type="date" formControlName="expiry_date" />
                    <input class="mf-input md:col-span-1" type="number" min="1" placeholder="Qty" formControlName="quantity" />
                    <input class="mf-input md:col-span-1" type="number" min="0" step="0.01" placeholder="Cost" formControlName="unit_cost" />
                    <input class="mf-input md:col-span-1" type="number" min="0" step="0.01" placeholder="MRP" formControlName="selling_price" />
                    <button type="button" class="md:col-span-2 flex items-center justify-end text-rose-600" [disabled]="purchaseItems.length === 1" (click)="removePurchaseItem(i)"><mat-icon class="text-[18px]">delete</mat-icon></button>
                  </div>
                }
              </div>
              <div class="mt-3 flex justify-end"><button type="submit" class="mf-btn-primary" [disabled]="purchaseForm.invalid || saving()">Receive purchase</button></div>
            </form>

            <p class="mb-2 mt-6 text-sm font-semibold">Purchase history</p>
            <table class="mf-table">
              <thead><tr><th>Number</th><th>Date</th><th>Total</th><th>Status</th></tr></thead>
              <tbody>@for (purchase of purchases(); track purchase.id) { <tr><td class="font-mono text-xs">{{ purchase.purchase_number }}</td><td>{{ formatDate(purchase.purchase_date) }}</td><td>{{ inr(purchase.total_amount) }}</td><td><ui-status-badge [status]="purchase.status" /></td></tr> }</tbody>
            </table>
          </div>
        }

        @case ('dispense') {
          <div class="grid gap-4 p-4 xl:grid-cols-2">
            <div>
              <p class="mb-2 text-sm font-semibold">Prescriptions awaiting dispensing</p>
              @for (rx of pendingPrescriptions(); track rx.id) {
                <div class="mb-2 rounded-xl border border-slate-200 p-3">
                  <div class="flex items-center justify-between gap-2">
                    <div>
                      <p class="text-sm font-medium">{{ rx.prescription_number }} · {{ rx.patient_name }}</p>
                      <p class="text-[11px] text-slate-400">{{ rx.doctor_name }} · {{ rx.items.length }} item(s)</p>
                    </div>
                    <div class="flex items-center gap-2">
                      <ui-status-badge [status]="rx.status" />
                      <button type="button" class="mf-btn-primary px-2 py-1 text-[11px]" (click)="dispense(rx)" [disabled]="saving()">Dispense</button>
                    </div>
                  </div>
                </div>
              } @empty {
                <ui-empty-state title="No pending prescriptions" message="Issued prescriptions will appear here for dispensing." icon="medication" />
              }
            </div>
            <div>
              <p class="mb-2 text-sm font-semibold">Counter sale</p>
              <form class="rounded-xl border border-slate-200 p-3" [formGroup]="saleForm" (ngSubmit)="createSale()">
                <label class="mf-label">Batch</label>
                <select class="mf-input mb-2" formControlName="batch_id">
                  <option value="">Select batch</option>
                  @for (batch of batches(); track batch.id) {
                    @if (!batch.is_expired && batch.quantity_available > 0) { <option [value]="batch.id">{{ batch.medicine_name }} · {{ batch.batch_number }} · {{ batch.quantity_available }} left</option> }
                  }
                </select>
                <label class="mf-label">Quantity</label>
                <input class="mf-input mb-2" type="number" min="1" formControlName="quantity" />
                <button type="submit" class="mf-btn-secondary w-full" [disabled]="saleForm.invalid || saving()">Record sale</button>
              </form>
              <p class="mb-2 mt-4 text-sm font-semibold">Recent sales</p>
              <table class="mf-table">
                <thead><tr><th>Number</th><th>Date</th><th>Total</th><th>Invoice</th></tr></thead>
                <tbody>@for (sale of sales(); track sale.id) { <tr><td class="font-mono text-xs">{{ sale.sale_number }}</td><td>{{ formatDate(sale.sale_date) }}</td><td>{{ inr(sale.total_amount) }}</td><td class="text-xs">{{ sale.invoice_id ? 'Linked' : '-' }}</td></tr> }</tbody>
              </table>
            </div>
          </div>
        }
      }
    </div>
  `,
})
export class PharmacyPage {
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  private readonly fb = inject(FormBuilder);

  readonly tabs = [
    { key: 'catalogue', label: 'Catalogue' },
    { key: 'inventory', label: 'Batches & stock' },
    { key: 'purchase', label: 'Purchases' },
    { key: 'dispense', label: 'Dispense & sales' },
  ];
  readonly tab = signal('catalogue');
  readonly medicines = signal<Medicine[]>([]);
  readonly batches = signal<MedicineBatch[]>([]);
  readonly stock = signal<StockSummary[]>([]);
  readonly lowStock = signal<LowStock[]>([]);
  readonly expiring = signal<MedicineBatch[]>([]);
  readonly suppliers = signal<Supplier[]>([]);
  readonly purchases = signal<Purchase[]>([]);
  readonly sales = signal<Sale[]>([]);
  readonly prescriptions = signal<Prescription[]>([]);
  readonly patients = signal<Patient[]>([]);
  readonly supplierId = signal('');
  readonly adjustingBatch = signal<MedicineBatch | null>(null);
  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly formatDate = formatDate;
  readonly inr = inr;

  readonly newSupplier = this.fb.nonNullable.control('');
  readonly medicineForm = this.fb.nonNullable.group({
    name: ['', Validators.required], generic_name: [''], dosage_form: [''], strength: [''],
    unit: ['unit'], reorder_level: [10],
  });
  readonly adjustForm = this.fb.nonNullable.group({
    quantity: [0, [Validators.required, Validators.min(-10000)]],
    reason: ['', [Validators.required, Validators.minLength(3)]],
  });
  readonly purchaseForm = this.fb.nonNullable.group({
    items: this.fb.nonNullable.array([this.purchaseItemGroup()]),
  });
  readonly saleForm = this.fb.nonNullable.group({
    batch_id: ['', Validators.required], quantity: [1, [Validators.required, Validators.min(1)]],
  });

  constructor() {
    this.reloadAll();
    this.api.get<Page<Patient>>('/patients', { size: 100 }).subscribe((page) => this.patients.set(page.items));
  }

  get purchaseItems(): FormArray {
    return this.purchaseForm.controls.items;
  }

  pendingPrescriptions(): Prescription[] {
    return this.prescriptions().filter((rx) => ['issued', 'partially_dispensed'].includes(rx.status));
  }

  private purchaseItemGroup() {
    return this.fb.nonNullable.group({
      medicine_id: ['', Validators.required], batch_number: ['', Validators.required], expiry_date: [todayIso(), Validators.required],
      quantity: [1, [Validators.required, Validators.min(1)]],
      unit_cost: [0, [Validators.required, Validators.min(0)]],
      selling_price: [0, [Validators.required, Validators.min(0)]],
    });
  }

  reloadAll(): void {
    this.loading.set(true);
    this.api.get<Page<Medicine>>('/pharmacy/medicines', { size: 100, include_inactive: true }).subscribe((page) => {
      this.medicines.set(page.items);
      this.loading.set(false);
    });
    this.api.get<MedicineBatch[]>('/pharmacy/batches', { available_only: false, limit: 300 }).subscribe((batches) => this.batches.set(batches));
    this.api.get<StockSummary[]>('/pharmacy/stock').subscribe((stock) => this.stock.set(stock));
    this.api.get<LowStock[]>('/pharmacy/low-stock').subscribe((items) => this.lowStock.set(items));
    this.api.get<MedicineBatch[]>('/pharmacy/expiring', { days: 90 }).subscribe((items) => this.expiring.set(items));
    this.api.get<Supplier[]>('/pharmacy/suppliers').subscribe((items) => this.suppliers.set(items));
    this.api.get<Page<Purchase>>('/pharmacy/purchases', { size: 20 }).subscribe((page) => this.purchases.set(page.items));
    this.api.get<Page<Sale>>('/pharmacy/sales', { size: 20 }).subscribe((page) => this.sales.set(page.items));
    this.api.get<Page<Prescription>>('/prescriptions', { size: 100 }).subscribe((page) => this.prescriptions.set(page.items));
  }

  addMedicine(): void {
    if (this.medicineForm.invalid) return;
    this.saving.set(true);
    this.api.post('/pharmacy/medicines', this.medicineForm.getRawValue()).subscribe({
      next: () => { this.saving.set(false); this.medicineForm.reset({ unit: 'unit', reorder_level: 10 }); this.toast.success('Medicine added'); this.reloadAll(); },
      error: () => this.saving.set(false),
    });
  }

  addSupplier(): void {
    if (!this.newSupplier.value) return;
    this.api.post('/pharmacy/suppliers', { name: this.newSupplier.value }).subscribe(() => {
      this.newSupplier.reset();
      this.api.get<Supplier[]>('/pharmacy/suppliers').subscribe((items) => this.suppliers.set(items));
    });
  }

  addPurchaseItem(): void {
    this.purchaseItems.push(this.purchaseItemGroup());
  }

  removePurchaseItem(index: number): void {
    if (this.purchaseItems.length > 1) this.purchaseItems.removeAt(index);
  }

  savePurchase(): void {
    if (this.purchaseForm.invalid) return;
    this.saving.set(true);
    this.api.post('/pharmacy/purchases', { supplier_id: this.supplierId() || null, items: this.purchaseForm.getRawValue().items }).subscribe({
      next: () => {
        this.saving.set(false); this.toast.success('Stock received');
        this.purchaseItems.clear(); this.purchaseItems.push(this.purchaseItemGroup());
        this.reloadAll();
      },
      error: () => this.saving.set(false),
    });
  }

  beginAdjust(batch: MedicineBatch): void {
    this.adjustingBatch.set(batch);
    this.adjustForm.reset({ quantity: 0 });
  }

  saveAdjustment(): void {
    const batch = this.adjustingBatch();
    if (!batch || this.adjustForm.invalid) return;
    this.api.post('/pharmacy/stock-adjustments', { batch_id: batch.id, ...this.adjustForm.getRawValue() }).subscribe(() => {
      this.adjustingBatch.set(null);
      this.toast.success('Stock adjusted');
      this.reloadAll();
    });
  }

  dispense(rx: Prescription): void {
    this.saving.set(true);
    this.api.post<{ invoice_id: string | null; prescription_status: string }>('/pharmacy/dispense', { prescription_id: rx.id, create_invoice: true }).subscribe({
      next: (result) => {
        this.saving.set(false);
        this.toast.success(`Dispensed · prescription ${result.prescription_status}${result.invoice_id ? ' · invoice created' : ''}`);
        this.reloadAll();
      },
      error: () => this.saving.set(false),
    });
  }

  createSale(): void {
    if (this.saleForm.invalid) return;
    this.saving.set(true);
    this.api.post('/pharmacy/sales', { items: [this.saleForm.getRawValue()] }).subscribe({
      next: () => { this.saving.set(false); this.saleForm.reset({ quantity: 1 }); this.toast.success('Sale recorded'); this.reloadAll(); },
      error: () => this.saving.set(false),
    });
  }
}
