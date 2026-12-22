import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';
import { Router } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { Appointment, AvailabilitySlot, Branch, Doctor, Page, Patient } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { formatDate, formatTime, todayIso } from '../../shared/format';
import { EmptyState, PageHeader, Pager, Spinner, StatusBadge } from '../../shared/ui';

@Component({
  selector: 'app-appointments',
  imports: [ReactiveFormsModule, MatIconModule, PageHeader, StatusBadge, EmptyState, Spinner, Pager],
  template: `
    <ui-page-header title="Appointments" subtitle="Book, reschedule and track every visit across the organization.">
      <button type="button" class="mf-btn-primary" (click)="showBooking.set(!showBooking())">
        <mat-icon class="text-[18px]">{{ showBooking() ? 'close' : 'add' }}</mat-icon>
        {{ showBooking() ? 'Close' : 'Book appointment' }}
      </button>
    </ui-page-header>

    @if (showBooking()) {
      <form class="mf-card mb-4 grid gap-3 p-4 md:grid-cols-4" [formGroup]="bookingForm">
        <div class="md:col-span-4 flex items-center justify-between">
          <p class="text-sm font-semibold text-slate-800">Book appointment</p>
          <p class="text-[11px] text-slate-400">Slots come from the doctor's schedule and existing bookings.</p>
        </div>
        <div>
          <label class="mf-label">Branch</label>
          <select class="mf-input" formControlName="branch_id" (change)="loadSlots()">
            @for (branch of branches(); track branch.id) { <option [value]="branch.id">{{ branch.name }}</option> }
          </select>
        </div>
        <div>
          <label class="mf-label">Patient</label>
          <select class="mf-input" formControlName="patient_id">
            <option value="">Select patient</option>
            @for (patient of patients(); track patient.id) {
              <option [value]="patient.id">{{ patient.first_name }} {{ patient.last_name }} ({{ patient.patient_number }})</option>
            }
          </select>
        </div>
        <div>
          <label class="mf-label">Doctor</label>
          <select class="mf-input" formControlName="doctor_id" (change)="loadSlots()">
            <option value="">Select doctor</option>
            @for (doctor of doctors(); track doctor.id) { <option [value]="doctor.id">{{ doctor.full_name }} · {{ doctor.specialty || 'General' }}</option> }
          </select>
        </div>
        <div>
          <label class="mf-label">Date</label>
          <input class="mf-input" type="date" formControlName="appointment_date" (change)="loadSlots()" />
        </div>
        <div class="md:col-span-4">
          <label class="mf-label">Available slots</label>
          @if (slotsLoading()) {
            <p class="text-xs text-slate-400">Loading slots...</p>
          } @else if (slots().length === 0) {
            <p class="text-xs text-slate-400">No schedule or slots for this doctor on the selected date.</p>
          } @else {
            <div class="flex flex-wrap gap-1.5">
              @for (slot of slots(); track slot.start_time) {
                <button
                  type="button"
                  data-testid="slot-option"
                  class="rounded-lg border px-2.5 py-1 text-xs font-medium transition"
                  [class]="selectedSlot()?.start_time === slot.start_time ? 'border-teal-600 bg-teal-600 text-white' : slot.available ? 'border-slate-200 bg-white text-slate-600 hover:border-teal-400' : 'cursor-not-allowed border-slate-100 bg-slate-50 text-slate-300'"
                  [disabled]="!slot.available"
                  (click)="selectedSlot.set(slot)"
                >{{ formatTime(slot.start_time) }}</button>
              }
            </div>
          }
        </div>
        <div class="md:col-span-3"><label class="mf-label">Reason</label><input class="mf-input" formControlName="reason" /></div>
        <div class="flex items-end justify-end">
          <button type="button" data-testid="confirm-booking" class="mf-btn-primary" [disabled]="bookingForm.invalid || !selectedSlot() || saving()" (click)="book()">
            {{ saving() ? 'Booking...' : 'Confirm booking' }}
          </button>
        </div>
      </form>
    }

    @if (rescheduling()) {
      <div class="mf-card mb-4 p-4">
        <div class="mb-3 flex items-center justify-between">
          <p class="text-sm font-semibold">Reschedule {{ rescheduling()!.appointment_number }}</p>
          <button type="button" class="mf-btn-ghost px-2 py-1" (click)="rescheduling.set(null)"><mat-icon class="text-[18px]">close</mat-icon></button>
        </div>
        <div class="flex flex-wrap items-end gap-2">
          <div><label class="mf-label">New date</label><input class="mf-input" type="date" [formControl]="rescheduleDate" (change)="loadSlots()" /></div>
          @if (slots().length) {
            <div class="flex flex-wrap gap-1.5">
              @for (slot of slots(); track slot.start_time) {
                <button type="button" class="rounded-lg border px-2.5 py-1.5 text-xs" [class]="selectedSlot()?.start_time === slot.start_time ? 'border-teal-600 bg-teal-600 text-white' : 'border-slate-200'" [disabled]="!slot.available" (click)="selectedSlot.set(slot)">{{ formatTime(slot.start_time) }}</button>
              }
            </div>
          }
          <button type="button" class="mf-btn-primary" [disabled]="!selectedSlot()" (click)="reschedule()">Save new slot</button>
        </div>
      </div>
    }

    <div class="mf-card overflow-hidden">
      <div class="flex flex-wrap items-center gap-2 border-b border-slate-100 p-3">
        <input type="date" class="mf-input w-40" [value]="filterDate()" (change)="filterDate.set($any($event.target).value); load(1)" />
        <select class="mf-input w-48" [value]="filterDoctor()" (change)="filterDoctor.set($any($event.target).value); load(1)">
          <option value="">All doctors</option>
          @for (doctor of doctors(); track doctor.id) { <option [value]="doctor.id">{{ doctor.full_name }}</option> }
        </select>
        <select class="mf-input w-40" [value]="filterStatus()" (change)="filterStatus.set($any($event.target).value); load(1)">
          <option value="">All statuses</option>
          @for (status of ['booked','requested','checked_in','in_consultation','completed','cancelled','no_show']; track status) { <option [value]="status">{{ status }}</option> }
        </select>
        <button type="button" class="mf-btn-ghost" (click)="clearFilters()">Clear</button>
      </div>

      @if (loading()) {
        <ui-spinner />
      } @else if (appointments().length === 0) {
        <ui-empty-state title="No appointments" message="Book an appointment or change the filters." icon="event" />
      } @else {
        <div class="overflow-x-auto">
          <table class="mf-table">
            <thead><tr><th>Appointment</th><th>Patient</th><th>Doctor</th><th>Date</th><th>Status</th><th class="text-right">Actions</th></tr></thead>
            <tbody>
              @for (appointment of appointments(); track appointment.id) {
                <tr>
                  <td class="font-mono text-xs">{{ appointment.appointment_number }}<p class="font-sans text-[11px] text-slate-400">{{ appointment.appointment_type }}</p></td>
                  <td><p class="font-medium text-slate-800">{{ appointment.patient_name }}</p><p class="text-[11px] text-slate-400">{{ appointment.patient_number }}</p></td>
                  <td>{{ appointment.doctor_name }}</td>
                  <td>{{ formatDate(appointment.appointment_date) }}<p class="text-[11px] text-slate-400">{{ formatTime(appointment.start_time) }} – {{ formatTime(appointment.end_time) }}</p></td>
                  <td><ui-status-badge [status]="appointment.status" /></td>
                  <td>
                    <div class="flex flex-wrap justify-end gap-1">
                      @if (appointment.status === 'requested') {
                        <button type="button" class="mf-btn-ghost px-2 py-1 text-[11px]" (click)="confirmAppointment(appointment)">Confirm</button>
                      }
                      @if (['booked','checked_in','requested'].includes(appointment.status)) {
                        <button type="button" class="mf-btn-ghost px-2 py-1 text-[11px]" (click)="startConsultation(appointment)">Consult</button>
                        <button type="button" class="mf-btn-ghost px-2 py-1 text-[11px]" (click)="beginReschedule(appointment)">Reschedule</button>
                        <button type="button" class="mf-btn-ghost px-2 py-1 text-[11px] text-rose-600" (click)="cancel(appointment)">Cancel</button>
                      }
                    </div>
                  </td>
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
export class AppointmentsPage {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);
  private readonly toast = inject(ToastService);
  private readonly fb = inject(FormBuilder);

  readonly appointments = signal<Appointment[]>([]);
  readonly doctors = signal<Doctor[]>([]);
  readonly patients = signal<Patient[]>([]);
  readonly branches = signal<Branch[]>([]);
  readonly slots = signal<AvailabilitySlot[]>([]);
  readonly selectedSlot = signal<AvailabilitySlot | null>(null);
  readonly loading = signal(true);
  readonly slotsLoading = signal(false);
  readonly saving = signal(false);
  readonly showBooking = signal(false);
  readonly rescheduling = signal<Appointment | null>(null);
  readonly page = signal(1);
  readonly pages = signal(1);
  readonly total = signal(0);
  readonly filterDate = signal(todayIso());
  readonly filterDoctor = signal('');
  readonly filterStatus = signal('');
  readonly formatDate = formatDate;
  readonly formatTime = formatTime;

  readonly bookingForm = this.fb.nonNullable.group({
    branch_id: ['', Validators.required],
    patient_id: ['', Validators.required],
    doctor_id: ['', Validators.required],
    appointment_date: [todayIso(), Validators.required],
    reason: [''],
  });
  readonly rescheduleDate = this.fb.nonNullable.control(todayIso());

  constructor() {
    this.load(1);
    this.api.get<Page<Doctor>>('/doctors', { size: 100, active_only: true }).subscribe((page) => {
      this.doctors.set(page.items);
      if (page.items.length) this.bookingForm.patchValue({ doctor_id: page.items[0].id });
    });
    this.api.get<Page<Patient>>('/patients', { size: 100 }).subscribe((page) => this.patients.set(page.items));
    this.api.get<Branch[]>('/organizations/current/branches').subscribe((branches) => {
      this.branches.set(branches);
      if (branches.length) this.bookingForm.patchValue({ branch_id: branches[0].id });
    });
  }

  load(page = 1): void {
    this.loading.set(true);
    this.api.get<Page<Appointment>>('/appointments', {
      page, size: 15, date_from: this.filterDate() || undefined, date_to: this.filterDate() || undefined,
      doctor_id: this.filterDoctor() || undefined, status: this.filterStatus() || undefined,
    }).subscribe({
      next: (result) => {
        this.appointments.set(result.items);
        this.page.set(result.page); this.pages.set(result.pages); this.total.set(result.total);
        this.loading.set(false);
      },
      error: () => this.loading.set(false),
    });
  }

  clearFilters(): void {
    this.filterDate.set(''); this.filterDoctor.set(''); this.filterStatus.set('');
    this.load(1);
  }

  loadSlots(): void {
    const value = this.bookingForm.getRawValue();
    const date = this.rescheduling() ? this.rescheduleDate.value : value.appointment_date;
    const doctorId = this.rescheduling() ? this.rescheduling()!.doctor_id : value.doctor_id;
    const branchId = this.rescheduling() ? this.rescheduling()!.branch_id : value.branch_id;
    if (!doctorId || !branchId || !date) return;
    this.slotsLoading.set(true);
    this.selectedSlot.set(null);
    this.api.get<AvailabilitySlot[]>('/appointments/availability', { doctor_id: doctorId, branch_id: branchId, date }).subscribe({
      next: (slots) => { this.slots.set(slots); this.slotsLoading.set(false); },
      error: () => { this.slots.set([]); this.slotsLoading.set(false); },
    });
  }

  book(): void {
    const slot = this.selectedSlot();
    if (!slot) return;
    this.saving.set(true);
    this.api.post<Appointment>('/appointments', {
      ...this.bookingForm.getRawValue(), start_time: slot.start_time, end_time: slot.end_time, appointment_type: 'opd',
    }).subscribe({
      next: (appointment) => {
        this.saving.set(false); this.showBooking.set(false); this.selectedSlot.set(null);
        this.toast.success(`Appointment ${appointment.appointment_number} booked`);
        this.load(1);
      },
      error: () => this.saving.set(false),
    });
  }

  beginReschedule(appointment: Appointment): void {
    this.rescheduling.set(appointment);
    this.rescheduleDate.setValue(appointment.appointment_date);
    this.loadSlots();
  }

  reschedule(): void {
    const slot = this.selectedSlot();
    const appointment = this.rescheduling();
    if (!slot || !appointment) return;
    this.api.post<Appointment>(`/appointments/${appointment.id}/reschedule`, {
      appointment_date: this.rescheduleDate.value, start_time: slot.start_time, end_time: slot.end_time,
    }).subscribe(() => {
      this.rescheduling.set(null); this.selectedSlot.set(null);
      this.toast.success('Appointment rescheduled');
      this.load(this.page());
    });
  }

  cancel(appointment: Appointment): void {
    this.api.post(`/appointments/${appointment.id}/cancel`, { reason: 'Cancelled by staff' }).subscribe(() => {
      this.toast.success('Appointment cancelled');
      this.load(this.page());
    });
  }

  confirmAppointment(appointment: Appointment): void {
    this.api.patch(`/appointments/${appointment.id}`, { status: 'booked' }).subscribe(() => {
      this.toast.success('Appointment confirmed');
      this.load(this.page());
    });
  }

  startConsultation(appointment: Appointment): void {
    this.api.post<{ id: string }>('/encounters', {
      branch_id: appointment.branch_id, patient_id: appointment.patient_id, doctor_id: appointment.doctor_id,
      appointment_id: appointment.id, encounter_type: 'opd',
    }).subscribe({
      next: (encounter) => this.router.navigate(['/consultations', encounter.id]),
      error: () => undefined,
    });
  }
}
