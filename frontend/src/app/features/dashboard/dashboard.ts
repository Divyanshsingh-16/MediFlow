import { Component, inject, signal } from '@angular/core';

import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { PageHeader, StatCard } from '../../shared/ui';
import { inr } from '../../shared/format';

@Component({
  selector: 'app-dashboard',
  imports: [PageHeader, StatCard],
  template: `
    <ui-page-header title="Dashboard" [subtitle]="'Welcome back, ' + (auth.user()?.full_name ?? '')">
      <span class="rounded-full bg-teal-50 px-3 py-1 text-xs font-semibold text-teal-700">{{ auth.organization()?.name }}</span>
    </ui-page-header>

    @if (metrics()) {
      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <ui-stat-card label="Total patients" [value]="metrics()!['patients_total']" icon="group" />
        <ui-stat-card label="Today's appointments" [value]="metrics()!['appointments_today']" icon="event" tone="blue" />
        <ui-stat-card label="Waiting now" [value]="metrics()!['patients_waiting']" icon="queue" tone="amber" />
        <ui-stat-card label="Completed consultations" [value]="metrics()!['completed_consultations']" icon="stethoscope" tone="violet" />
        <ui-stat-card label="Revenue today" [value]="inr(metrics()!['revenue_today'])" icon="payments" />
        <ui-stat-card label="Pending payments" [value]="inr(metrics()!['pending_payments'])" icon="receipt_long" tone="rose" />
        <ui-stat-card label="Beds available" [value]="metrics()!['beds_available']" icon="bed" tone="blue" />
        <ui-stat-card label="Beds occupied" [value]="metrics()!['beds_occupied']" icon="hotel" tone="amber" />
        <ui-stat-card label="Active doctors" [value]="metrics()!['active_doctors']" icon="medical_services" tone="violet" />
        <ui-stat-card label="Pending lab orders" [value]="metrics()!['pending_lab_orders']" icon="science" tone="blue" />
        <ui-stat-card label="Low pharmacy stock" [value]="metrics()!['low_stock_count']" icon="medication" tone="rose" />
        <ui-stat-card label="Pending prescriptions" [value]="metrics()!['pending_prescriptions']" icon="description" tone="amber" />
      </div>

      <div class="mt-4 grid gap-4 lg:grid-cols-3">
        <div class="mf-card p-5 lg:col-span-2">
          <h2 class="text-sm font-semibold text-slate-800">Operational snapshot</h2>
          <p class="mt-1 text-xs text-slate-400">Live values from your organization's data.</p>
          <div class="mt-4 space-y-3">
            @for (row of operationalRows(); track row.label) {
              <div class="flex items-center gap-3">
                <span class="w-44 text-xs text-slate-500">{{ row.label }}</span>
                <div class="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
                  <div class="h-full rounded-full bg-teal-600" [style.width.%]="row.percent"></div>
                </div>
                <span class="w-10 text-right text-xs font-semibold text-slate-700">{{ row.value }}</span>
              </div>
            }
          </div>
        </div>
        <div class="mf-card p-5">
          <h2 class="text-sm font-semibold text-slate-800">Your roles</h2>
          <div class="mt-3 flex flex-wrap gap-1.5">
            @for (role of auth.roles(); track role) {
              <span class="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-medium text-slate-600">{{ role }}</span>
            }
          </div>
          <h2 class="mt-5 text-sm font-semibold text-slate-800">Modules enabled</h2>
          <div class="mt-3 flex flex-wrap gap-1.5">
            @for (module of auth.session()?.modules ?? []; track module) {
              <span class="rounded-full bg-teal-50 px-2.5 py-1 text-[11px] font-medium text-teal-700">{{ module }}</span>
            }
          </div>
        </div>
      </div>
    } @else {
      <div class="mf-card p-10 text-center text-sm text-slate-400">Loading dashboard...</div>
    }
  `,
})
export class DashboardPage {
  readonly auth = inject(AuthService);
  private readonly api = inject(ApiService);
  readonly metrics = signal<Record<string, number | string> | null>(null);
  readonly inr = inr;

  constructor() {
    this.api.get<Record<string, number | string>>('/reports/dashboard').subscribe((data) => this.metrics.set(data));
  }

  operationalRows(): { label: string; value: number; percent: number }[] {
    const m = this.metrics();
    if (!m) return [];
    const rows = [
      { label: 'Beds occupied', value: Number(m['beds_occupied']), max: Math.max(Number(m['beds_total']), 1) },
      { label: 'Waiting patients', value: Number(m['patients_waiting']), max: Math.max(Number(m['appointments_today']), 1) },
      { label: 'Completed consultations', value: Number(m['completed_consultations']), max: Math.max(Number(m['appointments_today']), 1) },
      { label: 'Pending lab orders', value: Number(m['pending_lab_orders']), max: Math.max(Number(m['pending_lab_orders']) + 5, 1) },
    ];
    return rows.map((row) => ({ label: row.label, value: row.value, percent: Math.min(100, Math.round((row.value / row.max) * 100)) }));
  }
}
