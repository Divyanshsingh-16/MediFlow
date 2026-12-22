import { Component, inject, input, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';
import { RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';

import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { Invoice, Page, PatientDetail, Prescription, TimelineItem } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { ageFrom, formatDate, formatDateTime, inr } from '../../shared/format';
import { EmptyState, PageHeader, Spinner, StatusBadge, Tabs } from '../../shared/ui';

@Component({
  selector: 'app-patient-detail',
  imports: [ReactiveFormsModule, RouterLink, MatIconModule, PageHeader, StatusBadge, EmptyState, Spinner, Tabs],
  template: `
    @if (loading()) {
      <ui-spinner />
    } @else if (patient()) {
      <ui-page-header [title]="patient()!.first_name + ' ' + patient()!.last_name" [subtitle]="patient()!.patient_number">
        <a routerLink="/patients" class="mf-btn-secondary"><mat-icon class="text-[18px]">arrow_back</mat-icon> All patients</a>
        <button type="button" class="mf-btn-secondary" (click)="editing.set(!editing())"><mat-icon class="text-[18px]">edit</mat-icon> Edit details</button>
      </ui-page-header>

      <div class="mb-4 grid gap-3 md:grid-cols-4">
        <div class="mf-card p-3">
          <p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Demographics</p>
          <p class="mt-1 text-sm font-semibold text-slate-800">{{ ageFrom(patient()!.date_of_birth) }} · {{ patient()!.gender || 'Not specified' }}</p>
          <p class="text-xs text-slate-500">Blood group {{ patient()!.blood_group || '-' }}</p>
        </div>
        <div class="mf-card p-3">
          <p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Contact</p>
          <p class="mt-1 text-sm font-semibold text-slate-800">{{ patient()!.phone || 'No phone' }}</p>
          <p class="truncate text-xs text-slate-500">{{ patient()!.email || 'No email' }}</p>
        </div>
        <div class="mf-card p-3">
          <p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Emergency contact</p>
          <p class="mt-1 text-sm font-semibold text-slate-800">{{ patient()!.emergency_contact_name || '-' }}</p>
          <p class="text-xs text-slate-500">{{ patient()!.emergency_contact_phone || '-' }}</p>
        </div>
        <div class="mf-card p-3">
          <p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Registered</p>
          <p class="mt-1 text-sm font-semibold text-slate-800">{{ formatDate(patient()!.registration_date) }}</p>
          <ui-status-badge [status]="patient()!.status" />
        </div>
      </div>

      @if (editing()) {
        <form class="mf-card mb-4 grid gap-3 p-4 md:grid-cols-3" [formGroup]="editForm" (ngSubmit)="saveDetails()">
          <div><label class="mf-label">Phone</label><input class="mf-input" formControlName="phone" /></div>
          <div><label class="mf-label">Email</label><input class="mf-input" formControlName="email" /></div>
          <div><label class="mf-label">Blood group</label><input class="mf-input" formControlName="blood_group" /></div>
          <div class="md:col-span-3"><label class="mf-label">Address</label><input class="mf-input" formControlName="address" /></div>
          <div><label class="mf-label">Emergency contact</label><input class="mf-input" formControlName="emergency_contact_name" /></div>
          <div><label class="mf-label">Emergency phone</label><input class="mf-input" formControlName="emergency_contact_phone" /></div>
          <div class="flex items-end justify-end"><button type="submit" class="mf-btn-primary" [disabled]="saving()">Save changes</button></div>
        </form>
      }

      <div class="mf-card overflow-hidden">
        <div class="px-3 pt-2">
          <ui-tabs [tabs]="tabs" [active]="activeTab()" (tabChange)="activeTab.set($event)" />
        </div>

        <div class="p-4">
          @switch (activeTab()) {
            @case ('overview') {
              <div class="grid gap-4 lg:grid-cols-2">
                <div>
                  <div class="mb-2 flex items-center justify-between">
                    <p class="text-sm font-semibold text-slate-800">Allergies</p>
                  </div>
                  <form class="mb-2 flex gap-2" [formGroup]="allergyForm" (ngSubmit)="addAllergy()">
                    <input class="mf-input" placeholder="Allergen" formControlName="allergen" />
                    <input class="mf-input" placeholder="Reaction" formControlName="reaction" />
                    <button type="submit" class="mf-btn-secondary shrink-0" [disabled]="allergyForm.invalid">Add</button>
                  </form>
                  @for (allergy of patient()!.allergies; track allergy.id) {
                    <div class="mb-1 flex items-center justify-between rounded-lg border border-rose-100 bg-rose-50/60 px-3 py-2">
                      <span class="text-xs font-medium text-rose-800">{{ allergy.allergen }}</span>
                      <span class="text-[11px] text-rose-500">{{ allergy.reaction || allergy.severity || '' }}</span>
                    </div>
                  } @empty {
                    <p class="text-xs text-slate-400">No known allergies recorded.</p>
                  }
                </div>
                <div>
                  <p class="mb-2 text-sm font-semibold text-slate-800">Address & notes</p>
                  <p class="rounded-xl bg-slate-50 p-3 text-sm text-slate-600">{{ patient()!.address || 'No address on file.' }}</p>
                  <p class="mb-2 mt-4 text-sm font-semibold text-slate-800">Documents</p>
                  <div class="flex flex-wrap items-center gap-2">
                    <input type="file" class="text-xs" (change)="uploadDocument($event)" accept=".pdf,.png,.jpg,.jpeg,.webp" />
                    <span class="text-[11px] text-slate-400">PDF or image, up to 10 MB.</span>
                  </div>
                  @if (auth.can('portal.manage')) {
                    <div class="mt-4 rounded-xl border border-slate-200 p-3">
                      <p class="text-sm font-semibold text-slate-800">Patient portal access</p>
                      <p class="text-[11px] text-slate-400">Invite the patient to view released prescriptions, reports and bills.</p>
                      <form class="mt-2 flex gap-2" [formGroup]="portalForm" (ngSubmit)="invitePortal()">
                        <input class="mf-input" placeholder="Patient email" formControlName="email" />
                        <button type="submit" class="mf-btn-secondary shrink-0" [disabled]="portalForm.invalid">Invite</button>
                      </form>
                    </div>
                  }
                </div>
              </div>
            }

            @case ('timeline') {
              @if (timeline().length === 0) {
                <ui-empty-state title="No activity yet" message="Appointments, encounters, invoices and lab orders will appear here." icon="timeline" />
              } @else {
                <ol class="relative ml-3 border-l border-slate-200">
                  @for (item of timeline(); track item.id) {
                    <li class="mb-4 ml-4">
                      <span class="absolute -left-1.5 mt-1.5 h-3 w-3 rounded-full border-2 border-white bg-teal-600"></span>
                      <div class="flex flex-wrap items-center gap-2">
                        <p class="text-sm font-medium text-slate-800">{{ item.title }}</p>
                        @if (item.status) { <ui-status-badge [status]="item.status" /> }
                      </div>
                      <p class="text-[11px] text-slate-400">{{ item.type }} · {{ formatDateTime(item.occurred_at) }}</p>
                    </li>
                  }
                </ol>
              }
            }

            @case ('prescriptions') {
              @for (rx of prescriptions(); track rx.id) {
                <div class="mb-2 rounded-xl border border-slate-200 p-3">
                  <div class="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p class="text-sm font-semibold text-slate-800">{{ rx.prescription_number }}</p>
                      <p class="text-[11px] text-slate-400">{{ rx.doctor_name }} · {{ formatDateTime(rx.created_at) }}</p>
                    </div>
                    <div class="flex items-center gap-2">
                      <ui-status-badge [status]="rx.status" />
                      <button type="button" class="mf-btn-ghost px-2 py-1 text-xs" (click)="openPdf('/prescriptions/' + rx.id + '/pdf')">PDF</button>
                    </div>
                  </div>
                  <ul class="mt-2 space-y-1">
                    @for (item of rx.items; track item.id) {
                      <li class="text-xs text-slate-600">{{ item.medicine_name }} · {{ item.dosage }} · {{ item.frequency || '' }} · {{ item.quantity }} qty</li>
                    }
                  </ul>
                </div>
              } @empty {
                <ui-empty-state title="No prescriptions" message="Prescriptions issued during consultations will appear here." icon="medication" />
              }
            }

            @case ('billing') {
              <div class="overflow-x-auto">
                <table class="mf-table">
                  <thead><tr><th>Invoice</th><th>Date</th><th>Total</th><th>Paid</th><th>Balance</th><th>Status</th><th></th></tr></thead>
                  <tbody>
                    @for (invoice of invoices(); track invoice.id) {
                      <tr>
                        <td class="font-mono text-xs">{{ invoice.invoice_number }}</td>
                        <td>{{ formatDate(invoice.invoice_date) }}</td>
                        <td>{{ inr(invoice.total_amount) }}</td>
                        <td>{{ inr(invoice.paid_amount) }}</td>
                        <td>{{ inr(invoice.balance_amount) }}</td>
                        <td><ui-status-badge [status]="invoice.status" /></td>
                        <td class="text-right"><a [routerLink]="['/billing', invoice.id]" class="text-xs font-semibold text-teal-700">Open</a></td>
                      </tr>
                    } @empty {
                      <tr><td colspan="7" class="py-8 text-center text-xs text-slate-400">No invoices for this patient.</td></tr>
                    }
                  </tbody>
                </table>
              </div>
            }

            @case ('documents') {
              @for (doc of patient()!.documents; track doc.id) {
                <div class="mb-2 flex items-center justify-between rounded-xl border border-slate-200 px-3 py-2">
                  <div class="flex items-center gap-2">
                    <mat-icon class="text-[20px] text-slate-400">description</mat-icon>
                    <div>
                      <p class="text-xs font-medium text-slate-700">{{ doc.original_filename }}</p>
                      <p class="text-[10px] text-slate-400">{{ doc.document_type }} · {{ formatDate(doc.created_at) }}</p>
                    </div>
                  </div>
                  <button type="button" class="mf-btn-ghost px-2 py-1 text-xs" (click)="downloadDocument(doc.id)">Download</button>
                </div>
              } @empty {
                <ui-empty-state title="No documents" message="Upload referrals, reports or ID documents from the overview tab." icon="folder" />
              }
            }
          }
        </div>
      </div>
    }
  `,
})
export class PatientDetailPage {
  readonly id = input.required<string>();
  private readonly api = inject(ApiService);
  readonly auth = inject(AuthService);
  private readonly toast = inject(ToastService);
  private readonly fb = inject(FormBuilder);

  readonly patient = signal<PatientDetail | null>(null);
  readonly timeline = signal<TimelineItem[]>([]);
  readonly prescriptions = signal<Prescription[]>([]);
  readonly invoices = signal<Invoice[]>([]);
  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly editing = signal(false);
  readonly activeTab = signal('overview');
  readonly tabs = [
    { key: 'overview', label: 'Overview' },
    { key: 'timeline', label: 'Timeline' },
    { key: 'prescriptions', label: 'Prescriptions' },
    { key: 'billing', label: 'Billing' },
    { key: 'documents', label: 'Documents' },
  ];
  readonly formatDate = formatDate;
  readonly formatDateTime = formatDateTime;
  readonly inr = inr;
  readonly ageFrom = ageFrom;

  readonly editForm = this.fb.nonNullable.group({
    phone: [''], email: [''], blood_group: [''], address: [''],
    emergency_contact_name: [''], emergency_contact_phone: [''],
  });
  readonly allergyForm = this.fb.nonNullable.group({ allergen: ['',], reaction: [''] });
  readonly portalForm = this.fb.nonNullable.group({ email: [''] });

  constructor() {
    this.reload();
  }

  reload(): void {
    this.loading.set(true);
    forkJoin({
      patient: this.api.get<PatientDetail>(`/patients/${this.id()}`),
      timeline: this.api.get<TimelineItem[]>(`/patients/${this.id()}/timeline`),
      prescriptions: this.api.get<Prescription[]>(`/prescriptions/patients/${this.id()}/prescriptions`),
      invoices: this.api.get<Page<Invoice>>('/invoices', { patient_id: this.id(), size: 50 }),
    }).subscribe({
      next: (data) => {
        this.patient.set(data.patient);
        this.timeline.set(data.timeline);
        this.prescriptions.set(data.prescriptions);
        this.invoices.set(data.invoices.items);
        this.editForm.patchValue({
          phone: data.patient.phone ?? '', email: data.patient.email ?? '', blood_group: data.patient.blood_group ?? '',
          address: data.patient.address ?? '', emergency_contact_name: data.patient.emergency_contact_name ?? '',
          emergency_contact_phone: data.patient.emergency_contact_phone ?? '',
        });
        this.loading.set(false);
      },
      error: () => this.loading.set(false),
    });
  }

  saveDetails(): void {
    this.saving.set(true);
    const raw = this.editForm.getRawValue();
    const payload = Object.fromEntries(Object.entries(raw).filter(([, value]) => value !== ''));
    this.api.patch(`/patients/${this.id()}`, payload).subscribe({
      next: () => {
        this.saving.set(false);
        this.editing.set(false);
        this.toast.success('Patient details updated');
        this.reload();
      },
      error: () => this.saving.set(false),
    });
  }

  addAllergy(): void {
    if (this.allergyForm.invalid) return;
    this.api.post(`/patients/${this.id()}/allergies`, this.allergyForm.getRawValue()).subscribe(() => {
      this.allergyForm.reset();
      this.toast.success('Allergy recorded');
      this.reload();
    });
  }

  uploadDocument(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    this.api.upload(`/patients/${this.id()}/documents`, file, { document_type: 'general' }).subscribe(() => {
      input.value = '';
      this.toast.success('Document uploaded');
      this.reload();
    });
  }

  downloadDocument(documentId: string): void {
    this.api.get<{ url: string }>(`/patients/${this.id()}/documents/${documentId}/download-url`).subscribe(({ url }) => {
      const relative = url.replace('/api/v1', '');
      this.api.download(relative).subscribe((blob) => this.saveBlob(blob, 'document'));
    });
  }

  invitePortal(): void {
    if (this.portalForm.invalid) return;
    this.api.post<{ temporary_password: string | null }>('/portal/invitations', {
      patient_id: this.id(), email: this.portalForm.value.email,
    }).subscribe((result) => {
      this.portalForm.reset();
      this.toast.success(`Portal invited${result.temporary_password ? ' · temporary password: ' + result.temporary_password : ''}`);
    });
  }

  openPdf(path: string): void {
    this.api.download(path).subscribe((blob) => {
      const url = URL.createObjectURL(blob);
      window.open(url, '_blank');
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    });
  }

  private saveBlob(blob: Blob, filename: string): void {
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = filename;
    anchor.click();
    URL.revokeObjectURL(url);
  }
}
