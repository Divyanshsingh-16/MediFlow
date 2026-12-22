import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';

import { ApiService } from '../../core/api.service';
import { ToastService } from '../../core/toast.service';
import { formatDate, formatTime, todayIso } from '../../shared/format';
import { EmptyState, Spinner, StatusBadge } from '../../shared/ui';

interface PortalAppointment { id: string; appointment_number: string; doctor_name: string; appointment_date: string; start_time: string; end_time: string; status: string; reason?: string | null; }
interface PortalDoctor { id: string; full_name: string; specialty?: string | null; consultation_fee: string; }

@Component({
  selector: 'app-portal-appointments',
  imports: [ReactiveFormsModule, MatIconModule, StatusBadge, EmptyState, Spinner],
  template: `
    <div class="mb-4 flex items-end justify-between">
      <div><h1 class="text-xl font-bold">Appointments</h1><p class="text-sm text-slate-500">Request a visit; the hospital will confirm it.</p></div>
    </div>

    <div class="grid gap-4 lg:grid-cols-3">
      <div class="lg:col-span-2">
        @if (loading()) { <ui-spinner /> } @else {
          <div class="mf-card overflow-hidden">
            @for (appointment of appointments(); track appointment.id) {
              <div class="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 p-3 last:border-0">
                <div>
                  <p class="text-sm font-medium">{{ appointment.doctor_name }}</p>
                  <p class="text-xs text-slate-400">{{ appointment.appointment_number }} · {{ formatDate(appointment.appointment_date) }} · {{ formatTime(appointment.start_time) }}</p>
                </div>
                <ui-status-badge [status]="appointment.status" />
              </div>
            } @empty {
              <ui-empty-state title="No appointments" message="Request your first appointment using the form." icon="event" />
            }
          </div>
        }
      </div>

      <form class="mf-card h-fit p-4" [formGroup]="form" (ngSubmit)="request()">
        <p class="mb-3 text-sm font-semibold">Request an appointment</p>
        <select class="mf-input mb-2" formControlName="doctor_id"><option value="">Select doctor</option>@for (doctor of doctors(); track doctor.id) { <option [value]="doctor.id">{{ doctor.full_name }} · {{ doctor.specialty || 'General' }}</option> }</select>
        <input class="mf-input mb-2" type="date" [min]="today" formControlName="preferred_date" />
        <input class="mf-input mb-2" type="time" formControlName="preferred_time" />
        <textarea class="mf-input mb-2" rows="2" placeholder="Reason for visit" formControlName="reason"></textarea>
        <button type="submit" class="mf-btn-primary w-full" [disabled]="form.invalid || saving()">Send request</button>
      </form>
    </div>
  `,
})
export class PortalAppointmentsPage {
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  private readonly fb = inject(FormBuilder);
  readonly appointments = signal<PortalAppointment[]>([]);
  readonly doctors = signal<PortalDoctor[]>([]);
  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly today = todayIso();
  readonly formatDate = formatDate;
  readonly formatTime = formatTime;

  readonly form = this.fb.nonNullable.group({
    doctor_id: ['', Validators.required], preferred_date: [todayIso(), Validators.required],
    preferred_time: ['10:00', Validators.required], reason: [''],
  });

  constructor() {
    this.load();
    this.api.get<PortalDoctor[]>('/portal/doctors').subscribe((doctors) => this.doctors.set(doctors));
  }

  load(): void {
    this.loading.set(true);
    this.api.get<PortalAppointment[]>('/portal/appointments').subscribe({
      next: (appointments) => { this.appointments.set(appointments); this.loading.set(false); },
      error: () => this.loading.set(false),
    });
  }

  request(): void {
    if (this.form.invalid) return;
    this.saving.set(true);
    this.api.post<PortalAppointment>('/portal/appointments', this.form.getRawValue()).subscribe({
      next: () => { this.saving.set(false); this.toast.success('Appointment request sent'); this.form.patchValue({ reason: '' }); this.load(); },
      error: () => this.saving.set(false),
    });
  }
}
