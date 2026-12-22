import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';
import { RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';

import { ApiService } from '../../core/api.service';
import { Invoice } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { formatDate, inr } from '../../shared/format';
import { Spinner } from '../../shared/ui';

interface Profile {
  patient_id: string; patient_number: string; full_name: string; email?: string | null; login_email: string;
  phone?: string | null; date_of_birth?: string | null; gender?: string | null; blood_group?: string | null;
  address?: string | null; emergency_contact_name?: string | null; emergency_contact_phone?: string | null;
}
interface PortalAppointment { id: string; appointment_number: string; doctor_name: string; appointment_date: string; start_time: string; status: string; }
interface PortalReport { result_id: string; test_name: string; result_value: string; verified_at?: string | null; }
interface Correction { id: string; field_name: string; requested_value: string; status: string; created_at: string; }

@Component({
  selector: 'app-portal-home',
  imports: [ReactiveFormsModule, RouterLink, MatIconModule, Spinner],
  template: `
    @if (loading()) {
      <ui-spinner />
    } @else if (profile()) {
      <div class="mb-5 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 class="text-2xl font-bold tracking-tight">Hello, {{ profile()!.full_name.split(' ')[0] }}</h1>
          <p class="mt-1 text-sm text-slate-500">Your patient number is <span class="font-mono font-medium">{{ profile()!.patient_number }}</span>.</p>
        </div>
        <span class="w-fit rounded-full bg-teal-50 px-3 py-1 text-xs font-semibold text-teal-700">Patient portal</span>
      </div>

      <div class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <a routerLink="/portal/appointments" class="mf-card p-4 transition hover:shadow-md"><mat-icon class="text-teal-600">event</mat-icon><p class="mt-2 text-2xl font-bold">{{ appointments().length }}</p><p class="text-xs text-slate-500">Appointments</p></a>
        <a routerLink="/portal/records" class="mf-card p-4 transition hover:shadow-md"><mat-icon class="text-teal-600">medication</mat-icon><p class="mt-2 text-2xl font-bold">{{ prescriptionCount() }}</p><p class="text-xs text-slate-500">Released prescriptions</p></a>
        <a routerLink="/portal/records" class="mf-card p-4 transition hover:shadow-md"><mat-icon class="text-teal-600">science</mat-icon><p class="mt-2 text-2xl font-bold">{{ reports().length }}</p><p class="text-xs text-slate-500">Lab reports</p></a>
        <a routerLink="/portal/records" class="mf-card p-4 transition hover:shadow-md"><mat-icon class="text-teal-600">receipt_long</mat-icon><p class="mt-2 text-2xl font-bold">{{ inr(outstanding()) }}</p><p class="text-xs text-slate-500">Outstanding balance</p></a>
      </div>

      <div class="mt-4 grid gap-4 lg:grid-cols-2">
        <div class="mf-card p-4">
          <div class="mb-3 flex items-center justify-between"><p class="text-sm font-semibold">Profile & contact details</p><span class="text-[11px] text-slate-400">{{ profile()!.blood_group || '' }} {{ profile()!.gender || '' }}</span></div>
          <form class="grid gap-2 sm:grid-cols-2" [formGroup]="profileForm" (ngSubmit)="saveProfile()">
            <div><label class="mf-label">Phone</label><input class="mf-input" formControlName="phone" /></div>
            <div><label class="mf-label">Email</label><input class="mf-input" formControlName="email" /></div>
            <div class="sm:col-span-2"><label class="mf-label">Address</label><input class="mf-input" formControlName="address" /></div>
            <div><label class="mf-label">Emergency contact</label><input class="mf-input" formControlName="emergency_contact_name" /></div>
            <div><label class="mf-label">Emergency phone</label><input class="mf-input" formControlName="emergency_contact_phone" /></div>
            <div class="sm:col-span-2 flex justify-end"><button type="submit" class="mf-btn-primary" [disabled]="savingProfile()">Save contact details</button></div>
          </form>
        </div>

        <div class="space-y-4">
          <div class="mf-card p-4">
            <p class="mb-2 text-sm font-semibold">Next appointment</p>
            @if (nextAppointment()) {
              <p class="text-sm font-medium">{{ nextAppointment()!.doctor_name }}</p>
              <p class="text-xs text-slate-500">{{ formatDate(nextAppointment()!.appointment_date) }} · {{ nextAppointment()!.status }}</p>
            } @else {
              <p class="text-xs text-slate-400">No upcoming appointment. <a routerLink="/portal/appointments" class="font-semibold text-teal-700">Request one</a>.</p>
            }
          </div>

          <div class="mf-card p-4">
            <p class="mb-2 text-sm font-semibold">Request a profile correction</p>
            <form class="grid gap-2 sm:grid-cols-2" [formGroup]="correctionForm" (ngSubmit)="requestCorrection()">
              <select class="mf-input" formControlName="field_name"><option value="phone">Phone</option><option value="email">Email</option><option value="address">Address</option><option value="emergency_contact_name">Emergency contact</option></select>
              <input class="mf-input" placeholder="Correct value" formControlName="requested_value" />
              <input class="mf-input sm:col-span-2" placeholder="Reason (optional)" formControlName="reason" />
              <div class="sm:col-span-2 flex justify-end"><button type="submit" class="mf-btn-secondary" [disabled]="correctionForm.invalid">Submit request</button></div>
            </form>
            @for (request of corrections(); track request.id) {
              <p class="mt-2 text-[11px] text-slate-500">{{ request.field_name }} → {{ request.requested_value }} · <span class="font-semibold">{{ request.status }}</span></p>
            }
          </div>
        </div>
      </div>
    }
  `,
})
export class PortalHomePage {
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  private readonly fb = inject(FormBuilder);

  readonly profile = signal<Profile | null>(null);
  readonly appointments = signal<PortalAppointment[]>([]);
  readonly prescriptions = signal<{ id: string }[]>([]);
  readonly reports = signal<PortalReport[]>([]);
  readonly invoices = signal<Invoice[]>([]);
  readonly corrections = signal<Correction[]>([]);
  readonly loading = signal(true);
  readonly savingProfile = signal(false);
  readonly formatDate = formatDate;
  readonly inr = inr;

  readonly profileForm = this.fb.nonNullable.group({
    phone: [''], email: [''], address: [''], emergency_contact_name: [''], emergency_contact_phone: [''],
  });
  readonly correctionForm = this.fb.nonNullable.group({
    field_name: ['phone'], requested_value: ['', Validators.required], reason: [''],
  });

  constructor() {
    forkJoin({
      profile: this.api.get<Profile>('/portal/profile'),
      appointments: this.api.get<PortalAppointment[]>('/portal/appointments'),
      prescriptions: this.api.get<{ id: string }[]>('/portal/prescriptions'),
      reports: this.api.get<PortalReport[]>('/portal/lab-reports'),
      invoices: this.api.get<Invoice[]>('/portal/invoices'),
      corrections: this.api.get<Correction[]>('/portal/correction-requests'),
    }).subscribe({
      next: (data) => {
        this.profile.set(data.profile);
        this.appointments.set(data.appointments);
        this.prescriptions.set(data.prescriptions);
        this.reports.set(data.reports);
        this.invoices.set(data.invoices);
        this.corrections.set(data.corrections);
        this.profileForm.patchValue({
          phone: data.profile.phone ?? '', email: data.profile.email ?? '', address: data.profile.address ?? '',
          emergency_contact_name: data.profile.emergency_contact_name ?? '',
          emergency_contact_phone: data.profile.emergency_contact_phone ?? '',
        });
        this.loading.set(false);
      },
      error: () => this.loading.set(false),
    });
  }

  prescriptionCount(): number { return this.prescriptions().length; }
  outstanding(): number { return this.invoices().reduce((sum, invoice) => sum + Number(invoice.balance_amount), 0); }
  nextAppointment(): PortalAppointment | undefined {
    const today = new Date().toISOString().slice(0, 10);
    return this.appointments().filter((a) => a.appointment_date >= today && !['cancelled', 'completed'].includes(a.status)).sort((a, b) => a.appointment_date.localeCompare(b.appointment_date))[0];
  }

  saveProfile(): void {
    this.savingProfile.set(true);
    const raw = this.profileForm.getRawValue();
    const payload = Object.fromEntries(Object.entries(raw).filter(([, value]) => value !== ''));
    this.api.patch<Profile>('/portal/profile', payload).subscribe({
      next: (profile) => { this.profile.set(profile); this.savingProfile.set(false); this.toast.success('Contact details updated'); },
      error: () => this.savingProfile.set(false),
    });
  }

  requestCorrection(): void {
    if (this.correctionForm.invalid) return;
    this.api.post<Correction>('/portal/correction-requests', this.correctionForm.getRawValue()).subscribe((request) => {
      this.corrections.set([request, ...this.corrections()]);
      this.correctionForm.reset({ field_name: 'phone' });
      this.toast.success('Correction request submitted');
    });
  }
}
