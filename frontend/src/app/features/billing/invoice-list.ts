import { Component, inject, signal } from '@angular/core';
import { FormArray, FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';
import { RouterLink } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { Branch, Invoice, Page, Patient } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { formatDate, inr } from '../../shared/format';
import { EmptyState, PageHeader, Pager, Spinner, StatusBadge } from '../../shared/ui';

@Component({
  selector: 'app-invoice-list',
  imports: [ReactiveFormsModule, RouterLink, MatIconModule, PageHeader, StatusBadge, EmptyState, Spinner, Pager],
  template: `
    <ui-page-header title="Billing" subtitle="Invoices, collections and outstanding balances.">
      <button type="button" class="mf-btn-primary" (click)="showForm.set(!showForm())"><mat-icon class="text-[18px]">{{ showForm() ? 'close' : 'add' }}</mat-icon> {{ showForm() ? 'Close' : 'New invoice' }}</button>
    </ui-page-header>

    @if (showForm()) {
      <form class="mf-card mb-4 p-4" [formGroup]="form" (ngSubmit)="createInvoice()">
        <div class="grid gap-3 md:grid-cols-4">
          <div><label class="mf-label">Branch</label><select class="mf-input" formControlName="branch_id">@for (branch of branches(); track branch.id) { <option [value]="branch.id">{{ branch.name }}</option> }</select></div>
          <div class="md:col-span-2"><label class="mf-label">Patient</label><select class="mf-input" formControlName="patient_id"><option value="">Select patient</option>@for (patient of patients(); track patient.id) { <option [value]="patient.id">{{ patient.first_name }} {{ patient.last_name }} · {{ patient.patient_number }}</option> }</select></div>
          <div><label class="mf-label">Notes</label><input class="mf-input" formControlName="notes" /></div>
        </div>

        <div class="mt-4 space-y-2" formArrayName="items">
          <div class="flex items-center justify-between"><p class="text-xs font-bold uppercase tracking-wide text-slate-400">Charges</p><button type="button" class="mf-btn-ghost px-2 py-1 text-xs" (click)="addItem()">Add line</button></div>
          @for (item of items.controls; track item; let i = $index) {
            <div class="grid gap-2 rounded-xl border border-slate-200 p-2 md:grid-cols-12" [formGroupName]="i">
              <div class="md:col-span-4"><input class="mf-input" placeholder="Description" formControlName="description" /></div>
              <div class="md:col-span-2"><select class="mf-input" formControlName="item_type"><option value="consultation">Consultation</option><option value="service">Service</option><option value="procedure">Procedure</option><option value="pharmacy">Pharmacy</option><option value="laboratory">Laboratory</option><option value="bed">Bed charge</option></select></div>
              <div class="md:col-span-1"><input class="mf-input" type="number" min="0.01" step="0.01" placeholder="Qty" formControlName="quantity" /></div>
              <div class="md:col-span-2"><input class="mf-input" type="number" min="0" step="0.01" placeholder="Unit price" formControlName="unit_price" /></div>
              <div class="md:col-span-1"><input class="mf-input" type="number" min="0" step="0.01" placeholder="Disc." formControlName="discount_amount" /></div>
              <div class="md:col-span-1"><input class="mf-input" type="number" min="0" step="0.01" placeholder="Tax" formControlName="tax_amount" /></div>
              <div class="flex items-center justify-end md:col-span-1"><button type="button" class="mf-btn-ghost px-1 text-rose-600" [disabled]="items.length === 1" (click)="removeItem(i)"><mat-icon class="text-[18px]">delete</mat-icon></button></div>
            </div>
          }
        </div>
        <div class="mt-3 flex items-center justify-between gap-3">
          <div class="flex items-center gap-2 text-xs text-slate-500">Invoice discount <input class="mf-input w-24" type="number" min="0" step="0.01" formControlName="discount_amount" /> tax <input class="mf-input w-24" type="number" min="0" step="0.01" formControlName="tax_amount" /></div>
          <div class="flex items-center gap-3"><span class="text-sm font-semibold">Total {{ inr(previewTotal()) }}</span><button type="submit" class="mf-btn-primary" [disabled]="saving() || form.invalid">Create invoice</button></div>
        </div>
      </form>
    }

    <div class="mf-card overflow-hidden">
      <div class="flex flex-wrap items-center gap-2 border-b border-slate-100 p-3">
        <select class="mf-input w-44" [value]="status()" (change)="status.set($any($event.target).value); load(1)"><option value="">All statuses</option><option value="unpaid">Unpaid</option><option value="partially_paid">Partially paid</option><option value="paid">Paid</option></select>
        <input type="date" class="mf-input w-40" [value]="dateFrom()" (change)="dateFrom.set($any($event.target).value); load(1)" />
        <input type="date" class="mf-input w-40" [value]="dateTo()" (change)="dateTo.set($any($event.target).value); load(1)" />
      </div>
      @if (loading()) {
        <ui-spinner />
      } @else if (invoices().length === 0) {
        <ui-empty-state title="No invoices" message="Create an invoice to start collecting payments." icon="receipt_long" />
      } @else {
        <div class="overflow-x-auto">
          <table class="mf-table">
            <thead><tr><th>Invoice</th><th>Patient</th><th>Date</th><th>Total</th><th>Paid</th><th>Balance</th><th>Status</th><th></th></tr></thead>
            <tbody>
              @for (invoice of invoices(); track invoice.id) {
                <tr>
                  <td class="font-mono text-xs">{{ invoice.invoice_number }}</td>
                  <td>{{ invoice.patient_name }}</td>
                  <td>{{ formatDate(invoice.invoice_date) }}</td>
                  <td>{{ inr(invoice.total_amount) }}</td>
                  <td>{{ inr(invoice.paid_amount) }}</td>
                  <td class="font-medium">{{ inr(invoice.balance_amount) }}</td>
                  <td><ui-status-badge [status]="invoice.status" /></td>
                  <td class="text-right"><a class="text-xs font-semibold text-teal-700" [routerLink]="['/billing', invoice.id]">Open</a></td>
                </tr>
              }
            </tbody>
          </table>
        </div>
        <ui-pager [page]="page()" [pages]="pages()" [total]="total()" (pageChange)="load($event)" />
      }
    </div>
  `,
})
export class InvoiceListPage {
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  private readonly fb = inject(FormBuilder);

  readonly invoices = signal<Invoice[]>([]);
  readonly patients = signal<Patient[]>([]);
  readonly branches = signal<Branch[]>([]);
  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly showForm = signal(false);
  readonly page = signal(1);
  readonly pages = signal(1);
  readonly total = signal(0);
  readonly status = signal('');
  readonly dateFrom = signal('');
  readonly dateTo = signal('');
  readonly formatDate = formatDate;
  readonly inr = inr;

  readonly form = this.fb.nonNullable.group({
    branch_id: ['', Validators.required],
    patient_id: ['', Validators.required],
    notes: [''],
    discount_amount: [0],
    tax_amount: [0],
    items: this.fb.nonNullable.array([this.itemGroup()]),
  });

  constructor() {
    this.load(1);
    this.api.get<Page<Patient>>('/patients', { size: 100 }).subscribe((page) => this.patients.set(page.items));
    this.api.get<Branch[]>('/organizations/current/branches').subscribe((branches) => {
      this.branches.set(branches);
      if (branches.length) this.form.patchValue({ branch_id: branches[0].id });
    });
  }

  get items(): FormArray {
    return this.form.controls.items;
  }

  private itemGroup() {
    return this.fb.nonNullable.group({
      description: ['', Validators.required], item_type: ['service'],
      quantity: [1, [Validators.required, Validators.min(0.01)]],
      unit_price: [0, [Validators.required, Validators.min(0)]],
      discount_amount: [0], tax_amount: [0],
    });
  }

  addItem(): void {
    this.items.push(this.itemGroup());
  }

  removeItem(index: number): void {
    if (this.items.length > 1) this.items.removeAt(index);
  }

  previewTotal(): number {
    const raw = this.form.getRawValue();
    const items = raw.items.reduce((sum, item) => sum + Number(item.quantity) * Number(item.unit_price) - Number(item.discount_amount) + Number(item.tax_amount), 0);
    return Math.max(0, items + Number(raw.tax_amount) - Number(raw.discount_amount));
  }

  load(page = 1): void {
    this.loading.set(true);
    this.api.get<Page<Invoice>>('/invoices', {
      page, size: 15, status: this.status() || undefined, date_from: this.dateFrom() || undefined, date_to: this.dateTo() || undefined,
    }).subscribe({
      next: (result) => {
        this.invoices.set(result.items); this.page.set(result.page); this.pages.set(result.pages); this.total.set(result.total);
        this.loading.set(false);
      },
      error: () => this.loading.set(false),
    });
  }

  createInvoice(): void {
    if (this.form.invalid) return;
    this.saving.set(true);
    this.api.post<Invoice>('/invoices', this.form.getRawValue()).subscribe({
      next: (invoice) => {
        this.saving.set(false); this.showForm.set(false);
        this.toast.success(`Invoice ${invoice.invoice_number} created`);
        this.form.reset({ branch_id: this.branches()[0]?.id, items: [] });
        this.items.clear(); this.items.push(this.itemGroup());
        this.load(1);
      },
      error: () => this.saving.set(false),
    });
  }
}
