import { Component, inject, input, OnInit, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';
import { RouterLink } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { Admission } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { formatDate, formatDateTime } from '../../shared/format';
import { PageHeader, Spinner, StatusBadge } from '../../shared/ui';

interface AdmissionDetail extends Admission {
  allocations: { id: string; bed_id: string; allocated_at: string; released_at?: string | null; status: string }[];
  nursing_notes: { id: string; note: string; recorded_at: string; nurse_id?: string | null }[];
  medications: { id: string; status: string; notes?: string | null; administered_at?: string | null }[];
  discharge_summary: {
    id: string; summary: string; diagnosis?: string | null; treatment_given?: string | null;
    discharge_medications?: string | null; follow_up_instructions?: string | null; finalized_at?: string | null;
  } | null;
}

interface AvailableBed { bed_id: string; bed_number: string; room_number: string; ward_name: string; }

@Component({
  selector: 'app-admission-detail',
  imports: [ReactiveFormsModule, RouterLink, MatIconModule, PageHeader, Spinner, StatusBadge],
  template: `
    @if (loading()) {
      <ui-spinner />
    } @else if (admission()) {
      <ui-page-header [title]="'Admission ' + admission()!.admission_number" [subtitle]="admission()!.patient_name + ' · ' + admission()!.doctor_name">
        <ui-status-badge [status]="admission()!.status" />
        <a class="mf-btn-secondary" [routerLink]="['/patients', admission()!.patient_id]">Patient record</a>
        <a class="mf-btn-secondary" routerLink="/ipd">Bed board</a>
      </ui-page-header>

      <div class="mb-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <div class="mf-card p-3"><p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Current bed</p><p class="mt-1 text-sm font-semibold">{{ admission()!.ward_name || '-' }} · {{ admission()!.room_number || '-' }} / {{ admission()!.bed_number || '-' }}</p></div>
        <div class="mf-card p-3"><p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Admitted</p><p class="mt-1 text-sm font-semibold">{{ formatDateTime(admission()!.admission_date) }}</p></div>
        <div class="mf-card p-3"><p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Expected discharge</p><p class="mt-1 text-sm font-semibold">{{ formatDate(admission()!.expected_discharge_date) }}</p></div>
        <div class="mf-card p-3"><p class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Reason</p><p class="mt-1 truncate text-sm font-semibold">{{ admission()!.admission_reason || '-' }}</p></div>
      </div>

      <div class="grid gap-4 xl:grid-cols-3">
        <div class="space-y-4 xl:col-span-2">
          <div class="mf-card p-4">
            <p class="mb-2 text-sm font-semibold">Nursing notes</p>
            @if (admission()!.status === 'admitted') {
              <form class="mb-3 flex gap-2" [formGroup]="nursingForm" (ngSubmit)="addNursingNote()">
                <input class="mf-input" placeholder="Observation, medication response, care given..." formControlName="note" />
                <button type="submit" class="mf-btn-secondary shrink-0" [disabled]="nursingForm.invalid">Add note</button>
              </form>
            }
            <div class="space-y-2">
              @for (note of admission()!.nursing_notes; track note.id) {
                <div class="rounded-xl bg-slate-50 p-2 text-xs"><p class="text-slate-700">{{ note.note }}</p><p class="mt-1 text-[10px] text-slate-400">{{ formatDateTime(note.recorded_at) }}</p></div>
              } @empty { <p class="text-xs text-slate-400">No nursing notes.</p> }
            </div>
          </div>

          <div class="mf-card p-4">
            <p class="mb-2 text-sm font-semibold">Medication administration</p>
            @if (admission()!.status === 'admitted') {
              <form class="mb-3 grid gap-2 md:grid-cols-5" [formGroup]="medForm" (ngSubmit)="addMedication()">
                <input class="mf-input md:col-span-3" placeholder="Medication / notes" formControlName="notes" />
                <select class="mf-input" formControlName="status"><option value="given">Given</option><option value="held">Held</option><option value="refused">Refused</option></select>
                <button type="submit" class="mf-btn-secondary">Record</button>
              </form>
            }
            <div class="space-y-1">
              @for (med of admission()!.medications; track med.id) {
                <div class="flex items-center justify-between rounded-lg bg-slate-50 px-2 py-1.5 text-xs"><span>{{ med.notes || 'Medication administration' }}</span><div class="flex items-center gap-2"><ui-status-badge [status]="med.status" /><span class="text-[10px] text-slate-400">{{ formatDateTime(med.administered_at) }}</span></div></div>
              } @empty { <p class="text-xs text-slate-400">No administrations recorded.</p> }
            </div>
          </div>

          <div class="mf-card p-4">
            <p class="mb-2 text-sm font-semibold">Bed allocations</p>
            @for (allocation of admission()!.allocations; track allocation.id) {
              <div class="flex items-center justify-between border-b border-slate-100 py-1.5 text-xs">
                <span>Bed {{ bedLabel(allocation.bed_id) }}</span>
                <span class="text-slate-400">{{ formatDateTime(allocation.allocated_at) }} → {{ allocation.released_at ? formatDateTime(allocation.released_at) : 'current' }}</span>
              </div>
            }
          </div>
        </div>

        <div class="space-y-4">
          @if (admission()!.status === 'admitted') {
            <div class="mf-card p-4">
              <p class="mb-2 text-sm font-semibold">Transfer bed</p>
              <form class="space-y-2" [formGroup]="transferForm" (ngSubmit)="transfer()">
                <select class="mf-input" formControlName="bed_id"><option value="">Available bed</option>@for (bed of availableBeds(); track bed.bed_id) { <option [value]="bed.bed_id">{{ bed.ward_name }} · {{ bed.room_number }} / {{ bed.bed_number }}</option> }</select>
                <input class="mf-input" placeholder="Reason" formControlName="reason" />
                <button type="submit" class="mf-btn-secondary w-full" [disabled]="transferForm.invalid">Transfer</button>
              </form>
            </div>

            <div class="mf-card p-4">
              <p class="mb-2 text-sm font-semibold">Discharge</p>
              <form class="space-y-2" [formGroup]="dischargeForm" (ngSubmit)="discharge()">
                <textarea class="mf-input" rows="3" placeholder="Discharge summary *" formControlName="summary"></textarea>
                <input class="mf-input" placeholder="Final diagnosis" formControlName="diagnosis" />
                <input class="mf-input" placeholder="Treatment given" formControlName="treatment_given" />
                <input class="mf-input" placeholder="Discharge medications" formControlName="discharge_medications" />
                <input class="mf-input" placeholder="Follow-up instructions" formControlName="follow_up_instructions" />
                <label class="flex items-center gap-2 text-xs text-slate-600"><input type="checkbox" formControlName="finalize" /> Finalize discharge and release bed</label>
                <button type="submit" class="mf-btn-primary w-full" [disabled]="dischargeForm.invalid">Save discharge summary</button>
              </form>
            </div>
          } @else if (admission()!.discharge_summary) {
            <div class="mf-card p-4">
              <div class="mb-2 flex items-center justify-between"><p class="text-sm font-semibold">Discharge summary</p><ui-status-badge [status]="admission()!.discharge_summary!.finalized_at ? 'finalized' : 'draft'" /></div>
              <p class="text-xs text-slate-600">{{ admission()!.discharge_summary!.summary }}</p>
              @if (admission()!.discharge_summary!.diagnosis) { <p class="mt-2 text-xs"><span class="text-slate-400">Diagnosis:</span> {{ admission()!.discharge_summary!.diagnosis }}</p> }
              @if (admission()!.discharge_summary!.follow_up_instructions) { <p class="mt-1 text-xs"><span class="text-slate-400">Follow-up:</span> {{ admission()!.discharge_summary!.follow_up_instructions }}</p> }
            </div>
          }
        </div>
      </div>
    }
  `,
})
export class AdmissionDetailPage implements OnInit {
  readonly id = input.required<string>();
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  private readonly fb = inject(FormBuilder);

  readonly admission = signal<AdmissionDetail | null>(null);
  readonly availableBeds = signal<AvailableBed[]>([]);
  readonly loading = signal(true);
  readonly formatDate = formatDate;
  readonly formatDateTime = formatDateTime;

  readonly nursingForm = this.fb.nonNullable.group({ note: ['', [Validators.required, Validators.minLength(3)]] });
  readonly medForm = this.fb.nonNullable.group({ notes: [''], status: ['given'] });
  readonly transferForm = this.fb.nonNullable.group({ bed_id: ['', Validators.required], reason: [''] });
  readonly dischargeForm = this.fb.nonNullable.group({
    summary: ['', [Validators.required, Validators.minLength(10)]], diagnosis: [''], treatment_given: [''],
    discharge_medications: [''], follow_up_instructions: [''], finalize: [false],
  });

  ngOnInit(): void {
    this.load();
    this.api.get<AvailableBed[]>('/beds/availability').subscribe((beds) => this.availableBeds.set(beds));
  }

  load(): void {
    this.loading.set(true);
    this.api.get<AdmissionDetail>(`/admissions/${this.id()}`).subscribe({
      next: (admission) => { this.admission.set(admission); this.loading.set(false); },
      error: () => this.loading.set(false),
    });
  }

  bedLabel(bedId: string): string {
    return bedId.slice(0, 8);
  }

  addNursingNote(): void {
    if (this.nursingForm.invalid) return;
    this.api.post(`/admissions/${this.id()}/nursing-notes`, this.nursingForm.getRawValue()).subscribe(() => {
      this.nursingForm.reset(); this.toast.success('Nursing note added'); this.load();
    });
  }

  addMedication(): void {
    this.api.post(`/admissions/${this.id()}/medications`, this.medForm.getRawValue()).subscribe(() => {
      this.medForm.reset({ status: 'given' }); this.toast.success('Administration recorded'); this.load();
    });
  }

  transfer(): void {
    if (this.transferForm.invalid) return;
    this.api.post(`/admissions/${this.id()}/transfer-bed`, this.transferForm.getRawValue()).subscribe(() => {
      this.transferForm.reset(); this.toast.success('Patient transferred');
      this.load();
      this.api.get<AvailableBed[]>('/beds/availability').subscribe((beds) => this.availableBeds.set(beds));
    });
  }

  discharge(): void {
    if (this.dischargeForm.invalid) return;
    this.api.post(`/admissions/${this.id()}/discharge`, this.dischargeForm.getRawValue()).subscribe(() => {
      this.toast.success(this.dischargeForm.getRawValue().finalize ? 'Discharged and bed released' : 'Discharge summary saved');
      this.load();
      this.api.get<AvailableBed[]>('/beds/availability').subscribe((beds) => this.availableBeds.set(beds));
    });
  }
}
