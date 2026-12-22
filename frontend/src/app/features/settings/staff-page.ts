import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';

import { ApiService } from '../../core/api.service';
import { Department, Doctor, Page, Role } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { formatDate, inr, todayIso } from '../../shared/format';
import { EmptyState, PageHeader, Spinner, StatusBadge, Tabs } from '../../shared/ui';

interface StaffRow {
  id: string; user_id: string; membership_id?: string | null; full_name: string; email: string;
  phone?: string | null; designation?: string | null; department_id?: string | null;
  employee_code?: string | null; employment_status: string; roles: string[];
  temporary_password?: string | null;
}
interface Schedule { id: string; doctor_id: string; branch_id: string; weekday: number; start_time: string; end_time: string; slot_duration_minutes: number; }

@Component({
  selector: 'app-staff-page',
  imports: [ReactiveFormsModule, MatIconModule, PageHeader, StatusBadge, EmptyState, Spinner, Tabs],
  template: `
    <ui-page-header title="Doctors & Staff" subtitle="Clinician profiles, team accounts, departments and consulting schedules." />
    <div class="mf-card overflow-hidden">
      <div class="px-3 pt-2"><ui-tabs [tabs]="tabs" [active]="tab()" (tabChange)="tab.set($event)" /></div>
      <div class="p-4">
        @switch (tab()) {
          @case ('doctors') {
            <div class="grid gap-4 xl:grid-cols-3">
              <div class="xl:col-span-2">
                @if (loading()) { <ui-spinner /> } @else {
                  <table class="mf-table">
                    <thead><tr><th>Doctor</th><th>Specialty</th><th>Department</th><th>Fee</th><th>Status</th></tr></thead>
                    <tbody>
                      @for (doctor of doctors(); track doctor.id) {
                        <tr><td><p class="font-medium">{{ doctor.full_name }}</p><p class="text-[11px] text-slate-400">{{ doctor.email }}</p></td><td>{{ doctor.specialty || '-' }}</td><td>{{ doctor.department_name || '-' }}</td><td>{{ inr(doctor.consultation_fee) }}</td><td><ui-status-badge [status]="doctor.is_active ? 'active' : 'inactive'" /></td></tr>
                      } @empty {
                        <tr><td colspan="5" class="py-8 text-center text-xs text-slate-400">No doctors yet.</td></tr>
                      }
                    </tbody>
                  </table>
                }
              </div>
              <form class="h-fit rounded-xl border border-slate-200 p-3" [formGroup]="doctorForm" (ngSubmit)="addDoctor()">
                <p class="mb-2 text-sm font-semibold">Add doctor</p>
                <input class="mf-input mb-2" placeholder="Full name" formControlName="full_name" />
                <input class="mf-input mb-2" placeholder="Email" formControlName="email" />
                <input class="mf-input mb-2" placeholder="Phone" formControlName="phone" />
                <input class="mf-input mb-2" placeholder="Specialty" formControlName="specialty" />
                <input class="mf-input mb-2" placeholder="Qualifications" formControlName="qualifications" />
                <input class="mf-input mb-2" placeholder="Registration number" formControlName="registration_number" />
                <input class="mf-input mb-2" type="number" min="0" placeholder="Consultation fee" formControlName="consultation_fee" />
                <select class="mf-input mb-2" formControlName="department_id"><option value="">Department (optional)</option>@for (dept of departments(); track dept.id) { <option [value]="dept.id">{{ dept.name }}</option> }</select>
                <input class="mf-input mb-2" type="password" placeholder="Password (optional, auto-generated)" formControlName="password" />
                <button type="submit" class="mf-btn-primary w-full" [disabled]="doctorForm.invalid || saving()">Create doctor</button>
              </form>
            </div>
          }

          @case ('staff') {
            <div class="grid gap-4 xl:grid-cols-3">
              <div class="xl:col-span-2">
                <table class="mf-table">
                  <thead><tr><th>Member</th><th>Designation</th><th>Roles</th><th>Status</th></tr></thead>
                  <tbody>
                    @for (staff of staffRows(); track staff.id) {
                      <tr><td><p class="font-medium">{{ staff.full_name }}</p><p class="text-[11px] text-slate-400">{{ staff.email }}</p></td><td>{{ staff.designation || '-' }}</td><td class="text-xs">{{ staff.roles.join(', ') }}</td><td><ui-status-badge [status]="staff.employment_status" /></td></tr>
                    } @empty {
                      <tr><td colspan="4" class="py-8 text-center text-xs text-slate-400">No staff profiles yet.</td></tr>
                    }
                  </tbody>
                </table>
              </div>
              <form class="h-fit rounded-xl border border-slate-200 p-3" [formGroup]="staffForm" (ngSubmit)="addStaff()">
                <p class="mb-2 text-sm font-semibold">Add staff</p>
                <input class="mf-input mb-2" placeholder="Full name" formControlName="full_name" />
                <input class="mf-input mb-2" placeholder="Email" formControlName="email" />
                <select class="mf-input mb-2" formControlName="role_name">@for (role of roles(); track role.id) { <option [value]="role.name">{{ role.name }}</option> }</select>
                <input class="mf-input mb-2" placeholder="Designation" formControlName="designation" />
                <input class="mf-input mb-2" placeholder="Employee code" formControlName="employee_code" />
                <input class="mf-input mb-2" type="password" placeholder="Password (optional)" formControlName="password" />
                <button type="submit" class="mf-btn-primary w-full" [disabled]="staffForm.invalid || saving()">Create staff</button>
              </form>
            </div>
          }

          @case ('departments') {
            <div class="grid gap-4 md:grid-cols-2">
              <div>
                @for (dept of departments(); track dept.id) {
                  <div class="mb-1 rounded-lg border border-slate-200 px-3 py-2"><p class="text-sm font-medium">{{ dept.name }}</p><p class="text-[11px] text-slate-400">{{ dept.description || 'No description' }}</p></div>
                } @empty { <p class="text-xs text-slate-400">No departments.</p> }
              </div>
              <form class="h-fit rounded-xl border border-slate-200 p-3" [formGroup]="deptForm" (ngSubmit)="addDepartment()">
                <p class="mb-2 text-sm font-semibold">Add department</p>
                <input class="mf-input mb-2" placeholder="Name" formControlName="name" />
                <input class="mf-input mb-2" placeholder="Description" formControlName="description" />
                <button type="submit" class="mf-btn-secondary w-full" [disabled]="deptForm.invalid">Create department</button>
              </form>
            </div>
          }

          @case ('schedules') {
            <div class="grid gap-4 xl:grid-cols-3">
              <div class="xl:col-span-2">
                <select class="mf-input mb-3 w-72" [value]="scheduleDoctorId()" (change)="scheduleDoctorId.set($any($event.target).value); loadSchedules()">
                  <option value="">Select doctor</option>
                  @for (doctor of doctors(); track doctor.id) { <option [value]="doctor.id">{{ doctor.full_name }}</option> }
                </select>
                @for (schedule of schedules(); track schedule.id) {
                  <div class="mb-1 flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-xs">
                    <span class="font-medium">{{ weekdays[schedule.weekday] }}</span>
                    <span>{{ schedule.start_time.slice(0,5) }} – {{ schedule.end_time.slice(0,5) }} · {{ schedule.slot_duration_minutes }} min slots</span>
                  </div>
                } @empty { <p class="text-xs text-slate-400">No schedules for this doctor.</p> }
              </div>
              <form class="h-fit rounded-xl border border-slate-200 p-3" [formGroup]="scheduleForm" (ngSubmit)="addSchedule()">
                <p class="mb-2 text-sm font-semibold">Add schedule</p>
                <select class="mf-input mb-2" formControlName="branch_id">@for (branch of branches(); track branch.id) { <option [value]="branch.id">{{ branch.name }}</option> }</select>
                <select class="mf-input mb-2" formControlName="weekday">@for (day of weekdays; track day; let i = $index) { <option [value]="i">{{ day }}</option> }</select>
                <div class="mb-2 grid grid-cols-2 gap-2"><input class="mf-input" type="time" formControlName="start_time" /><input class="mf-input" type="time" formControlName="end_time" /></div>
                <input class="mf-input mb-2" type="number" min="5" max="180" placeholder="Slot minutes" formControlName="slot_duration_minutes" />
                <button type="submit" class="mf-btn-secondary w-full" [disabled]="!scheduleDoctorId() || scheduleForm.invalid">Add schedule</button>
              </form>
            </div>
          }
        }
      </div>
    </div>
  `,
})
export class StaffPage {
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  private readonly fb = inject(FormBuilder);

  readonly tabs = [
    { key: 'doctors', label: 'Doctors' }, { key: 'staff', label: 'Staff' },
    { key: 'departments', label: 'Departments' }, { key: 'schedules', label: 'Schedules' },
  ];
  readonly tab = signal('doctors');
  readonly doctors = signal<Doctor[]>([]);
  readonly staffRows = signal<StaffRow[]>([]);
  readonly departments = signal<Department[]>([]);
  readonly roles = signal<Role[]>([]);
  readonly branches = signal<{ id: string; name: string }[]>([]);
  readonly schedules = signal<Schedule[]>([]);
  readonly scheduleDoctorId = signal<string | null>(null);
  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
  readonly formatDate = formatDate;
  readonly inr = inr;

  readonly doctorForm = this.fb.nonNullable.group({
    full_name: ['', Validators.required], email: ['', [Validators.required, Validators.email]], phone: [''],
    specialty: [''], qualifications: [''], registration_number: [''], consultation_fee: [0],
    department_id: [''], password: [''],
  });
  readonly staffForm = this.fb.nonNullable.group({
    full_name: ['', Validators.required], email: ['', [Validators.required, Validators.email]],
    role_name: ['Receptionist'], designation: [''], employee_code: [''], password: [''],
  });
  readonly deptForm = this.fb.nonNullable.group({ name: ['', Validators.required], description: [''] });
  readonly scheduleForm = this.fb.nonNullable.group({
    branch_id: ['', Validators.required], weekday: [0], start_time: ['09:00', Validators.required],
    end_time: ['17:00', Validators.required], slot_duration_minutes: [15, [Validators.required, Validators.min(5)]],
  });

  constructor() {
    this.loadDoctors();
    this.loadStaff();
    this.api.get<Department[]>('/departments').subscribe((departments) => this.departments.set(departments));
    this.api.get<Role[]>('/roles').subscribe((roles) => this.roles.set(roles));
    this.api.get<{ id: string; name: string }[]>('/organizations/current/branches').subscribe((branches) => {
      this.branches.set(branches);
      if (branches.length) this.scheduleForm.patchValue({ branch_id: branches[0].id });
    });
  }

  loadDoctors(): void {
    this.loading.set(true);
    this.api.get<Page<Doctor>>('/doctors', { size: 100 }).subscribe({
      next: (page) => { this.doctors.set(page.items); this.loading.set(false); },
      error: () => this.loading.set(false),
    });
  }

  loadStaff(): void {
    this.api.get<Page<StaffRow>>('/staff', { size: 100 }).subscribe({
      next: (page) => this.staffRows.set(page.items),
      error: () => this.staffRows.set([]),
    });
  }

  loadSchedules(): void {
    const id = this.scheduleDoctorId();
    if (!id) { this.schedules.set([]); return; }
    this.api.get<Schedule[]>(`/doctors/${id}/schedules`).subscribe((schedules) => this.schedules.set(schedules));
  }

  addDoctor(): void {
    if (this.doctorForm.invalid) return;
    this.saving.set(true);
    const raw = this.doctorForm.getRawValue();
    const payload = { ...raw, department_id: raw.department_id || null, password: raw.password || null, phone: raw.phone || null };
    this.api.post<Doctor>('/doctors', payload).subscribe({
      next: (doctor) => {
        this.saving.set(false);
        this.doctorForm.reset({ consultation_fee: 0 });
        this.toast.success(`Doctor created${doctor.temporary_password ? ' · temporary password: ' + doctor.temporary_password : ''}`);
        this.loadDoctors();
      },
      error: () => this.saving.set(false),
    });
  }

  addStaff(): void {
    if (this.staffForm.invalid) return;
    this.saving.set(true);
    const raw = this.staffForm.getRawValue();
    this.api.post<StaffRow>('/staff', { ...raw, password: raw.password || null }).subscribe({
      next: (staff) => {
        this.saving.set(false);
        this.staffForm.reset({ role_name: 'Receptionist' });
        this.toast.success(`Staff created${staff.temporary_password ? ' · temporary password: ' + staff.temporary_password : ''}`);
        this.loadStaff();
      },
      error: () => this.saving.set(false),
    });
  }

  addDepartment(): void {
    if (this.deptForm.invalid) return;
    this.api.post<Department>('/departments', this.deptForm.getRawValue()).subscribe((department) => {
      this.departments.set([...this.departments(), department]);
      this.deptForm.reset();
      this.toast.success('Department created');
    });
  }

  addSchedule(): void {
    const doctorId = this.scheduleDoctorId();
    if (!doctorId || this.scheduleForm.invalid) return;
    this.api.post(`/doctors/${doctorId}/schedules`, this.scheduleForm.getRawValue()).subscribe(() => {
      this.toast.success('Schedule added');
      this.loadSchedules();
    });
  }
}
