import { Component, computed, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';
import { RouterLink } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { Admission, Bed, Branch, Doctor, Page, Patient, Room, Ward } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { formatDate, formatDateTime, todayIso } from '../../shared/format';
import { EmptyState, PageHeader, Spinner, StatusBadge, Tabs } from '../../shared/ui';

interface BedAvailability { bed_id: string; bed_number: string; room_number: string; ward_name: string; ward_id: string; status: string; }

@Component({
  selector: 'app-ipd-board',
  imports: [ReactiveFormsModule, RouterLink, MatIconModule, PageHeader, StatusBadge, EmptyState, Spinner, Tabs],
  template: `
    <ui-page-header title="IPD & Beds" subtitle="Inpatient admissions, bed occupancy and nursing operations." />

    <div class="mf-card overflow-hidden">
      <div class="px-3 pt-2"><ui-tabs [tabs]="tabs" [active]="tab()" (tabChange)="tab.set($event)" /></div>

      @switch (tab()) {
        @case ('board') {
          <div class="p-4">
            @if (admittingBed()) {
              <form class="mb-4 rounded-xl border border-teal-200 bg-teal-50/50 p-3" [formGroup]="admitForm" (ngSubmit)="admit()">
                <div class="mb-2 flex items-center justify-between">
                  <p class="text-sm font-semibold text-teal-900">Admit to {{ admittingBed()!.ward_name }} · Bed {{ admittingBed()!.bed_number }}</p>
                  <button type="button" (click)="admittingBed.set(null)"><mat-icon class="text-[18px] text-slate-500">close</mat-icon></button>
                </div>
                <div class="grid gap-2 md:grid-cols-4">
                  <select class="mf-input" formControlName="patient_id"><option value="">Patient</option>@for (patient of patients(); track patient.id) { <option [value]="patient.id">{{ patient.first_name }} {{ patient.last_name }}</option> }</select>
                  <select class="mf-input" formControlName="attending_doctor_id"><option value="">Attending doctor</option>@for (doctor of doctors(); track doctor.id) { <option [value]="doctor.id">{{ doctor.full_name }}</option> }</select>
                  <input class="mf-input" placeholder="Admission reason" formControlName="admission_reason" />
                  <input class="mf-input" type="date" [min]="today" formControlName="expected_discharge_date" />
                </div>
                <div class="mt-2 flex justify-end"><button type="submit" class="mf-btn-primary" [disabled]="admitForm.invalid || saving()">Admit patient</button></div>
              </form>
            }

            @if (loading()) { <ui-spinner /> } @else {
              @for (group of bedsByWard(); track group[0]) {
                <div class="mb-4">
                  <p class="mb-2 text-xs font-bold uppercase tracking-wide text-slate-400">{{ group[0] }}</p>
                  <div class="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-5">
                    @for (bed of group[1]; track bed.id) {
                      <div class="rounded-xl border p-3" [class]="bed.status === 'available' ? 'border-emerald-200 bg-emerald-50/40' : 'border-rose-200 bg-rose-50/40'">
                        <div class="flex items-center justify-between"><p class="text-xs font-bold text-slate-600">Bed {{ bed.bed_number }}</p><span class="h-2 w-2 rounded-full" [class]="bed.status === 'available' ? 'bg-emerald-500' : 'bg-rose-500'"></span></div>
                        <p class="text-[10px] text-slate-400">Room {{ bed.room_number }}</p>
                        @if (bed.current_patient_name) { <p class="mt-1 truncate text-xs font-medium text-slate-700">{{ bed.current_patient_name }}</p> }
                        @if (bed.status === 'available') {
                          <button type="button" class="mt-1 text-[11px] font-semibold text-teal-700" (click)="beginAdmission(bed)">Admit</button>
                        } @else if (bed.current_admission_id) {
                          <a class="mt-1 block text-[11px] font-semibold text-teal-700" [routerLink]="['/ipd/admissions', bed.current_admission_id]">Open stay</a>
                        }
                      </div>
                    }
                  </div>
                </div>
              } @empty {
                <ui-empty-state title="No beds configured" message="Create wards, rooms and beds in the Wards & beds tab." icon="bed" />
              }
            }
          </div>
        }

        @case ('admissions') {
          <div class="p-4">
            <div class="mb-2 flex items-center gap-2">
              <select class="mf-input w-44" [value]="admissionStatus()" (change)="admissionStatus.set($any($event.target).value); loadAdmissions()">
                <option value="">All</option><option value="admitted">Admitted</option><option value="discharged">Discharged</option>
              </select>
              <button type="button" class="mf-btn-ghost" (click)="loadAdmissions()"><mat-icon class="text-[18px]">refresh</mat-icon></button>
            </div>
            <div class="overflow-x-auto rounded-xl border border-slate-200">
              <table class="mf-table">
                <thead><tr><th>Admission</th><th>Patient</th><th>Doctor</th><th>Bed</th><th>Admitted</th><th>Status</th><th></th></tr></thead>
                <tbody>
                  @for (admission of admissions(); track admission.id) {
                    <tr>
                      <td class="font-mono text-xs">{{ admission.admission_number }}</td>
                      <td class="font-medium">{{ admission.patient_name }}</td>
                      <td>{{ admission.doctor_name }}</td>
                      <td class="text-xs">{{ admission.ward_name || '-' }} / {{ admission.bed_number || '-' }}</td>
                      <td>{{ formatDate(admission.admission_date) }}</td>
                      <td><ui-status-badge [status]="admission.status" /></td>
                      <td class="text-right"><a class="text-xs font-semibold text-teal-700" [routerLink]="['/ipd/admissions', admission.id]">Open</a></td>
                    </tr>
                  } @empty {
                    <tr><td colspan="7" class="py-8 text-center text-xs text-slate-400">No admissions.</td></tr>
                  }
                </tbody>
              </table>
            </div>
          </div>
        }

        @case ('setup') {
          <div class="grid gap-4 p-4 lg:grid-cols-3">
            <div class="rounded-xl border border-slate-200 p-3">
              <p class="mb-2 text-sm font-semibold">Wards</p>
              <form class="space-y-2" [formGroup]="wardForm" (ngSubmit)="addWard()">
                <select class="mf-input" formControlName="branch_id">@for (branch of branches(); track branch.id) { <option [value]="branch.id">{{ branch.name }}</option> }</select>
                <input class="mf-input" placeholder="Ward name" formControlName="name" />
                <div class="grid grid-cols-2 gap-2"><input class="mf-input" placeholder="Type" formControlName="ward_type" /><input class="mf-input" placeholder="Floor" formControlName="floor" /></div>
                <button type="submit" class="mf-btn-secondary w-full" [disabled]="wardForm.invalid">Add ward</button>
              </form>
              <div class="mt-3 space-y-1">
                @for (ward of wards(); track ward.id) {
                  <button type="button" class="flex w-full items-center justify-between rounded-lg px-2 py-1.5 text-left text-xs hover:bg-slate-50" [class.bg-teal-50]="selectedWardId() === ward.id" (click)="selectedWardId.set(ward.id); selectedRoomId.set(null)">
                    <span class="font-medium">{{ ward.name }}</span><span class="text-slate-400">{{ ward.floor || '' }}</span>
                  </button>
                }
              </div>
            </div>

            <div class="rounded-xl border border-slate-200 p-3">
              <p class="mb-2 text-sm font-semibold">Rooms</p>
              @if (!selectedWardId()) { <p class="text-xs text-slate-400">Select a ward.</p> } @else {
                <form class="mb-2 space-y-2" [formGroup]="roomForm" (ngSubmit)="addRoom()">
                  <input class="mf-input" placeholder="Room number" formControlName="room_number" />
                  <div class="grid grid-cols-2 gap-2"><input class="mf-input" placeholder="Type" formControlName="room_type" /><input class="mf-input" type="number" min="1" placeholder="Capacity" formControlName="capacity" /></div>
                  <button type="submit" class="mf-btn-secondary w-full" [disabled]="roomForm.invalid">Add room</button>
                </form>
                @for (room of roomsForWard(); track room.id) {
                  <button type="button" class="flex w-full items-center justify-between rounded-lg px-2 py-1.5 text-left text-xs hover:bg-slate-50" [class.bg-teal-50]="selectedRoomId() === room.id" (click)="selectedRoomId.set(room.id)">
                    <span class="font-medium">Room {{ room.room_number }}</span><span class="text-slate-400">{{ room.capacity }} beds</span>
                  </button>
                }
              }
            </div>

            <div class="rounded-xl border border-slate-200 p-3">
              <p class="mb-2 text-sm font-semibold">Beds</p>
              @if (!selectedRoomId()) { <p class="text-xs text-slate-400">Select a room.</p> } @else {
                <form class="mb-2 flex gap-2" [formGroup]="bedForm" (ngSubmit)="addBed()">
                  <input class="mf-input" placeholder="Bed number" formControlName="bed_number" />
                  <button type="submit" class="mf-btn-secondary shrink-0" [disabled]="bedForm.invalid">Add</button>
                </form>
                <div class="flex flex-wrap gap-1">
                  @for (bed of bedsForRoom(); track bed.id) {
                    <span class="rounded-lg border px-2 py-1 text-[11px]">{{ bed.bed_number }} · {{ bed.status }}</span>
                  }
                </div>
              }
            </div>
          </div>
        }
      }
    </div>
  `,
})
export class IpdBoardPage {
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  private readonly fb = inject(FormBuilder);

  readonly tabs = [{ key: 'board', label: 'Bed board' }, { key: 'admissions', label: 'Admissions' }, { key: 'setup', label: 'Wards & beds' }];
  readonly tab = signal('board');
  readonly loading = signal(true);
  readonly saving = signal(false);
  readonly wards = signal<Ward[]>([]);
  readonly rooms = signal<Room[]>([]);
  readonly beds = signal<Bed[]>([]);
  readonly admissions = signal<Admission[]>([]);
  readonly doctors = signal<Doctor[]>([]);
  readonly patients = signal<Patient[]>([]);
  readonly branches = signal<Branch[]>([]);
  readonly admittingBed = signal<BedAvailability | null>(null);
  readonly selectedWardId = signal<string | null>(null);
  readonly selectedRoomId = signal<string | null>(null);
  readonly admissionStatus = signal('');
  readonly today = todayIso();
  readonly formatDate = formatDate;
  readonly formatDateTime = formatDateTime;

  readonly bedsByWard = computed(() => {
    const groups: Record<string, Bed[]> = {};
    for (const bed of this.beds()) (groups[bed.ward_name] ??= []).push(bed);
    return Object.entries(groups);
  });
  readonly roomsForWard = computed(() => this.rooms().filter((room) => room.ward_id === this.selectedWardId()));
  readonly bedsForRoom = computed(() => this.beds().filter((bed) => bed.room_id === this.selectedRoomId()));

  readonly admitForm = this.fb.nonNullable.group({
    patient_id: ['', Validators.required], attending_doctor_id: ['', Validators.required],
    admission_reason: [''], expected_discharge_date: [''],
  });
  readonly wardForm = this.fb.nonNullable.group({ branch_id: ['', Validators.required], name: ['', Validators.required], ward_type: [''], floor: [''] });
  readonly roomForm = this.fb.nonNullable.group({ room_number: ['', Validators.required], room_type: [''], capacity: [1, [Validators.required, Validators.min(1)]] });
  readonly bedForm = this.fb.nonNullable.group({ bed_number: ['', Validators.required] });

  constructor() {
    this.loadBoard();
    this.loadAdmissions();
    this.api.get<Page<Doctor>>('/doctors', { size: 100, active_only: true }).subscribe((page) => this.doctors.set(page.items));
    this.api.get<Page<Patient>>('/patients', { size: 100 }).subscribe((page) => this.patients.set(page.items));
    this.api.get<Branch[]>('/organizations/current/branches').subscribe((branches) => {
      this.branches.set(branches);
      if (branches.length) this.wardForm.patchValue({ branch_id: branches[0].id });
    });
    this.api.get<Room[]>('/rooms').subscribe((rooms) => this.rooms.set(rooms));
  }

  loadBoard(): void {
    this.loading.set(true);
    this.api.get<Ward[]>('/wards').subscribe((wards) => this.wards.set(wards));
    this.api.get<Bed[]>('/beds').subscribe({
      next: (beds) => { this.beds.set(beds); this.loading.set(false); },
      error: () => this.loading.set(false),
    });
    this.api.get<Room[]>('/rooms').subscribe((rooms) => this.rooms.set(rooms));
  }

  loadAdmissions(): void {
    this.api.get<Page<Admission>>('/admissions', { size: 50, status: this.admissionStatus() || undefined }).subscribe((page) => this.admissions.set(page.items));
  }

  beginAdmission(bed: Bed): void {
    this.admittingBed.set({ bed_id: bed.id, bed_number: bed.bed_number, room_number: bed.room_number, ward_name: bed.ward_name, ward_id: bed.ward_id, status: bed.status });
  }

  admit(): void {
    if (this.admitForm.invalid || !this.admittingBed()) return;
    this.saving.set(true);
    const raw = this.admitForm.getRawValue();
    this.api.post('/admissions', {
      branch_id: this.branches()[0]?.id, patient_id: raw.patient_id, attending_doctor_id: raw.attending_doctor_id,
      bed_id: this.admittingBed()!.bed_id, admission_reason: raw.admission_reason || null,
      expected_discharge_date: raw.expected_discharge_date || null, admission_type: 'planned',
    }).subscribe({
      next: () => {
        this.saving.set(false); this.admittingBed.set(null); this.admitForm.reset();
        this.toast.success('Patient admitted');
        this.loadBoard(); this.loadAdmissions();
      },
      error: () => this.saving.set(false),
    });
  }

  addWard(): void {
    if (this.wardForm.invalid) return;
    this.api.post('/wards', this.wardForm.getRawValue()).subscribe(() => { this.toast.success('Ward created'); this.wardForm.patchValue({ name: '', ward_type: '', floor: '' }); this.loadBoard(); });
  }

  addRoom(): void {
    if (this.roomForm.invalid || !this.selectedWardId()) return;
    this.api.post('/rooms', { ward_id: this.selectedWardId(), ...this.roomForm.getRawValue() }).subscribe(() => {
      this.toast.success('Room created'); this.roomForm.reset({ capacity: 1 });
      this.api.get<Room[]>('/rooms').subscribe((rooms) => this.rooms.set(rooms));
    });
  }

  addBed(): void {
    if (this.bedForm.invalid || !this.selectedRoomId()) return;
    this.api.post('/beds', { room_id: this.selectedRoomId(), ...this.bedForm.getRawValue() }).subscribe(() => {
      this.toast.success('Bed created'); this.bedForm.reset();
      this.loadBoard();
    });
  }
}
