import { Component, inject, input, OnInit, signal } from '@angular/core';
import { FormArray, FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';
import { Router } from '@angular/router';
import { forkJoin, map, switchMap } from 'rxjs';

import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { EncounterDetail, LabTest, Medicine, PatientDetail } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { ageFrom, formatDateTime, todayIso } from '../../shared/format';
import { PageHeader, Spinner, StatusBadge } from '../../shared/ui';

@Component({
  selector: 'app-consultation',
  imports: [ReactiveFormsModule, MatIconModule, PageHeader, Spinner, StatusBadge],
  template: `
    @if (loading()) {
      <ui-spinner />
    } @else if (encounter() && patient()) {
      <ui-page-header [title]="'Consultation · ' + encounter()!.encounter_number" [subtitle]="encounter()!.patient_name + ' with ' + encounter()!.doctor_name">
        <ui-status-badge [status]="encounter()!.status" />
        @if (encounter()!.status === 'in_progress') {
          <button type="button" class="mf-btn-primary" (click)="completeEncounter()"><mat-icon class="text-[18px]">task_alt</mat-icon> Complete encounter</button>
        }
      </ui-page-header>

      @if (encounter()!.status !== 'in_progress') {
        <div class="mb-4 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
          This encounter is {{ encounter()!.status }}. Documentation is read-only; finalized notes can only be amended with a reason.
        </div>
      }

      <div class="grid gap-4 xl:grid-cols-3">
        <div class="space-y-4">
          <div class="mf-card p-4">
            <div class="flex items-center gap-3">
              <div class="flex h-12 w-12 items-center justify-center rounded-2xl bg-teal-50 text-sm font-bold text-teal-700">
                {{ patient()!.first_name.charAt(0) }}{{ patient()!.last_name.charAt(0) }}
              </div>
              <div>
                <p class="font-semibold text-slate-900">{{ patient()!.first_name }} {{ patient()!.last_name }}</p>
                <p class="text-xs text-slate-400">{{ patient()!.patient_number }} · {{ ageFrom(patient()!.date_of_birth) }} · {{ patient()!.gender || '-' }}</p>
              </div>
            </div>
            <dl class="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div><dt class="text-slate-400">Phone</dt><dd class="font-medium text-slate-700">{{ patient()!.phone || '-' }}</dd></div>
              <div><dt class="text-slate-400">Blood group</dt><dd class="font-medium text-slate-700">{{ patient()!.blood_group || '-' }}</dd></div>
              <div class="col-span-2"><dt class="text-slate-400">Address</dt><dd class="font-medium text-slate-700">{{ patient()!.address || '-' }}</dd></div>
            </dl>
          </div>

          <div class="mf-card p-4">
            <p class="mb-2 flex items-center gap-1 text-sm font-semibold text-rose-700"><mat-icon class="text-[18px]">warning</mat-icon> Allergies</p>
            @for (allergy of patient()!.allergies; track allergy.id) {
              <p class="mb-1 rounded-lg bg-rose-50 px-2 py-1.5 text-xs text-rose-800">{{ allergy.allergen }} · {{ allergy.reaction || allergy.severity || 'reaction unknown' }}</p>
            } @empty {
              <p class="text-xs text-slate-400">No known allergies.</p>
            }
          </div>

          <div class="mf-card p-4">
            <p class="mb-2 text-sm font-semibold text-slate-800">Latest vitals</p>
            @if (encounter()!.vitals.length) {
              @let v = encounter()!.vitals[0];
              <div class="grid grid-cols-2 gap-2 text-xs">
                <div class="rounded-lg bg-slate-50 p-2"><p class="text-slate-400">BP</p><p class="font-semibold">{{ v.blood_pressure_systolic || '-' }}/{{ v.blood_pressure_diastolic || '-' }}</p></div>
                <div class="rounded-lg bg-slate-50 p-2"><p class="text-slate-400">Pulse</p><p class="font-semibold">{{ v.pulse || '-' }} bpm</p></div>
                <div class="rounded-lg bg-slate-50 p-2"><p class="text-slate-400">Temp</p><p class="font-semibold">{{ v.temperature || '-' }} °F</p></div>
                <div class="rounded-lg bg-slate-50 p-2"><p class="text-slate-400">SpO₂</p><p class="font-semibold">{{ v.oxygen_saturation || '-' }}%</p></div>
                <div class="rounded-lg bg-slate-50 p-2"><p class="text-slate-400">Weight</p><p class="font-semibold">{{ v.weight || '-' }} kg</p></div>
                <div class="rounded-lg bg-slate-50 p-2"><p class="text-slate-400">Height</p><p class="font-semibold">{{ v.height || '-' }} cm</p></div>
              </div>
            } @else {
              <p class="text-xs text-slate-400">No vitals recorded yet.</p>
            }
          </div>

          <div class="mf-card p-4">
            <p class="mb-2 text-sm font-semibold text-slate-800">Orders on this encounter</p>
            @for (rx of encounter()!.prescriptions; track rx.id) {
              <div class="mb-1 flex items-center justify-between rounded-lg border border-slate-100 px-2 py-1.5">
                <span class="text-xs font-medium">{{ rx.prescription_number }}</span>
                <div class="flex items-center gap-1"><ui-status-badge [status]="rx.status" /><button type="button" class="text-[11px] font-semibold text-teal-700" (click)="openPdf('/prescriptions/' + rx.id + '/pdf')">PDF</button></div>
              </div>
            }
            @for (order of encounter()!.lab_orders; track order.id) {
              <div class="mb-1 flex items-center justify-between rounded-lg border border-slate-100 px-2 py-1.5">
                <span class="text-xs font-medium">{{ order.order_number }}</span><ui-status-badge [status]="order.status" />
              </div>
            }
            @if (!encounter()!.prescriptions.length && !encounter()!.lab_orders.length) {
              <p class="text-xs text-slate-400">No prescriptions or lab orders yet.</p>
            }
          </div>
        </div>

        <div class="space-y-4 xl:col-span-2">
          <div class="mf-card p-4">
            <p class="mb-3 text-sm font-semibold text-slate-800">Clinical note</p>
            <form class="grid gap-3 md:grid-cols-2" [formGroup]="noteForm" (ngSubmit)="saveNote()">
              <div class="md:col-span-2"><label class="mf-label">Chief complaint</label><input class="mf-input" formControlName="chief_complaint" /></div>
              <div class="md:col-span-2"><label class="mf-label">History of present illness</label><textarea class="mf-input" rows="2" formControlName="history_of_present_illness"></textarea></div>
              <div><label class="mf-label">Examination</label><textarea class="mf-input" rows="2" formControlName="examination"></textarea></div>
              <div><label class="mf-label">Assessment</label><textarea class="mf-input" rows="2" formControlName="assessment"></textarea></div>
              <div class="md:col-span-2"><label class="mf-label">Treatment plan</label><textarea class="mf-input" rows="2" formControlName="treatment_plan"></textarea></div>
              <div><label class="mf-label">Follow-up date</label><input class="mf-input" type="date" [min]="today" formControlName="follow_up_date" /></div>
              <div><label class="mf-label">Note status</label><select class="mf-input" formControlName="status"><option value="draft">Draft</option><option value="finalized">Finalized</option></select></div>
              <div class="md:col-span-2 flex justify-end"><button type="submit" class="mf-btn-primary" [disabled]="saving() || encounter()!.status !== 'in_progress'">Save note</button></div>
            </form>
            @if (encounter()!.notes.length) {
              <div class="mt-4 space-y-2 border-t border-slate-100 pt-3">
                <p class="text-xs font-bold uppercase tracking-wide text-slate-400">Saved notes</p>
                @for (note of encounter()!.notes; track note.id) {
                  <div class="rounded-xl border border-slate-200 p-3 text-xs">
                    <div class="mb-1 flex items-center justify-between"><span class="font-semibold text-slate-700">{{ formatDateTime(note.created_at) }}</span><ui-status-badge [status]="note.status" /></div>
                    @if (note.chief_complaint) { <p><span class="text-slate-400">Complaint:</span> {{ note.chief_complaint }}</p> }
                    @if (note.assessment) { <p><span class="text-slate-400">Assessment:</span> {{ note.assessment }}</p> }
                    @if (note.treatment_plan) { <p><span class="text-slate-400">Plan:</span> {{ note.treatment_plan }}</p> }
                    @if (note.follow_up_date) { <p><span class="text-slate-400">Follow-up:</span> {{ note.follow_up_date }}</p> }
                    <button type="button" class="mt-1 text-[11px] font-semibold text-teal-700" (click)="startAmendment(note.id)">Amend</button>
                  </div>
                }
              </div>
            }
            @if (amendingNoteId()) {
              <form class="mt-3 rounded-xl bg-amber-50 p-3" [formGroup]="amendForm" (ngSubmit)="amendNote()">
                <p class="mb-2 text-xs font-semibold text-amber-800">Amend note (history is preserved)</p>
                <textarea class="mf-input mb-2" rows="2" placeholder="Updated assessment" formControlName="assessment"></textarea>
                <textarea class="mf-input mb-2" rows="2" placeholder="Updated treatment plan" formControlName="treatment_plan"></textarea>
                <input class="mf-input mb-2" placeholder="Reason for amendment (required for finalized notes)" formControlName="reason" />
                <div class="flex justify-end gap-2"><button type="button" class="mf-btn-ghost" (click)="amendingNoteId.set(null)">Cancel</button><button type="submit" class="mf-btn-primary">Save amendment</button></div>
              </form>
            }
          </div>

          <div class="grid gap-4 md:grid-cols-2">
            <div class="mf-card p-4">
              <p class="mb-3 text-sm font-semibold text-slate-800">Record vitals</p>
              <form class="grid grid-cols-2 gap-2" [formGroup]="vitalsForm" (ngSubmit)="saveVitals()">
                <div><label class="mf-label">BP systolic</label><input class="mf-input" type="number" formControlName="blood_pressure_systolic" /></div>
                <div><label class="mf-label">BP diastolic</label><input class="mf-input" type="number" formControlName="blood_pressure_diastolic" /></div>
                <div><label class="mf-label">Pulse</label><input class="mf-input" type="number" formControlName="pulse" /></div>
                <div><label class="mf-label">Temperature</label><input class="mf-input" type="number" step="0.1" formControlName="temperature" /></div>
                <div><label class="mf-label">Weight (kg)</label><input class="mf-input" type="number" step="0.1" formControlName="weight" /></div>
                <div><label class="mf-label">Height (cm)</label><input class="mf-input" type="number" step="0.1" formControlName="height" /></div>
                <div><label class="mf-label">Resp. rate</label><input class="mf-input" type="number" formControlName="respiratory_rate" /></div>
                <div><label class="mf-label">SpO₂ (%)</label><input class="mf-input" type="number" formControlName="oxygen_saturation" /></div>
                <button type="submit" class="mf-btn-secondary col-span-2" [disabled]="encounter()!.status !== 'in_progress'">Save vitals</button>
              </form>
            </div>

            <div class="mf-card p-4">
              <p class="mb-3 text-sm font-semibold text-slate-800">Diagnosis</p>
              <form class="space-y-2" [formGroup]="diagnosisForm" (ngSubmit)="saveDiagnosis()">
                <input class="mf-input" placeholder="Diagnosis name" formControlName="diagnosis_name" />
                <div class="grid grid-cols-2 gap-2">
                  <input class="mf-input" placeholder="ICD / code" formControlName="diagnosis_code" />
                  <select class="mf-input" formControlName="diagnosis_type"><option value="primary">Primary</option><option value="secondary">Secondary</option><option value="provisional">Provisional</option></select>
                </div>
                <input class="mf-input" placeholder="Notes" formControlName="notes" />
                <button type="submit" class="mf-btn-secondary w-full" [disabled]="encounter()!.status !== 'in_progress'">Add diagnosis</button>
              </form>
              <div class="mt-3 space-y-1">
                @for (diagnosis of encounter()!.diagnoses; track diagnosis.id) {
                  <div class="rounded-lg bg-slate-50 px-2 py-1.5 text-xs"><span class="font-medium">{{ diagnosis.diagnosis_name }}</span> <span class="text-slate-400">{{ diagnosis.diagnosis_code || '' }}</span></div>
                }
              </div>
            </div>
          </div>

          <div class="mf-card p-4">
            <div class="mb-3 flex items-center justify-between">
              <p class="text-sm font-semibold text-slate-800">Prescription</p>
              <button type="button" class="mf-btn-ghost px-2 py-1 text-xs" (click)="addRxItem()"><mat-icon class="text-[16px]">add</mat-icon> Add medicine</button>
            </div>
            <form [formGroup]="rxForm" (ngSubmit)="savePrescription()">
              <div formArrayName="items" class="space-y-2">
                @for (item of rxItems.controls; track item; let i = $index) {
                  <div class="rounded-xl border border-slate-200 p-2" [formGroupName]="i">
                    <div class="grid gap-2 md:grid-cols-6">
                      <div class="md:col-span-2">
                        @if (medicines().length) {
                          <select class="mf-input" formControlName="medicine_id" (change)="medicineSelected(i)">
                            <option value="">Free text medicine</option>
                            @for (medicine of medicines(); track medicine.id) { <option [value]="medicine.id">{{ medicine.name }}</option> }
                          </select>
                        }
                        <input class="mf-input mt-1" placeholder="Medicine name *" formControlName="medicine_name" />
                      </div>
                      <input class="mf-input" placeholder="Dosage *" formControlName="dosage" />
                      <input class="mf-input" placeholder="Frequency" formControlName="frequency" />
                      <input class="mf-input" placeholder="Duration" formControlName="duration" />
                      <input class="mf-input" type="number" min="1" placeholder="Qty" formControlName="quantity" />
                    </div>
                    <div class="mt-1 flex items-center gap-2">
                      <input class="mf-input" placeholder="Instructions (e.g. after food)" formControlName="instructions" />
                      <button type="button" class="mf-btn-ghost shrink-0 px-2 py-1 text-rose-600" [disabled]="rxItems.length === 1" (click)="removeRxItem(i)"><mat-icon class="text-[18px]">delete</mat-icon></button>
                    </div>
                  </div>
                }
              </div>
              <div class="mt-3 grid gap-2 md:grid-cols-2">
                <input class="mf-input" placeholder="General instructions" formControlName="instructions" />
                <label class="flex items-center gap-2 text-xs text-slate-600"><input type="checkbox" formControlName="released_to_patient" /> Release to patient portal</label>
              </div>
              <div class="mt-3 flex justify-end"><button type="submit" class="mf-btn-primary" [disabled]="saving()">Issue prescription</button></div>
            </form>
          </div>

          @if (labTests().length) {
            <div class="mf-card p-4">
              <p class="mb-2 text-sm font-semibold text-slate-800">Order laboratory tests</p>
              <div class="flex flex-wrap gap-1.5">
                @for (test of labTests(); track test.id) {
                  <button type="button" class="rounded-lg border px-2 py-1 text-xs" [class]="labSelected().includes(test.id) ? 'border-teal-600 bg-teal-50 text-teal-700' : 'border-slate-200 text-slate-600'" (click)="toggleLab(test.id)">
                    {{ test.name }} · {{ test.price }}
                  </button>
                }
              </div>
              <div class="mt-2 flex justify-end"><button type="button" class="mf-btn-secondary" [disabled]="!labSelected().length" (click)="orderLabs()">Create lab order ({{ labSelected().length }})</button></div>
            </div>
          }
        </div>
      </div>
    }
  `,
})
export class ConsultationPage implements OnInit {
  readonly id = input.required<string>();
  private readonly api = inject(ApiService);
  readonly auth = inject(AuthService);
  private readonly toast = inject(ToastService);
  private readonly router = inject(Router);
  private readonly fb = inject(FormBuilder);

  readonly encounter = signal<EncounterDetail | null>(null);
  readonly patient = signal<PatientDetail | null>(null);
  readonly labTests = signal<LabTest[]>([]);
  readonly medicines = signal<Medicine[]>([]);
  readonly labSelected = signal<string[]>([]);
  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly amendingNoteId = signal<string | null>(null);
  readonly today = todayIso();
  readonly formatDateTime = formatDateTime;
  readonly ageFrom = ageFrom;

  readonly vitalsForm = this.fb.nonNullable.group({
    blood_pressure_systolic: [null as number | null], blood_pressure_diastolic: [null as number | null],
    pulse: [null as number | null], temperature: [null as number | null], weight: [null as number | null],
    height: [null as number | null], respiratory_rate: [null as number | null], oxygen_saturation: [null as number | null],
  });
  readonly diagnosisForm = this.fb.nonNullable.group({
    diagnosis_name: ['', Validators.required], diagnosis_code: [''], diagnosis_type: ['primary'], notes: [''],
  });
  readonly noteForm = this.fb.nonNullable.group({
    chief_complaint: [''], history_of_present_illness: [''], examination: [''], assessment: [''],
    treatment_plan: [''], follow_up_date: [''], status: ['finalized'],
  });
  readonly amendForm = this.fb.nonNullable.group({ assessment: [''], treatment_plan: [''], reason: [''] });
  readonly rxForm = this.fb.nonNullable.group({
    instructions: [''], released_to_patient: [false],
    items: this.fb.array([this.rxItemGroup()]),
  });

  constructor() {
    this.loadCatalogues();
  }

  ngOnInit(): void {
    this.api
      .get<EncounterDetail>(`/encounters/${this.id()}`)
      .pipe(
        switchMap((encounter) =>
          forkJoin({
            encounter: this.api.get<EncounterDetail>(`/encounters/${this.id()}`),
            patient: this.api.get<PatientDetail>(`/patients/${encounter.patient_id}`),
          }),
        ),
      )
      .subscribe({
        next: ({ encounter, patient }) => {
          this.encounter.set(encounter);
          this.patient.set(patient);
          this.loading.set(false);
        },
        error: () => this.loading.set(false),
      });
  }

  private loadCatalogues(): void {
    if (this.auth.hasModule('laboratory') && this.auth.can('laboratory.read')) {
      this.api.get<LabTest[]>('/laboratory/tests').subscribe({ next: (tests) => this.labTests.set(tests), error: () => undefined });
    }
    if (this.auth.hasModule('pharmacy') && this.auth.can('pharmacy.read')) {
      this.api.get<{ items: Medicine[] }>('/pharmacy/medicines', { size: 100 }).subscribe({ next: (page) => this.medicines.set(page.items), error: () => undefined });
    }
  }

  get rxItems(): FormArray {
    return this.rxForm.controls.items;
  }

  private rxItemGroup() {
    return this.fb.nonNullable.group({
      medicine_id: [''], medicine_name: ['', Validators.required], dosage: ['', Validators.required],
      frequency: [''], duration: [''], quantity: [1, [Validators.required, Validators.min(1)]], instructions: [''],
    });
  }

  addRxItem(): void {
    this.rxForm.controls.items.push(this.rxItemGroup());
  }

  removeRxItem(index: number): void {
    if (this.rxForm.controls.items.length > 1) this.rxForm.controls.items.removeAt(index);
  }

  medicineSelected(index: number): void {
    const group = this.rxForm.controls.items.at(index);
    const medicine = this.medicines().find((m) => m.id === group.controls.medicine_id.value);
    if (medicine) group.controls.medicine_name.setValue(medicine.name);
  }

  saveVitals(): void {
    this.api.post(`/encounters/${this.id()}/vitals`, this.vitalsForm.getRawValue()).subscribe(() => {
      this.toast.success('Vitals recorded');
      this.reloadEncounter();
    });
  }

  saveDiagnosis(): void {
    if (this.diagnosisForm.invalid) return;
    this.api.post(`/encounters/${this.id()}/diagnoses`, this.diagnosisForm.getRawValue()).subscribe(() => {
      this.diagnosisForm.reset({ diagnosis_type: 'primary' });
      this.toast.success('Diagnosis added');
      this.reloadEncounter();
    });
  }

  saveNote(): void {
    this.api.post(`/encounters/${this.id()}/notes`, this.noteForm.getRawValue()).subscribe(() => {
      this.toast.success('Clinical note saved');
      this.reloadEncounter();
    });
  }

  startAmendment(noteId: string): void {
    this.amendingNoteId.set(noteId);
    this.amendForm.reset();
  }

  amendNote(): void {
    const noteId = this.amendingNoteId();
    if (!noteId) return;
    this.api.patch(`/encounters/${this.id()}/notes/${noteId}`, this.amendForm.getRawValue()).subscribe(() => {
      this.toast.success('Note amended with version history');
      this.amendingNoteId.set(null);
      this.reloadEncounter();
    });
  }

  savePrescription(): void {
    if (this.rxForm.invalid) return;
    this.saving.set(true);
    const raw = this.rxForm.getRawValue();
    const payload = {
      patient_id: this.encounter()!.patient_id,
      encounter_id: this.id(),
      instructions: raw.instructions,
      released_to_patient: raw.released_to_patient,
      items: raw.items.map((item) => ({ ...item, medicine_id: item.medicine_id || null })),
    };
    this.api.post('/prescriptions', payload).subscribe({
      next: () => {
        this.saving.set(false);
        this.toast.success('Prescription issued');
        this.rxForm.reset();
        this.rxForm.controls.items.clear();
        this.rxForm.controls.items.push(this.rxItemGroup());
        this.reloadEncounter();
      },
      error: () => this.saving.set(false),
    });
  }

  toggleLab(testId: string): void {
    const selected = this.labSelected();
    this.labSelected.set(selected.includes(testId) ? selected.filter((id) => id !== testId) : [...selected, testId]);
  }

  orderLabs(): void {
    this.api.post('/laboratory/orders', {
      patient_id: this.encounter()!.patient_id, encounter_id: this.id(), doctor_id: this.encounter()!.doctor_id,
      test_ids: this.labSelected(),
    }).subscribe(() => {
      this.toast.success('Lab order created');
      this.labSelected.set([]);
      this.reloadEncounter();
    });
  }

  completeEncounter(): void {
    this.api.patch(`/encounters/${this.id()}`, { status: 'completed' }).subscribe(() => {
      this.toast.success('Encounter completed');
      this.reloadEncounter();
    });
  }

  openPdf(path: string): void {
    this.api.download(path).subscribe((blob) => {
      const url = URL.createObjectURL(blob);
      window.open(url, '_blank');
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    });
  }

  private reloadEncounter(): void {
    this.api.get<EncounterDetail>(`/encounters/${this.id()}`).subscribe((encounter) => this.encounter.set(encounter));
  }
}
