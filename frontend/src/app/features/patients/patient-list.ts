import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';
import { RouterLink } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { Page, Patient } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { formatDate, todayIso } from '../../shared/format';
import { EmptyState, PageHeader, Pager, Spinner, StatusBadge } from '../../shared/ui';

@Component({
  selector: 'app-patient-list',
  imports: [ReactiveFormsModule, RouterLink, MatIconModule, PageHeader, StatusBadge, EmptyState, Spinner, Pager],
  template: `
    <ui-page-header title="Patients" subtitle="Search the registry, register new patients and open their full record.">
      <button type="button" class="mf-btn-primary" (click)="showForm.set(!showForm())">
        <mat-icon class="text-[18px]">{{ showForm() ? 'close' : 'person_add' }}</mat-icon>
        {{ showForm() ? 'Close form' : 'Register patient' }}
      </button>
    </ui-page-header>

    @if (showForm()) {
      <form class="mf-card mb-4 grid gap-3 p-4 md:grid-cols-3" [formGroup]="form" (ngSubmit)="create()">
        <div class="md:col-span-3 flex items-center justify-between">
          <p class="text-sm font-semibold text-slate-800">New patient</p>
          <p class="text-[11px] text-slate-400">A unique patient number is generated per organization.</p>
        </div>
        <div><label class="mf-label">First name</label><input class="mf-input" formControlName="first_name" /></div>
        <div><label class="mf-label">Last name</label><input class="mf-input" formControlName="last_name" /></div>
        <div><label class="mf-label">Phone</label><input class="mf-input" formControlName="phone" placeholder="+91..." /></div>
        <div><label class="mf-label">Date of birth</label><input class="mf-input" type="date" [max]="today" formControlName="date_of_birth" /></div>
        <div>
          <label class="mf-label">Gender</label>
          <select class="mf-input" formControlName="gender">
            <option value="">Select</option><option value="male">Male</option><option value="female">Female</option><option value="other">Other</option>
          </select>
        </div>
        <div>
          <label class="mf-label">Blood group</label>
          <select class="mf-input" formControlName="blood_group">
            <option value="">Select</option>
            @for (bg of ['A+','A-','B+','B-','AB+','AB-','O+','O-']; track bg) { <option [value]="bg">{{ bg }}</option> }
          </select>
        </div>
        <div><label class="mf-label">Email</label><input class="mf-input" type="email" formControlName="email" /></div>
        <div class="md:col-span-2"><label class="mf-label">Address</label><input class="mf-input" formControlName="address" /></div>
        <div><label class="mf-label">Emergency contact name</label><input class="mf-input" formControlName="emergency_contact_name" /></div>
        <div><label class="mf-label">Emergency contact phone</label><input class="mf-input" formControlName="emergency_contact_phone" /></div>
        <div class="md:col-span-3 flex justify-end">
          <button type="submit" class="mf-btn-primary" [disabled]="saving() || form.invalid">{{ saving() ? 'Saving...' : 'Register patient' }}</button>
        </div>
      </form>
    }

    <div class="mf-card overflow-hidden">
      <form class="flex flex-wrap items-center gap-2 border-b border-slate-100 p-3" (ngSubmit)="load(1)">
        <div class="relative min-w-52 flex-1">
          <mat-icon class="pointer-events-none absolute left-2 top-1/2 -translate-y-1/2 text-[18px] text-slate-400">search</mat-icon>
          <input class="mf-input pl-8" placeholder="Search by name, phone or patient number" [formControl]="query" />
        </div>
        <select class="mf-input w-40" [formControl]="status">
          <option value="">All statuses</option><option value="active">Active</option><option value="archived">Archived</option>
        </select>
        <button type="submit" class="mf-btn-secondary">Search</button>
      </form>

      @if (loading()) {
        <ui-spinner />
      } @else if (patients().length === 0) {
        <ui-empty-state title="No patients found" message="Try a different search, or register a new patient." icon="group" />
      } @else {
        <div class="overflow-x-auto">
          <table class="mf-table">
            <thead><tr><th>Patient</th><th>Number</th><th>Phone</th><th>Gender</th><th>Registered</th><th>Status</th><th></th></tr></thead>
            <tbody>
              @for (patient of patients(); track patient.id) {
                <tr>
                  <td>
                    <div class="flex items-center gap-2">
                      <div class="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-50 text-[11px] font-bold text-teal-700">
                        {{ patient.first_name.charAt(0) }}{{ patient.last_name.charAt(0) }}
                      </div>
                      <div>
                        <p class="font-medium text-slate-800">{{ patient.first_name }} {{ patient.last_name }}</p>
                        <p class="text-[11px] text-slate-400">{{ patient.email || 'No email' }}</p>
                      </div>
                    </div>
                  </td>
                  <td class="font-mono text-xs">{{ patient.patient_number }}</td>
                  <td>{{ patient.phone || '-' }}</td>
                  <td class="capitalize">{{ patient.gender || '-' }}</td>
                  <td>{{ formatDate(patient.registration_date) }}</td>
                  <td><ui-status-badge [status]="patient.status" /></td>
                  <td class="text-right"><a class="mf-btn-ghost px-2 py-1 text-xs" [routerLink]="['/patients', patient.id]">Open</a></td>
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
export class PatientListPage {
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  private readonly fb = inject(FormBuilder);

  readonly patients = signal<Patient[]>([]);
  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly showForm = signal(false);
  readonly page = signal(1);
  readonly pages = signal(1);
  readonly total = signal(0);
  readonly today = todayIso();
  readonly formatDate = formatDate;

  readonly query = this.fb.nonNullable.control('');
  readonly status = this.fb.nonNullable.control('');
  readonly form = this.fb.nonNullable.group({
    first_name: ['', Validators.required],
    last_name: ['', Validators.required],
    phone: [''],
    email: [''],
    date_of_birth: [''],
    gender: [''],
    blood_group: [''],
    address: [''],
    emergency_contact_name: [''],
    emergency_contact_phone: [''],
  });

  constructor() {
    this.load(1);
  }

  load(page = 1): void {
    this.loading.set(true);
    this.api
      .get<Page<Patient>>('/patients', {
        page, size: 15, q: this.query.value || undefined, status: this.status.value || undefined,
      })
      .subscribe({
        next: (result) => {
          this.patients.set(result.items);
          this.page.set(result.page);
          this.pages.set(result.pages);
          this.total.set(result.total);
          this.loading.set(false);
        },
        error: () => this.loading.set(false),
      });
  }

  create(): void {
    if (this.form.invalid) return;
    this.saving.set(true);
    const raw = this.form.getRawValue();
    const payload = Object.fromEntries(Object.entries(raw).filter(([, value]) => value !== ''));
    this.api.post<Patient>('/patients', payload).subscribe({
      next: (patient) => {
        this.saving.set(false);
        this.showForm.set(false);
        this.form.reset();
        this.toast.success(`Patient ${patient.patient_number} registered`);
        this.load(1);
      },
      error: () => this.saving.set(false),
    });
  }
}
