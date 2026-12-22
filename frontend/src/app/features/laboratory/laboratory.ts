import { Component, computed, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';

import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { Doctor, LabOrder, LabOrderItem, LabTest, Page, Patient } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { formatDate, formatDateTime, inr } from '../../shared/format';
import { EmptyState, PageHeader, Spinner, StatusBadge, Tabs } from '../../shared/ui';

@Component({
  selector: 'app-laboratory',
  imports: [ReactiveFormsModule, MatIconModule, PageHeader, StatusBadge, EmptyState, Spinner, Tabs],
  template: `
    <ui-page-header title="Laboratory" subtitle="Order tests, track samples, enter and verify results." />
    <div class="mf-card overflow-hidden">
      <div class="px-3 pt-2"><ui-tabs [tabs]="tabs" [active]="tab()" (tabChange)="tab.set($event)" /></div>

      @switch (tab()) {
        @case ('orders') {
          <div class="grid gap-4 p-4 xl:grid-cols-5">
            <div class="xl:col-span-3">
              <div class="mb-2 flex flex-wrap items-center gap-2">
                <select class="mf-input w-44" [value]="statusFilter()" (change)="statusFilter.set($any($event.target).value); loadOrders()">
                  <option value="">All statuses</option><option value="ordered">Ordered</option><option value="in_progress">In progress</option><option value="completed">Completed</option>
                </select>
                <button type="button" class="mf-btn-ghost" (click)="loadOrders()"><mat-icon class="text-[18px]">refresh</mat-icon></button>
              </div>
              @if (loading()) { <ui-spinner /> } @else {
                <div class="overflow-x-auto rounded-xl border border-slate-200">
                  <table class="mf-table">
                    <thead><tr><th>Order</th><th>Patient</th><th>Tests</th><th>Status</th></tr></thead>
                    <tbody>
                      @for (order of orders(); track order.id) {
                        <tr class="cursor-pointer" [class.bg-teal-50/50]="selectedOrderId() === order.id" (click)="selectedOrderId.set(order.id)">
                          <td class="font-mono text-xs">{{ order.order_number }}<p class="font-sans text-[10px] uppercase text-slate-400">{{ order.priority }}</p></td>
                          <td>{{ order.patient_name }}</td>
                          <td class="text-xs">{{ order.items.length }}</td>
                          <td><ui-status-badge [status]="order.status" /></td>
                        </tr>
                      } @empty {
                        <tr><td colspan="4" class="py-8 text-center text-xs text-slate-400">No lab orders.</td></tr>
                      }
                    </tbody>
                  </table>
                </div>
              }
            </div>

            <div class="xl:col-span-2">
              <form class="rounded-xl border border-slate-200 p-3" [formGroup]="orderForm" (ngSubmit)="createOrder()">
                <p class="mb-2 text-sm font-semibold">New lab order</p>
                <select class="mf-input mb-2" formControlName="patient_id"><option value="">Patient</option>@for (patient of patients(); track patient.id) { <option [value]="patient.id">{{ patient.first_name }} {{ patient.last_name }}</option> }</select>
                <select class="mf-input mb-2" formControlName="doctor_id"><option value="">Ordering doctor (optional)</option>@for (doctor of doctors(); track doctor.id) { <option [value]="doctor.id">{{ doctor.full_name }}</option> }</select>
                <select class="mf-input mb-2" formControlName="priority"><option value="routine">Routine</option><option value="urgent">Urgent</option><option value="stat">STAT</option></select>
                <p class="mf-label">Tests</p>
                <div class="mb-2 flex flex-wrap gap-1">
                  @for (test of tests(); track test.id) {
                    <button type="button" class="rounded-lg border px-2 py-1 text-[11px]" [class]="selectedTests().includes(test.id) ? 'border-teal-600 bg-teal-50 text-teal-700' : 'border-slate-200 text-slate-600'" (click)="toggleTest(test.id)">{{ test.name }}</button>
                  }
                </div>
                <button type="submit" class="mf-btn-primary w-full" [disabled]="orderForm.invalid || !selectedTests().length || saving()">Place order</button>
              </form>

              @if (selectedOrder(); as order) {
                <div class="mt-3 rounded-xl border border-slate-200 p-3">
                  <div class="mb-2 flex items-center justify-between"><p class="text-sm font-semibold">{{ order.order_number }}</p><ui-status-badge [status]="order.status" /></div>
                  @for (item of order.items; track item.id) {
                    <div class="mb-2 rounded-lg bg-slate-50 p-2">
                      <div class="flex items-center justify-between gap-2">
                        <div>
                          <p class="text-xs font-semibold text-slate-700">{{ item.test_name }}</p>
                          <p class="text-[10px] text-slate-400">{{ item.status }} {{ item.sample ? '· sample ' + item.sample.sample_number : '' }}</p>
                        </div>
                        <div class="flex flex-wrap justify-end gap-1">
                          @if (item.status === 'ordered' && auth.can('laboratory.manage')) {
                            <button type="button" class="mf-btn-ghost px-2 py-1 text-[10px]" (click)="collectSample(item)">Collect sample</button>
                          }
                          @if (!item.result && item.status !== 'ordered' && auth.can('laboratory.results.enter')) {
                            <button type="button" class="mf-btn-ghost px-2 py-1 text-[10px]" (click)="beginResult(item)">Enter result</button>
                          }
                          @if (item.result && item.result.status === 'pending_verification' && auth.can('laboratory.results.verify')) {
                            <button type="button" class="mf-btn-primary px-2 py-1 text-[10px]" (click)="verify(item.result!.id)">Verify</button>
                          }
                          @if (item.result && item.result.status === 'verified') {
                            @if (!item.result.released_to_patient && auth.can('laboratory.results.verify')) {
                              <button type="button" class="mf-btn-ghost px-2 py-1 text-[10px]" (click)="release(item.result!.id)">Release</button>
                            }
                            <button type="button" class="mf-btn-ghost px-2 py-1 text-[10px]" (click)="openReport(item.result!.id)">Report</button>
                          }
                        </div>
                      </div>
                      @if (item.result) {
                        <p class="mt-1 text-[11px] text-slate-600">Result: <span class="font-semibold">{{ item.result.result_value }}</span> {{ item.result.result_unit || '' }} · {{ item.result.status }}</p>
                      }
                    </div>
                  }

                  @if (resultItem()) {
                    <form class="mt-2 rounded-lg bg-teal-50 p-2" [formGroup]="resultForm" (ngSubmit)="saveResult()">
                      <p class="mb-1 text-[11px] font-semibold text-teal-800">Result for {{ resultItem()!.test_name }}</p>
                      <div class="grid grid-cols-2 gap-1">
                        <input class="mf-input" placeholder="Result value *" formControlName="result_value" />
                        <input class="mf-input" placeholder="Unit" formControlName="result_unit" />
                        <input class="mf-input" placeholder="Reference range" formControlName="reference_range" />
                        <input class="mf-input" placeholder="Interpretation" formControlName="interpretation" />
                      </div>
                      <div class="mt-1 flex justify-end gap-1"><button type="button" class="mf-btn-ghost px-2 py-1 text-[10px]" (click)="resultItem.set(null)">Cancel</button><button type="submit" class="mf-btn-primary px-2 py-1 text-[10px]" [disabled]="resultForm.invalid">Save result</button></div>
                    </form>
                  }
                </div>
              }
            </div>
          </div>
        }

        @case ('catalogue') {
          <div class="p-4">
            <form class="mb-4 grid gap-2 rounded-xl bg-slate-50 p-3 md:grid-cols-6" [formGroup]="testForm" (ngSubmit)="addTest()">
              <input class="mf-input md:col-span-2" placeholder="Test name *" formControlName="name" />
              <input class="mf-input" placeholder="Category" formControlName="category" />
              <input class="mf-input" type="number" min="0" placeholder="Price" formControlName="price" />
              <input class="mf-input" placeholder="Sample type" formControlName="sample_type" />
              <button type="submit" class="mf-btn-primary" [disabled]="testForm.invalid">Add test</button>
            </form>
            <table class="mf-table">
              <thead><tr><th>Code</th><th>Test</th><th>Category</th><th>Sample</th><th>Price</th></tr></thead>
              <tbody>
                @for (test of tests(); track test.id) {
                  <tr><td class="font-mono text-xs">{{ test.test_code }}</td><td class="font-medium">{{ test.name }}</td><td>{{ test.category || '-' }}</td><td>{{ test.sample_type || '-' }}</td><td>{{ inr(test.price) }}</td></tr>
                }
              </tbody>
            </table>
          </div>
        }
      }
    </div>
  `,
})
export class LaboratoryPage {
  readonly auth = inject(AuthService);
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  private readonly fb = inject(FormBuilder);

  readonly tabs = [{ key: 'orders', label: 'Orders & results' }, { key: 'catalogue', label: 'Test catalogue' }];
  readonly tab = signal('orders');
  readonly orders = signal<LabOrder[]>([]);
  readonly tests = signal<LabTest[]>([]);
  readonly patients = signal<Patient[]>([]);
  readonly doctors = signal<Doctor[]>([]);
  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly selectedOrderId = signal<string | null>(null);
  readonly selectedTests = signal<string[]>([]);
  readonly statusFilter = signal('');
  readonly resultItem = signal<LabOrderItem | null>(null);
  readonly formatDate = formatDate;
  readonly formatDateTime = formatDateTime;
  readonly inr = inr;

  readonly selectedOrder = computed(() => this.orders().find((order) => order.id === this.selectedOrderId()) ?? null);

  readonly orderForm = this.fb.nonNullable.group({
    patient_id: ['', Validators.required], doctor_id: [''], priority: ['routine'],
  });
  readonly resultForm = this.fb.nonNullable.group({
    result_value: ['', Validators.required], result_unit: [''], reference_range: [''], interpretation: [''],
  });
  readonly testForm = this.fb.nonNullable.group({
    name: ['', Validators.required], category: [''], price: [0], sample_type: [''], turnaround_time: [''],
  });

  constructor() {
    this.loadOrders();
    this.loadTests();
    this.api.get<Page<Patient>>('/patients', { size: 100 }).subscribe((page) => this.patients.set(page.items));
    this.api.get<Page<Doctor>>('/doctors', { size: 100 }).subscribe((page) => this.doctors.set(page.items));
  }

  loadOrders(): void {
    this.loading.set(true);
    this.api.get<Page<LabOrder>>('/laboratory/orders', { size: 50, status: this.statusFilter() || undefined }).subscribe({
      next: (page) => { this.orders.set(page.items); this.loading.set(false); },
      error: () => this.loading.set(false),
    });
  }

  loadTests(): void {
    this.api.get<LabTest[]>('/laboratory/tests').subscribe((tests) => this.tests.set(tests));
  }

  toggleTest(testId: string): void {
    const selected = this.selectedTests();
    this.selectedTests.set(selected.includes(testId) ? selected.filter((id) => id !== testId) : [...selected, testId]);
  }

  createOrder(): void {
    if (this.orderForm.invalid || !this.selectedTests().length) return;
    this.saving.set(true);
    this.api.post('/laboratory/orders', {
      ...this.orderForm.getRawValue(), doctor_id: this.orderForm.getRawValue().doctor_id || null,
      test_ids: this.selectedTests(),
    }).subscribe({
      next: () => { this.saving.set(false); this.selectedTests.set([]); this.toast.success('Lab order created'); this.loadOrders(); },
      error: () => this.saving.set(false),
    });
  }

  collectSample(item: LabOrderItem): void {
    this.api.post('/laboratory/samples/collect', { order_item_id: item.id }).subscribe(() => { this.toast.success('Sample collected'); this.loadOrders(); });
  }

  beginResult(item: LabOrderItem): void {
    this.resultItem.set(item);
    this.resultForm.reset();
  }

  saveResult(): void {
    const item = this.resultItem();
    if (!item || this.resultForm.invalid) return;
    this.api.post('/laboratory/results', { order_item_id: item.id, ...this.resultForm.getRawValue() }).subscribe(() => {
      this.resultItem.set(null);
      this.toast.success('Result saved; awaiting verification');
      this.loadOrders();
    });
  }

  verify(resultId: string): void {
    this.api.post(`/laboratory/results/${resultId}/verify`).subscribe(() => { this.toast.success('Result verified'); this.loadOrders(); });
  }

  release(resultId: string): void {
    this.api.post(`/laboratory/results/${resultId}/release`).subscribe(() => { this.toast.success('Result released to patient'); this.loadOrders(); });
  }

  openReport(resultId: string): void {
    this.api.download(`/laboratory/results/${resultId}/report`).subscribe((blob) => {
      const url = URL.createObjectURL(blob);
      window.open(url, '_blank');
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    });
  }

  addTest(): void {
    if (this.testForm.invalid) return;
    this.api.post('/laboratory/tests', this.testForm.getRawValue()).subscribe(() => {
      this.testForm.reset({ price: 0 });
      this.toast.success('Test added');
      this.loadTests();
    });
  }
}
