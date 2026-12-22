import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';

import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { Branch, Member, Organization, Role } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { PageHeader, Spinner, StatusBadge, Tabs } from '../../shared/ui';

interface Permission { key: string; description?: string | null; }
interface ModuleRow { module_key: string; is_enabled: boolean; }

@Component({
  selector: 'app-settings',
  imports: [ReactiveFormsModule, MatIconModule, PageHeader, StatusBadge, Spinner, Tabs],
  template: `
    <ui-page-header title="Settings" subtitle="Organization configuration, branches, modules, team and roles." />
    <div class="mf-card overflow-hidden">
      <div class="px-3 pt-2"><ui-tabs [tabs]="visibleTabs()" [active]="tab()" (tabChange)="tab.set($event)" /></div>

      <div class="p-4">
        @switch (tab()) {
          @case ('organization') {
            @if (loading()) { <ui-spinner /> } @else if (organization()) {
              <form class="grid max-w-3xl gap-3 md:grid-cols-2" [formGroup]="orgForm" (ngSubmit)="saveOrganization()">
                <div><label class="mf-label">Name</label><input class="mf-input" formControlName="name" /></div>
                <div><label class="mf-label">Registration number</label><input class="mf-input" formControlName="registration_number" /></div>
                <div><label class="mf-label">Email</label><input class="mf-input" formControlName="email" /></div>
                <div><label class="mf-label">Phone</label><input class="mf-input" formControlName="phone" /></div>
                <div class="md:col-span-2"><label class="mf-label">Address</label><input class="mf-input" formControlName="address" /></div>
                <div><label class="mf-label">Timezone</label><input class="mf-input" formControlName="timezone" /></div>
                <div><label class="mf-label">Currency</label><input class="mf-input" formControlName="currency" /></div>
                <div class="md:col-span-2 flex justify-end"><button type="submit" class="mf-btn-primary">Save organization</button></div>
              </form>
            }
          }

          @case ('branches') {
            <div class="grid gap-4 lg:grid-cols-2">
              <div>
                @for (branch of branches(); track branch.id) {
                  <div class="mb-2 flex items-center justify-between rounded-xl border border-slate-200 p-3">
                    <div><p class="text-sm font-medium">{{ branch.name }}</p><p class="text-[11px] text-slate-400">{{ branch.branch_code }} · {{ branch.phone || 'no phone' }}</p></div>
                    <ui-status-badge [status]="branch.is_active ? 'active' : 'inactive'" />
                  </div>
                }
              </div>
              <form class="h-fit rounded-xl border border-slate-200 p-3" [formGroup]="branchForm" (ngSubmit)="addBranch()">
                <p class="mb-2 text-sm font-semibold">Add branch</p>
                <input class="mf-input mb-2" placeholder="Branch name" formControlName="name" />
                <input class="mf-input mb-2" placeholder="Branch code" formControlName="branch_code" />
                <input class="mf-input mb-2" placeholder="Phone" formControlName="phone" />
                <input class="mf-input mb-2" placeholder="Address" formControlName="address" />
                <button type="submit" class="mf-btn-secondary w-full" [disabled]="branchForm.invalid">Create branch</button>
              </form>
            </div>
          }

          @case ('modules') {
            <p class="mb-3 text-xs text-slate-500">Enable only the modules your organization uses. Clinic workspaces can stay lean; hospitals can enable IPD, wards, nursing and discharge.</p>
            <div class="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
              @for (module of moduleCatalog; track module.key) {
                <label class="flex cursor-pointer items-center justify-between rounded-xl border border-slate-200 px-3 py-2">
                  <span class="text-sm text-slate-700">{{ module.label }}</span>
                  <input type="checkbox" class="h-4 w-4 accent-teal-600" [checked]="moduleState().get(module.key) ?? false" (change)="toggleModule(module.key, $any($event.target).checked)" />
                </label>
              }
            </div>
            <div class="mt-3 flex justify-end"><button type="button" class="mf-btn-primary" (click)="saveModules()">Save modules</button></div>
          }

          @case ('team') {
            <div class="grid gap-4 xl:grid-cols-3">
              <div class="xl:col-span-2">
                <table class="mf-table">
                  <thead><tr><th>Member</th><th>Roles</th><th>Status</th><th></th></tr></thead>
                  <tbody>
                    @for (member of members(); track member.membership_id) {
                      <tr>
                        <td><p class="font-medium">{{ member.full_name }}</p><p class="text-[11px] text-slate-400">{{ member.email }}</p></td>
                        <td class="text-xs">{{ member.roles.join(', ') }}</td>
                        <td><ui-status-badge [status]="member.is_active ? 'active' : 'inactive'" /></td>
                        <td class="text-right"><button type="button" class="text-[11px] font-semibold" [class]="member.is_active ? 'text-rose-600' : 'text-emerald-700'" (click)="toggleMember(member)">{{ member.is_active ? 'Deactivate' : 'Activate' }}</button></td>
                      </tr>
                    }
                  </tbody>
                </table>

                <p class="mb-2 mt-5 text-sm font-semibold">Roles</p>
                @for (role of roles(); track role.id) {
                  <div class="mb-1 rounded-lg border border-slate-200 px-3 py-2">
                    <div class="flex justify-between"><span class="text-xs font-semibold">{{ role.name }}</span><span class="text-[10px] text-slate-400">{{ role.member_count }} member(s) · {{ role.permissions.length }} permissions</span></div>
                  </div>
                }
              </div>

              <div class="space-y-4">
                <form class="rounded-xl border border-slate-200 p-3" [formGroup]="memberForm" (ngSubmit)="addMember()">
                  <p class="mb-2 text-sm font-semibold">Invite team member</p>
                  <input class="mf-input mb-2" placeholder="Full name" formControlName="full_name" />
                  <input class="mf-input mb-2" placeholder="Email" formControlName="email" />
                  <select class="mf-input mb-2" formControlName="role_name">@for (role of roles(); track role.id) { <option [value]="role.name">{{ role.name }}</option> }</select>
                  <input class="mf-input mb-2" placeholder="Temporary password (optional)" formControlName="password" />
                  <button type="submit" class="mf-btn-secondary w-full" [disabled]="memberForm.invalid">Create member</button>
                </form>

                <form class="rounded-xl border border-slate-200 p-3" [formGroup]="roleForm" (ngSubmit)="addRole()">
                  <p class="mb-2 text-sm font-semibold">Create custom role</p>
                  <input class="mf-input mb-2" placeholder="Role name" formControlName="name" />
                  <div class="mb-2 max-h-48 overflow-y-auto rounded-lg border border-slate-100 p-2">
                    @for (permission of permissions(); track permission.key) {
                      <label class="flex items-center gap-2 py-0.5 text-[11px] text-slate-600"><input type="checkbox" class="accent-teal-600" [checked]="rolePermissions().includes(permission.key)" (change)="togglePermission(permission.key, $any($event.target).checked)" /> {{ permission.key }}</label>
                    }
                  </div>
                  <button type="submit" class="mf-btn-secondary w-full" [disabled]="roleForm.invalid">Create role</button>
                </form>
              </div>
            </div>
          }
        }
      </div>
    </div>
  `,
})
export class SettingsPage {
  readonly auth = inject(AuthService);
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  private readonly fb = inject(FormBuilder);

  readonly tab = signal('organization');
  readonly organization = signal<Organization | null>(null);
  readonly branches = signal<Branch[]>([]);
  readonly members = signal<Member[]>([]);
  readonly roles = signal<Role[]>([]);
  readonly permissions = signal<Permission[]>([]);
  readonly rolePermissions = signal<string[]>([]);
  readonly moduleState = signal<Map<string, boolean>>(new Map());
  readonly loading = signal(true);

  readonly moduleCatalog = [
    { key: 'dashboard', label: 'Dashboard' }, { key: 'patients', label: 'Patients' },
    { key: 'appointments', label: 'Appointments' }, { key: 'opd', label: 'OPD queue' },
    { key: 'consultations', label: 'Consultations / EMR' }, { key: 'prescriptions', label: 'Prescriptions' },
    { key: 'billing', label: 'Billing' }, { key: 'pharmacy', label: 'Pharmacy' },
    { key: 'laboratory', label: 'Laboratory' }, { key: 'ipd', label: 'IPD / admissions' },
    { key: 'wards', label: 'Wards' }, { key: 'beds', label: 'Beds' }, { key: 'nursing', label: 'Nursing' },
    { key: 'discharge', label: 'Discharge' }, { key: 'patient_portal', label: 'Patient portal' },
    { key: 'reports', label: 'Reports' }, { key: 'audit', label: 'Audit logs' }, { key: 'settings', label: 'Settings' },
  ];

  readonly visibleTabs = () => {
    const tabs = [{ key: 'organization', label: 'Organization' }, { key: 'branches', label: 'Branches' }, { key: 'modules', label: 'Modules' }];
    if (this.auth.can('staff.manage')) tabs.push({ key: 'team', label: 'Team & roles' });
    return tabs;
  };

  readonly orgForm = this.fb.nonNullable.group({
    name: [''], registration_number: [''], email: [''], phone: [''], address: [''], timezone: ['Asia/Kolkata'], currency: ['INR'],
  });
  readonly branchForm = this.fb.nonNullable.group({
    name: ['', Validators.required], branch_code: ['', Validators.required], phone: [''], address: [''],
  });
  readonly memberForm = this.fb.nonNullable.group({
    full_name: ['', Validators.required], email: ['', [Validators.required, Validators.email]],
    role_name: ['Receptionist'], password: [''],
  });
  readonly roleForm = this.fb.nonNullable.group({ name: ['', Validators.required] });

  constructor() {
    this.api.get<Organization & { branches: Branch[]; modules: ModuleRow[] }>('/organizations/current').subscribe((org) => {
      this.organization.set(org);
      this.branches.set(org.branches);
      const state = new Map<string, boolean>();
      for (const module of this.moduleCatalog) state.set(module.key, org.modules.some((m) => m.module_key === module.key && m.is_enabled));
      this.moduleState.set(state);
      this.orgForm.patchValue({
        name: org.name, registration_number: org.registration_number ?? '', email: org.email,
        phone: org.phone ?? '', address: org.address ?? '', timezone: org.timezone, currency: org.currency,
      });
      this.loading.set(false);
    });
    if (this.auth.can('staff.manage')) {
      this.loadTeam();
      this.api.get<Permission[]>('/permissions').subscribe((permissions) => this.permissions.set(permissions));
    }
  }

  private loadTeam(): void {
    this.api.get<Member[]>('/users').subscribe((members) => this.members.set(members));
    this.api.get<Role[]>('/roles').subscribe((roles) => this.roles.set(roles));
  }

  saveOrganization(): void {
    this.api.patch('/organizations/current', this.orgForm.getRawValue()).subscribe(() => this.toast.success('Organization updated'));
  }

  addBranch(): void {
    if (this.branchForm.invalid) return;
    this.api.post<Branch>('/organizations/current/branches', this.branchForm.getRawValue()).subscribe((branch) => {
      this.branches.set([...this.branches(), branch]);
      this.branchForm.reset();
      this.toast.success('Branch created');
    });
  }

  toggleModule(key: string, enabled: boolean): void {
    const next = new Map(this.moduleState());
    next.set(key, enabled);
    this.moduleState.set(next);
  }

  saveModules(): void {
    const payload = [...this.moduleState().entries()].map(([module_key, is_enabled]) => ({ module_key, is_enabled, configuration_json: {} }));
    this.api.patch('/organizations/current/modules', payload).subscribe(() => this.toast.success('Modules updated; re-login to refresh navigation'));
  }

  toggleMember(member: Member): void {
    this.api.patch(`/users/${member.membership_id}`, { is_active: !member.is_active }).subscribe(() => {
      this.toast.success('Membership updated');
      this.loadTeam();
    });
  }

  addMember(): void {
    if (this.memberForm.invalid) return;
    const raw = this.memberForm.getRawValue();
    this.api.post<Member>('/users', {
      full_name: raw.full_name, email: raw.email, role_names: [raw.role_name],
      password: raw.password || undefined,
    }).subscribe((member) => {
      this.memberForm.reset({ role_name: 'Receptionist' });
      this.toast.success(`Member created${member.temporary_password ? ' · temporary password: ' + member.temporary_password : ''}`);
      this.loadTeam();
    });
  }

  togglePermission(key: string, checked: boolean): void {
    const current = this.rolePermissions();
    this.rolePermissions.set(checked ? [...current, key] : current.filter((item) => item !== key));
  }

  addRole(): void {
    if (this.roleForm.invalid) return;
    this.api.post<Role>('/roles', { name: this.roleForm.value.name, permissions: this.rolePermissions() }).subscribe(() => {
      this.roleForm.reset();
      this.rolePermissions.set([]);
      this.toast.success('Role created');
      this.loadTeam();
    });
  }
}
