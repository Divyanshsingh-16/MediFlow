import { Component, computed, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';
import { Router } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { Doctor, OpdToken, Page, Patient } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { formatTime, todayIso } from '../../shared/format';
import { EmptyState, PageHeader, Spinner } from '../../shared/ui';

@Component({
  selector: 'app-opd-queue',
  imports: [ReactiveFormsModule, MatIconModule, PageHeader, EmptyState, Spinner],
  template: `
    <ui-page-header title="OPD Queue" subtitle="Generate tokens and move patients through the waiting room.">
      <input type="date" class="mf-input w-40" [value]="date()" (change)="date.set($any($event.target).value); load()" />
      <button type="button" class="mf-btn-primary" (click)="showForm.set(!showForm())">
        <mat-icon class="text-[18px]">confirmation_number</mat-icon> {{ showForm() ? 'Close' : 'New token' }}
      </button>
    </ui-page-header>

    @if (showForm()) {
      <form class="mf-card mb-4 grid gap-3 p-4 md:grid-cols-4" [formGroup]="form" (ngSubmit)="createToken()">
        <div>
          <label class="mf-label">Branch</label>
          <select class="mf-input" formControlName="branch_id">
            @for (branch of branches(); track branch.id) { <option [value]="branch.id">{{ branch.name }}</option> }
          </select>
        </div>
        <div>
          <label class="mf-label">Patient</label>
          <select class="mf-input" formControlName="patient_id">
            <option value="">Select patient</option>
            @for (patient of patients(); track patient.id) { <option [value]="patient.id">{{ patient.first_name }} {{ patient.last_name }} · {{ patient.patient_number }}</option> }
          </select>
        </div>
        <div>
          <label class="mf-label">Doctor</label>
          <select class="mf-input" formControlName="doctor_id">
            <option value="">Select doctor</option>
            @for (doctor of doctors(); track doctor.id) { <option [value]="doctor.id">{{ doctor.full_name }}</option> }
          </select>
        </div>
        <div class="flex items-end"><button type="submit" class="mf-btn-primary w-full" [disabled]="form.invalid || saving()">Generate token</button></div>
      </form>
    }

    <div class="mb-3 flex flex-wrap items-center gap-2">
      <select class="mf-input w-52" [value]="doctorFilter()" (change)="doctorFilter.set($any($event.target).value); load()">
        <option value="">All doctors</option>
        @for (doctor of doctors(); track doctor.id) { <option [value]="doctor.id">{{ doctor.full_name }}</option> }
      </select>
      <button type="button" class="mf-btn-secondary" (click)="load()"><mat-icon class="text-[18px]">refresh</mat-icon> Refresh</button>
      <span class="ml-auto text-xs text-slate-400">{{ tokens().length }} tokens today</span>
    </div>

    @if (loading()) {
      <ui-spinner />
    } @else {
      <div class="grid gap-3 lg:grid-cols-4">
        @for (column of columns; track column.key) {
          <div class="rounded-2xl border border-slate-200 bg-slate-50/60 p-2">
            <div class="mb-2 flex items-center justify-between px-1">
              <p class="text-xs font-bold uppercase tracking-wide text-slate-500">{{ column.label }}</p>
              <span class="rounded-full bg-white px-2 py-0.5 text-[11px] font-semibold text-slate-500">{{ grouped()[column.key]?.length || 0 }}</span>
            </div>
            <div class="space-y-2">
              @for (token of grouped()[column.key] ?? []; track token.id) {
                <div class="rounded-xl border border-slate-200 bg-white p-3 shadow-sm">
                  <div class="flex items-start justify-between">
                    <div>
                      <p class="text-lg font-extrabold leading-none text-teal-700">#{{ token.token_number }}</p>
                      <p class="mt-1 text-sm font-semibold text-slate-800">{{ token.patient_name }}</p>
                      <p class="text-[11px] text-slate-400">{{ token.doctor_name }}</p>
                    </div>
                    @if (token.queue_position) { <span class="rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-700">pos {{ token.queue_position }}</span> }
                  </div>
                  <p class="mt-1 text-[10px] uppercase tracking-wide text-slate-400">{{ token.status }} · {{ formatTime(token.called_at?.slice(11, 19)) }}</p>
                  <div class="mt-2 flex flex-wrap gap-1 border-t border-slate-100 pt-2">
                    @if (token.status === 'waiting' || token.status === 'skipped') {
                      <button type="button" class="mf-btn-ghost px-2 py-1 text-[11px]" (click)="action(token, 'call')">Call</button>
                    }
                    @if (token.status === 'waiting' || token.status === 'called') {
                      <button type="button" class="mf-btn-ghost px-2 py-1 text-[11px]" (click)="action(token, 'skip')">Skip</button>
                    }
                    @if (token.status === 'called') {
                      <button type="button" class="mf-btn-primary px-2 py-1 text-[11px]" (click)="consult(token)">Consult</button>
                    }
                    @if (token.status === 'in_consultation') {
                      <button type="button" class="mf-btn-secondary px-2 py-1 text-[11px]" (click)="action(token, 'complete')">Complete</button>
                    }
                  </div>
                </div>
              } @empty {
                <p class="py-6 text-center text-[11px] text-slate-400">No patients</p>
              }
            </div>
          </div>
        }
      </div>
    }
  `,
})
export class OpdQueuePage {
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  private readonly router = inject(Router);
  private readonly fb = inject(FormBuilder);

  readonly columns = [
    { key: 'waiting', label: 'Waiting' },
    { key: 'called', label: 'Called' },
    { key: 'in_consultation', label: 'In consultation' },
    { key: 'completed', label: 'Completed' },
  ];
  readonly tokens = signal<OpdToken[]>([]);
  readonly doctors = signal<Doctor[]>([]);
  readonly patients = signal<Patient[]>([]);
  readonly branches = signal<{ id: string; name: string }[]>([]);
  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly showForm = signal(false);
  readonly date = signal(todayIso());
  readonly doctorFilter = signal('');
  readonly formatTime = formatTime;

  readonly grouped = computed(() => {
    const groups: Record<string, OpdToken[]> = {};
    for (const token of this.tokens()) (groups[token.status] ??= []).push(token);
    return groups;
  });

  readonly form = this.fb.nonNullable.group({
    branch_id: ['', Validators.required],
    patient_id: ['', Validators.required],
    doctor_id: ['', Validators.required],
  });

  constructor() {
    this.load();
    this.api.get<Page<Doctor>>('/doctors', { size: 100, active_only: true }).subscribe((page) => this.doctors.set(page.items));
    this.api.get<Page<Patient>>('/patients', { size: 100 }).subscribe((page) => this.patients.set(page.items));
    this.api.get<{ id: string; name: string }[]>('/organizations/current/branches').subscribe((branches) => {
      this.branches.set(branches);
      if (branches.length) this.form.patchValue({ branch_id: branches[0].id });
    });
  }

  load(): void {
    this.loading.set(true);
    this.api.get<OpdToken[]>('/opd/queue', { date: this.date(), doctor_id: this.doctorFilter() || undefined }).subscribe({
      next: (tokens) => { this.tokens.set(tokens); this.loading.set(false); },
      error: () => this.loading.set(false),
    });
  }

  createToken(): void {
    if (this.form.invalid) return;
    this.saving.set(true);
    this.api.post<OpdToken>('/opd/tokens', this.form.getRawValue()).subscribe({
      next: (token) => {
        this.saving.set(false); this.showForm.set(false);
        this.toast.success(`Token #${token.token_number} generated`);
        this.load();
      },
      error: () => this.saving.set(false),
    });
  }

  action(token: OpdToken, action: 'call' | 'skip' | 'complete'): void {
    this.api.post(`/opd/tokens/${token.id}/${action}`).subscribe(() => this.load());
  }

  consult(token: OpdToken): void {
    this.api.post<{ id: string }>('/encounters', {
      branch_id: token.branch_id, patient_id: token.patient_id, doctor_id: token.doctor_id,
      appointment_id: token.appointment_id ?? undefined, encounter_type: 'opd',
    }).subscribe({
      next: (encounter) => {
        this.api.post(`/opd/tokens/${token.id}/start`).subscribe(() => this.load());
        this.router.navigate(['/consultations', encounter.id]);
      },
      error: () => undefined,
    });
  }
}
