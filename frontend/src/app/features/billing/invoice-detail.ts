import { Component, inject, input, OnInit, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';

import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { Invoice, Payment, Refund } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { formatDate, formatDateTime, inr } from '../../shared/format';
import { PageHeader, Spinner, StatusBadge } from '../../shared/ui';

@Component({
  selector: 'app-invoice-detail',
  imports: [ReactiveFormsModule, MatIconModule, PageHeader, Spinner, StatusBadge],
  template: `
    @if (loading()) {
      <ui-spinner />
    } @else if (invoice()) {
      <ui-page-header [title]="'Invoice ' + invoice()!.invoice_number" [subtitle]="invoice()!.patient_name + ' · ' + formatDate(invoice()!.invoice_date)">
        <ui-status-badge [status]="invoice()!.status" />
        <button type="button" class="mf-btn-secondary" (click)="openPdf()"><mat-icon class="text-[18px]">picture_as_pdf</mat-icon> Receipt</button>
      </ui-page-header>

      <div class="mb-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <div class="mf-card p-3"><p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Total</p><p class="mt-1 text-lg font-bold">{{ inr(invoice()!.total_amount) }}</p></div>
        <div class="mf-card p-3"><p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Paid</p><p class="mt-1 text-lg font-bold text-emerald-700">{{ inr(invoice()!.paid_amount) }}</p></div>
        <div class="mf-card p-3"><p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Balance</p><p class="mt-1 text-lg font-bold text-rose-600">{{ inr(invoice()!.balance_amount) }}</p></div>
        <div class="mf-card p-3"><p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Subtotal / tax / discount</p><p class="mt-1 text-xs text-slate-600">{{ inr(invoice()!.subtotal) }} · {{ inr(invoice()!.tax_amount) }} · {{ inr(invoice()!.discount_amount) }}</p></div>
      </div>

      <div class="grid gap-4 xl:grid-cols-3">
        <div class="space-y-4 xl:col-span-2">
          <div class="mf-card overflow-hidden">
            <p class="border-b border-slate-100 px-4 py-3 text-sm font-semibold">Charges</p>
            <table class="mf-table">
              <thead><tr><th>Description</th><th>Type</th><th>Qty</th><th>Rate</th><th>Total</th></tr></thead>
              <tbody>
                @for (item of invoice()!.items; track item.id) {
                  <tr><td>{{ item.description }}</td><td class="capitalize text-xs">{{ item.item_type }}</td><td>{{ item.quantity }}</td><td>{{ inr(item.unit_price) }}</td><td>{{ inr(item.total_amount) }}</td></tr>
                }
              </tbody>
            </table>
          </div>

          <div class="mf-card overflow-hidden">
            <p class="border-b border-slate-100 px-4 py-3 text-sm font-semibold">Payments</p>
            <table class="mf-table">
              <thead><tr><th>Receipt</th><th>Date</th><th>Method</th><th>Amount</th><th>Status</th><th></th></tr></thead>
              <tbody>
                @for (payment of invoice()!.payments; track payment.id) {
                  <tr>
                    <td class="font-mono text-xs">{{ payment.receipt_number }}</td>
                    <td>{{ formatDateTime(payment.paid_at) }}</td>
                    <td class="capitalize">{{ payment.payment_method.replaceAll('_', ' ') }}</td>
                    <td class="font-medium">{{ inr(payment.amount) }}</td>
                    <td><ui-status-badge [status]="payment.status" /></td>
                    <td class="text-right"><button type="button" class="text-[11px] font-semibold text-teal-700" (click)="beginRefund(payment)">Refund</button></td>
                  </tr>
                } @empty {
                  <tr><td colspan="6" class="py-6 text-center text-xs text-slate-400">No payments yet.</td></tr>
                }
              </tbody>
            </table>
          </div>

          @if (invoice()!.refunds.length) {
            <div class="mf-card overflow-hidden">
              <p class="border-b border-slate-100 px-4 py-3 text-sm font-semibold">Refunds</p>
              <table class="mf-table">
                <thead><tr><th>Amount</th><th>Reason</th><th>Status</th><th></th></tr></thead>
                <tbody>
                  @for (refund of invoice()!.refunds; track refund.id) {
                    <tr>
                      <td>{{ inr(refund.amount) }}</td><td>{{ refund.reason }}</td><td><ui-status-badge [status]="refund.status" /></td>
                      <td class="text-right">
                        @if (refund.status === 'pending' && auth.can('payments.refund')) {
                          <button type="button" class="mf-btn-ghost px-2 py-1 text-[11px]" (click)="approveRefund(refund)">Approve</button>
                          <button type="button" class="mf-btn-ghost px-2 py-1 text-[11px] text-rose-600" (click)="rejectRefund(refund)">Reject</button>
                        }
                      </td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
          }
        </div>

        <div class="space-y-4">
          <div class="mf-card p-4">
            <p class="mb-3 text-sm font-semibold">Collect payment</p>
            <form class="space-y-2" [formGroup]="paymentForm" (ngSubmit)="recordPayment()">
              <div><label class="mf-label">Amount</label><input class="mf-input" type="number" min="0.01" step="0.01" [max]="invoice()!.balance_amount" formControlName="amount" /></div>
              <div><label class="mf-label">Method</label><select class="mf-input" formControlName="payment_method"><option value="cash">Cash</option><option value="upi">UPI</option><option value="card">Card</option><option value="bank_transfer">Bank transfer</option><option value="other">Other</option></select></div>
              <div><label class="mf-label">Reference</label><input class="mf-input" formControlName="transaction_reference" placeholder="UPI / card reference" /></div>
              <button type="submit" class="mf-btn-primary w-full" [disabled]="paymentForm.invalid || saving() || Number(invoice()!.balance_amount) <= 0">Record payment</button>
            </form>
          </div>

          @if (refundTarget()) {
            <div class="mf-card p-4">
              <div class="mb-2 flex items-center justify-between"><p class="text-sm font-semibold">Refund request</p><button type="button" (click)="refundTarget.set(null)"><mat-icon class="text-[18px] text-slate-400">close</mat-icon></button></div>
              <p class="mb-2 text-[11px] text-slate-400">Payment {{ refundTarget()!.receipt_number }} · {{ inr(refundTarget()!.amount) }}</p>
              <form class="space-y-2" [formGroup]="refundForm" (ngSubmit)="requestRefund()">
                <input class="mf-input" type="number" min="0.01" step="0.01" formControlName="amount" placeholder="Amount" />
                <input class="mf-input" formControlName="reason" placeholder="Reason" />
                <button type="submit" class="mf-btn-secondary w-full" [disabled]="refundForm.invalid">Submit for approval</button>
              </form>
            </div>
          }
        </div>
      </div>
    }
  `,
})
export class InvoiceDetailPage implements OnInit {
  readonly id = input.required<string>();
  readonly auth = inject(AuthService);
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  private readonly fb = inject(FormBuilder);

  readonly invoice = signal<Invoice | null>(null);
  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly refundTarget = signal<Payment | null>(null);
  readonly formatDate = formatDate;
  readonly formatDateTime = formatDateTime;
  readonly inr = inr;
  readonly Number = Number;

  readonly paymentForm = this.fb.nonNullable.group({
    amount: [0, [Validators.required, Validators.min(0.01)]],
    payment_method: ['cash', Validators.required],
    transaction_reference: [''],
  });
  readonly refundForm = this.fb.nonNullable.group({
    amount: [0, [Validators.required, Validators.min(0.01)]],
    reason: ['', [Validators.required, Validators.minLength(3)]],
  });

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.api.get<Invoice>(`/invoices/${this.id()}`).subscribe({
      next: (invoice) => {
        this.invoice.set(invoice);
        this.paymentForm.patchValue({ amount: Number(invoice.balance_amount) });
        this.loading.set(false);
      },
      error: () => this.loading.set(false),
    });
  }

  recordPayment(): void {
    if (this.paymentForm.invalid) return;
    this.saving.set(true);
    this.api.post(`/invoices/${this.id()}/payments`, this.paymentForm.getRawValue()).subscribe({
      next: () => {
        this.saving.set(false);
        this.toast.success('Payment recorded');
        this.paymentForm.reset({ payment_method: 'cash' });
        this.load();
      },
      error: () => this.saving.set(false),
    });
  }

  beginRefund(payment: Payment): void {
    this.refundTarget.set(payment);
    this.refundForm.reset({ amount: Number(payment.amount) });
  }

  requestRefund(): void {
    const payment = this.refundTarget();
    if (!payment || this.refundForm.invalid) return;
    this.api.post<Refund>(`/payments/${payment.id}/refunds`, this.refundForm.getRawValue()).subscribe(() => {
      this.refundTarget.set(null);
      this.toast.success('Refund requested; approval required');
      this.load();
    });
  }

  approveRefund(refund: Refund): void {
    this.api.post(`/refunds/${refund.id}/approve`).subscribe(() => {
      this.toast.success('Refund approved');
      this.load();
    });
  }

  rejectRefund(refund: Refund): void {
    this.api.post(`/refunds/${refund.id}/reject`).subscribe(() => {
      this.toast.info('Refund rejected');
      this.load();
    });
  }

  openPdf(): void {
    this.api.download(`/invoices/${this.id()}/receipt`).subscribe((blob) => {
      const url = URL.createObjectURL(blob);
      window.open(url, '_blank');
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    });
  }
}
