import { Component, inject, signal } from '@angular/core';
import { ApiService } from '../../core/api.service';
import { inr } from '../../shared/format';
import { PageHeader, Spinner, Tabs } from '../../shared/ui';

@Component({
  selector: 'app-reports',
  imports: [PageHeader, Tabs, Spinner],
  template: `
    <ui-page-header title="Reports" subtitle="Operational, financial, pharmacy, laboratory and occupancy analytics.">
      <input type="date" class="mf-input w-40" [value]="dateFrom()" (change)="dateFrom.set($any($event.target).value); load()" />
      <input type="date" class="mf-input w-40" [value]="dateTo()" (change)="dateTo.set($any($event.target).value); load()" />
    </ui-page-header>

    <div class="mf-card overflow-hidden">
      <div class="px-3 pt-2"><ui-tabs [tabs]="tabs" [active]="tab()" (tabChange)="changeTab($event)" /></div>
      <div class="p-4">
        @if (loading()) {
          <ui-spinner />
        } @else if (data()) {
          @switch (tab()) {
            @case ('overview') {
              <div class="grid grid-cols-2 gap-3 md:grid-cols-4">
                @for (metric of overviewMetrics; track metric.key) {
                  <div class="rounded-xl border border-slate-200 p-3"><p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">{{ metric.label }}</p><p class="mt-1 text-lg font-bold text-slate-900">{{ metric.money ? inr(data()[metric.key]) : data()[metric.key] }}</p></div>
                }
              </div>
            }
            @case ('revenue') {
              <div class="mb-4 grid grid-cols-3 gap-3">
                <div class="rounded-xl bg-teal-50 p-3"><p class="text-[10px] font-bold uppercase text-teal-700">Collected</p><p class="text-lg font-bold text-teal-800">{{ inr(data().total_collected) }}</p></div>
                <div class="rounded-xl bg-rose-50 p-3"><p class="text-[10px] font-bold uppercase text-rose-700">Refunded</p><p class="text-lg font-bold text-rose-800">{{ inr(data().total_refunded) }}</p></div>
                <div class="rounded-xl bg-slate-100 p-3"><p class="text-[10px] font-bold uppercase text-slate-500">Net</p><p class="text-lg font-bold text-slate-800">{{ inr(data().net) }}</p></div>
              </div>
              <div class="grid gap-4 md:grid-cols-2">
                <div><p class="mb-2 text-xs font-bold uppercase text-slate-400">By payment method</p><table class="mf-table"><thead><tr><th>Method</th><th>Amount</th></tr></thead><tbody>@for (row of data().by_method; track row.method) { <tr><td class="capitalize">{{ row.method.replaceAll('_', ' ') }}</td><td>{{ inr(row.amount) }}</td></tr> }</tbody></table></div>
                <div><p class="mb-2 text-xs font-bold uppercase text-slate-400">By day</p><table class="mf-table"><thead><tr><th>Date</th><th>Amount</th></tr></thead><tbody>@for (row of data().by_day; track row.date) { <tr><td>{{ row.date }}</td><td>{{ inr(row.amount) }}</td></tr> }</tbody></table></div>
              </div>
            }
            @case ('appointments') {
              <div class="grid gap-4 md:grid-cols-3">
                <div><p class="mb-2 text-xs font-bold uppercase text-slate-400">By status</p>@for (row of data().by_status; track row.status) { <div class="flex justify-between border-b border-slate-100 py-1 text-xs"><span class="capitalize">{{ row.status }}</span><span class="font-semibold">{{ row.count }}</span></div> }</div>
                <div><p class="mb-2 text-xs font-bold uppercase text-slate-400">By doctor</p>@for (row of data().by_doctor; track row.doctor) { <div class="flex justify-between border-b border-slate-100 py-1 text-xs"><span>{{ row.doctor }}</span><span class="font-semibold">{{ row.count }}</span></div> }</div>
                <div><p class="mb-2 text-xs font-bold uppercase text-slate-400">By day</p>@for (row of data().by_day; track row.date) { <div class="flex justify-between border-b border-slate-100 py-1 text-xs"><span>{{ row.date }}</span><span class="font-semibold">{{ row.count }}</span></div> }</div>
              </div>
            }
            @case ('patients') {
              <div class="mb-4 grid grid-cols-2 gap-3">
                <div class="rounded-xl bg-teal-50 p-3"><p class="text-[10px] font-bold uppercase text-teal-700">Total patients</p><p class="text-lg font-bold text-teal-800">{{ data().total_patients }}</p></div>
                <div class="rounded-xl bg-slate-100 p-3"><p class="text-[10px] font-bold uppercase text-slate-500">New in range</p><p class="text-lg font-bold">{{ data().new_patients }}</p></div>
              </div>
              <div class="grid gap-4 md:grid-cols-2">
                <div><p class="mb-2 text-xs font-bold uppercase text-slate-400">By gender</p>@for (row of data().by_gender; track row.gender) { <div class="flex justify-between border-b border-slate-100 py-1 text-xs"><span class="capitalize">{{ row.gender }}</span><span class="font-semibold">{{ row.count }}</span></div> }</div>
                <div><p class="mb-2 text-xs font-bold uppercase text-slate-400">Registrations by day</p>@for (row of data().by_day; track row.date) { <div class="flex justify-between border-b border-slate-100 py-1 text-xs"><span>{{ row.date }}</span><span class="font-semibold">{{ row.count }}</span></div> }</div>
              </div>
            }
            @case ('pharmacy') {
              <div class="grid grid-cols-3 gap-3">
                <div class="rounded-xl bg-teal-50 p-3"><p class="text-[10px] font-bold uppercase text-teal-700">Stock value</p><p class="text-lg font-bold text-teal-800">{{ inr(data().stock_value) }}</p></div>
                <div class="rounded-xl bg-amber-50 p-3"><p class="text-[10px] font-bold uppercase text-amber-700">Expiring (30d)</p><p class="text-lg font-bold text-amber-800">{{ data().expiring_30_days }}</p></div>
                <div class="rounded-xl bg-slate-100 p-3"><p class="text-[10px] font-bold uppercase text-slate-500">Sales in range</p><p class="text-lg font-bold">{{ inr(data().sales_total) }}</p></div>
              </div>
            }
            @case ('laboratory') {
              <div class="mb-4 grid grid-cols-2 gap-3">
                <div class="rounded-xl bg-amber-50 p-3"><p class="text-[10px] font-bold uppercase text-amber-700">Pending orders</p><p class="text-lg font-bold text-amber-800">{{ data().pending_orders }}</p></div>
                <div class="rounded-xl bg-teal-50 p-3"><p class="text-[10px] font-bold uppercase text-teal-700">Completed in range</p><p class="text-lg font-bold text-teal-800">{{ data().completed_orders }}</p></div>
              </div>
              <table class="mf-table"><thead><tr><th>Test</th><th>Count</th><th>Revenue</th></tr></thead><tbody>@for (row of data().by_test; track row.test) { <tr><td>{{ row.test }}</td><td>{{ row.count }}</td><td>{{ inr(row.revenue) }}</td></tr> }</tbody></table>
            }
            @case ('beds') {
              <div class="mb-4 grid grid-cols-4 gap-3">
                <div class="rounded-xl bg-slate-100 p-3"><p class="text-[10px] font-bold uppercase text-slate-500">Total beds</p><p class="text-lg font-bold">{{ data().total_beds }}</p></div>
                <div class="rounded-xl bg-rose-50 p-3"><p class="text-[10px] font-bold uppercase text-rose-700">Occupied</p><p class="text-lg font-bold text-rose-800">{{ data().occupied_beds }}</p></div>
                <div class="rounded-xl bg-teal-50 p-3"><p class="text-[10px] font-bold uppercase text-teal-700">Available</p><p class="text-lg font-bold text-teal-800">{{ data().available_beds }}</p></div>
                <div class="rounded-xl bg-sky-50 p-3"><p class="text-[10px] font-bold uppercase text-sky-700">Occupancy</p><p class="text-lg font-bold text-sky-800">{{ data().occupancy_percentage }}%</p></div>
              </div>
              <table class="mf-table"><thead><tr><th>Ward</th><th>Beds</th></tr></thead><tbody>@for (row of data().by_ward; track row.ward) { <tr><td>{{ row.ward }}</td><td>{{ row.beds }}</td></tr> }</tbody></table>
            }
          }
        }
      </div>
    </div>
  `,
})
export class ReportsPage {
  private readonly api = inject(ApiService);
  readonly tab = signal('overview');
  readonly data = signal<any>(null);
  readonly loading = signal(true);
  readonly dateFrom = signal(new Date(Date.now() - 30 * 86400000).toISOString().slice(0, 10));
  readonly dateTo = signal(new Date().toISOString().slice(0, 10));
  readonly inr = inr;
  readonly tabs = [
    { key: 'overview', label: 'Overview' }, { key: 'revenue', label: 'Revenue' },
    { key: 'appointments', label: 'Appointments' }, { key: 'patients', label: 'Patients' },
    { key: 'pharmacy', label: 'Pharmacy' }, { key: 'laboratory', label: 'Laboratory' },
    { key: 'beds', label: 'Bed occupancy' },
  ];
  readonly overviewMetrics = [
    { key: 'patients_total', label: 'Patients', money: false }, { key: 'appointments_today', label: 'Today appointments', money: false },
    { key: 'patients_waiting', label: 'Waiting', money: false }, { key: 'completed_consultations', label: 'Completed consults', money: false },
    { key: 'revenue_today', label: 'Revenue today', money: true }, { key: 'pending_payments', label: 'Pending payments', money: true },
    { key: 'beds_occupied', label: 'Beds occupied', money: false }, { key: 'beds_available', label: 'Beds available', money: false },
    { key: 'pending_lab_orders', label: 'Pending lab', money: false }, { key: 'low_stock_count', label: 'Low stock', money: false },
    { key: 'pending_prescriptions', label: 'Pending Rx', money: false }, { key: 'results_awaiting_verification', label: 'Awaiting verification', money: false },
  ];

  constructor() {
    this.load();
  }

  changeTab(tab: string): void {
    this.tab.set(tab);
    this.load();
  }

  load(): void {
    this.loading.set(true);
    const range = { date_from: this.dateFrom(), date_to: this.dateTo() };
    const paths: Record<string, string> = {
      overview: '/reports/dashboard', revenue: '/reports/revenue', appointments: '/reports/appointments',
      patients: '/reports/patients', pharmacy: '/reports/pharmacy', laboratory: '/reports/laboratory', beds: '/reports/bed-occupancy',
    };
    const params = this.tab() === 'overview' || this.tab() === 'beds' ? {} : range;
    this.api.get<Record<string, unknown>>(paths[this.tab()], params).subscribe({
      next: (data) => { this.data.set(data); this.loading.set(false); },
      error: () => { this.data.set(null); this.loading.set(false); },
    });
  }
}
