import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';
import { Router } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { AuditLog, Page } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { formatDateTime, inr } from '../../shared/format';
import { PageHeader, Pager, Spinner, StatusBadge } from '../../shared/ui';

interface OrgRow {
  id: string; name: string; slug: string; organization_type: string; email: string; status: string;
  created_at: string; branch_count: number; user_count: number; patient_count: number;
  plan_name?: string | null; subscription_status?: string | null;
}
interface Plan { id: string; name: string; description?: string | null; price_monthly: string; modules_json?: string[] | null; is_active: boolean; }
interface PlatformStats { organizations: number; active_organizations: number; suspended_organizations: number; hospitals: number; clinics: number; nursing_homes: number; users: number; patients: number; appointments: number; active_admissions: number; }

@Component({
  selector: 'app-super-admin',
  imports: [ReactiveFormsModule, MatIconModule, PageHeader, StatusBadge, Spinner, Pager],
  template: `
    <div class="min-h-screen bg-slate-50">
      <header class="border-b border-slate-200 bg-slate-950 text-white">
        <div class="mx-auto flex h-16 max-w-7xl items-center justify-between px-4">
          <div class="flex items-center gap-2.5">
            <div class="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-500/20 text-teal-300"><mat-icon>shield_person</mat-icon></div>
            <div><p class="text-sm font-extrabold">MediFlow Platform</p><p class="text-[10px] uppercase tracking-widest text-slate-400">Super admin console</p></div>
          </div>
          <div class="flex items-center gap-3 text-sm">
            <span class="hidden text-slate-300 sm:block">{{ auth.user()?.full_name }}</span>
            <button type="button" class="rounded-lg border border-slate-700 px-2.5 py-1.5 text-xs hover:bg-slate-800" (click)="logout()">Sign out</button>
          </div>
        </div>
      </header>

      <main class="mx-auto max-w-7xl px-4 py-6">
        @if (loading()) {
          <ui-spinner />
        } @else {
          <div class="grid grid-cols-2 gap-3 md:grid-cols-5">
            <div class="mf-card p-3"><p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Organizations</p><p class="mt-1 text-xl font-bold">{{ stats()?.organizations }}</p></div>
            <div class="mf-card p-3"><p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Active</p><p class="mt-1 text-xl font-bold text-emerald-700">{{ stats()?.active_organizations }}</p></div>
            <div class="mf-card p-3"><p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Suspended</p><p class="mt-1 text-xl font-bold text-rose-600">{{ stats()?.suspended_organizations }}</p></div>
            <div class="mf-card p-3"><p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Patients</p><p class="mt-1 text-xl font-bold">{{ stats()?.patients }}</p></div>
            <div class="mf-card p-3"><p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Appointments</p><p class="mt-1 text-xl font-bold">{{ stats()?.appointments }}</p></div>
          </div>

          <div class="mt-5 grid gap-4 xl:grid-cols-3">
            <div class="mf-card overflow-hidden xl:col-span-2">
              <div class="flex flex-wrap items-center gap-2 border-b border-slate-100 p-3">
                <p class="text-sm font-semibold">Organizations</p>
                <input class="mf-input ml-auto w-52" placeholder="Search name or slug..." [value]="query()" (input)="query.set($any($event.target).value)" (keyup.enter)="loadOrganizations(1)" />
                <button type="button" class="mf-btn-secondary" (click)="loadOrganizations(1)">Search</button>
              </div>
              <div class="overflow-x-auto">
                <table class="mf-table">
                  <thead><tr><th>Organization</th><th>Type</th><th>Users</th><th>Patients</th><th>Plan</th><th>Status</th><th></th></tr></thead>
                  <tbody>
                    @for (org of organizations(); track org.id) {
                      <tr>
                        <td><p class="font-medium">{{ org.name }}</p><p class="text-[11px] text-slate-400">{{ org.slug }} · {{ org.email }}</p></td>
                        <td class="capitalize text-xs">{{ org.organization_type.replaceAll('_', ' ') }}</td>
                        <td>{{ org.user_count }}</td>
                        <td>{{ org.patient_count }}</td>
                        <td class="text-xs">{{ org.plan_name || '-' }}<p class="text-[10px] text-slate-400">{{ org.subscription_status || '' }}</p></td>
                        <td><ui-status-badge [status]="org.status" /></td>
                        <td class="text-right">
                          @if (org.status === 'active') {
                            <button type="button" class="text-[11px] font-semibold text-rose-600" (click)="setStatus(org, 'suspended')">Suspend</button>
                          } @else {
                            <button type="button" class="text-[11px] font-semibold text-emerald-700" (click)="setStatus(org, 'active')">Activate</button>
                          }
                        </td>
                      </tr>
                    }
                  </tbody>
                </table>
              </div>
              <ui-pager [page]="orgPage()" [pages]="orgPages()" [total]="orgTotal()" (pageChange)="loadOrganizations($event)" />
            </div>

            <div class="space-y-4">
              <div class="mf-card p-4">
                <p class="mb-2 text-sm font-semibold">Subscription plans</p>
                <form class="mb-3 space-y-2" [formGroup]="planForm" (ngSubmit)="createPlan()">
                  <input class="mf-input" placeholder="Plan name" formControlName="name" />
                  <input class="mf-input" type="number" min="0" placeholder="Monthly price" formControlName="price_monthly" />
                  <input class="mf-input" placeholder="Description" formControlName="description" />
                  <button type="submit" class="mf-btn-secondary w-full" [disabled]="planForm.invalid">Create plan</button>
                </form>
                @for (plan of plans(); track plan.id) {
                  <div class="flex items-center justify-between border-b border-slate-100 py-1.5 text-xs"><span class="font-medium">{{ plan.name }}</span><span>{{ inr(plan.price_monthly) }}/mo</span></div>
                }
              </div>

              <div class="mf-card p-4">
                <p class="mb-2 text-sm font-semibold">Platform audit trail</p>
                @for (log of auditLogs(); track log.id) {
                  <div class="border-b border-slate-100 py-1.5">
                    <p class="text-xs font-medium text-slate-700">{{ log.action }}</p>
                    <p class="text-[10px] text-slate-400">{{ formatDateTime(log.created_at) }} · {{ log.ip_address || 'unknown ip' }}</p>
                  </div>
                } @empty { <p class="text-xs text-slate-400">No platform actions yet.</p> }
              </div>
            </div>
          </div>
        }
      </main>
    </div>
  `,
})
export class SuperAdminPage {
  readonly auth = inject(AuthService);
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  private readonly router = inject(Router);
  private readonly fb = inject(FormBuilder);

  readonly stats = signal<PlatformStats | null>(null);
  readonly organizations = signal<OrgRow[]>([]);
  readonly plans = signal<Plan[]>([]);
  readonly auditLogs = signal<AuditLog[]>([]);
  readonly loading = signal(true);
  readonly query = signal('');
  readonly orgPage = signal(1);
  readonly orgPages = signal(1);
  readonly orgTotal = signal(0);
  readonly formatDateTime = formatDateTime;
  readonly inr = inr;

  readonly planForm = this.fb.nonNullable.group({
    name: ['', Validators.required], price_monthly: [0, [Validators.required, Validators.min(0)]], description: [''],
  });

  constructor() {
    this.loadOrganizations(1);
    this.api.get<PlatformStats>('/super-admin/stats').subscribe((stats) => this.stats.set(stats));
    this.api.get<Plan[]>('/super-admin/plans').subscribe((plans) => this.plans.set(plans));
    this.api.get<Page<AuditLog>>('/super-admin/audit-logs', { size: 10 }).subscribe((page) => this.auditLogs.set(page.items));
    this.loading.set(false);
  }

  loadOrganizations(page: number): void {
    this.api.get<Page<OrgRow>>('/super-admin/organizations', { page, size: 10, q: this.query() || undefined }).subscribe((result) => {
      this.organizations.set(result.items);
      this.orgPage.set(result.page); this.orgPages.set(result.pages); this.orgTotal.set(result.total);
    });
  }

  setStatus(org: OrgRow, status: string): void {
    this.api.patch(`/super-admin/organizations/${org.id}/status`, { status, reason: 'Platform administration' }).subscribe(() => {
      this.toast.success(`${org.name} ${status === 'active' ? 'activated' : 'suspended'}`);
      this.loadOrganizations(this.orgPage());
      this.api.get<PlatformStats>('/super-admin/stats').subscribe((stats) => this.stats.set(stats));
    });
  }

  createPlan(): void {
    if (this.planForm.invalid) return;
    this.api.post<Plan>('/super-admin/plans', this.planForm.getRawValue()).subscribe((plan) => {
      this.plans.set([...this.plans(), plan]);
      this.planForm.reset({ price_monthly: 0 });
      this.toast.success('Plan created');
    });
  }

  logout(): void {
    this.auth.logout();
    this.router.navigate(['/login']);
  }
}
