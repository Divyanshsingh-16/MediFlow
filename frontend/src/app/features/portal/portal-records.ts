import { Component, inject, signal } from '@angular/core';
import { MatIconModule } from '@angular/material/icon';
import { forkJoin } from 'rxjs';

import { ApiService } from '../../core/api.service';
import { Invoice, Prescription } from '../../core/models';
import { ToastService } from '../../core/toast.service';
import { formatDate, formatDateTime, inr } from '../../shared/format';
import { EmptyState, Spinner, StatusBadge, Tabs } from '../../shared/ui';

interface PortalReport { result_id: string; order_number: string; test_name: string; result_value: string; result_unit?: string | null; reference_range?: string | null; interpretation?: string | null; verified_at?: string | null; }
interface PortalDocument { id: string; document_type: string; original_filename: string; size_bytes?: number | null; created_at: string; }

@Component({
  selector: 'app-portal-records',
  imports: [MatIconModule, StatusBadge, EmptyState, Spinner, Tabs],
  template: `
    <div class="mb-4"><h1 class="text-xl font-bold">My records</h1><p class="text-sm text-slate-500">Only records released to you by the hospital are shown here.</p></div>
    <div class="mf-card overflow-hidden">
      <div class="px-3 pt-2"><ui-tabs [tabs]="tabs" [active]="tab()" (tabChange)="tab.set($event)" /></div>
      <div class="p-4">
        @switch (tab()) {
          @case ('prescriptions') {
            @for (rx of prescriptions(); track rx.id) {
              <div class="mb-2 rounded-xl border border-slate-200 p-3">
                <div class="flex items-center justify-between"><p class="text-sm font-semibold">{{ rx.prescription_number }}</p><ui-status-badge [status]="rx.status" /></div>
                <p class="text-[11px] text-slate-400">{{ rx.doctor_name }} · {{ formatDateTime(rx.created_at) }}</p>
                <ul class="mt-2 space-y-1">@for (item of rx.items; track item.id) { <li class="text-xs text-slate-600">{{ item.medicine_name }} · {{ item.dosage }} · {{ item.frequency || '' }} · {{ item.duration || '' }}</li> }</ul>
                @if (rx.instructions) { <p class="mt-2 rounded-lg bg-slate-50 p-2 text-xs text-slate-600">{{ rx.instructions }}</p> }
              </div>
            } @empty { <ui-empty-state title="No prescriptions" message="Prescriptions released by your doctor will appear here." icon="medication" /> }
          }
          @case ('lab') {
            @for (report of reports(); track report.result_id) {
              <div class="mb-2 rounded-xl border border-slate-200 p-3">
                <div class="flex items-center justify-between"><p class="text-sm font-semibold">{{ report.test_name }}</p><span class="text-[11px] text-slate-400">{{ formatDate(report.verified_at) }}</span></div>
                <p class="mt-1 text-lg font-bold text-teal-700">{{ report.result_value }} <span class="text-xs font-normal text-slate-400">{{ report.result_unit || '' }}</span></p>
                <p class="text-[11px] text-slate-400">Reference: {{ report.reference_range || '-' }} · Order {{ report.order_number }}</p>
                @if (report.interpretation) { <p class="text-xs text-slate-600">{{ report.interpretation }}</p> }
              </div>
            } @empty { <ui-empty-state title="No lab reports" message="Verified reports released to you will appear here." icon="science" /> }
          }
          @case ('invoices') {
            @for (invoice of invoices(); track invoice.id) {
              <div class="mb-2 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 p-3">
                <div><p class="text-sm font-semibold">{{ invoice.invoice_number }}</p><p class="text-[11px] text-slate-400">{{ formatDate(invoice.invoice_date) }} · {{ invoice.items.length }} charges</p></div>
                <div class="text-right"><p class="text-sm font-bold">{{ inr(invoice.total_amount) }}</p><p class="text-[11px] text-slate-400">Balance {{ inr(invoice.balance_amount) }}</p></div>
                <ui-status-badge [status]="invoice.status" />
              </div>
            } @empty { <ui-empty-state title="No invoices" message="Bills raised by the hospital will appear here." icon="receipt_long" /> }
          }
          @case ('documents') {
            @for (document of documents(); track document.id) {
              <div class="mb-2 flex items-center justify-between rounded-xl border border-slate-200 p-3">
                <div class="flex items-center gap-2"><mat-icon class="text-slate-400">description</mat-icon><div><p class="text-xs font-medium">{{ document.original_filename }}</p><p class="text-[10px] text-slate-400">{{ document.document_type }} · {{ formatDate(document.created_at) }}</p></div></div>
                <button type="button" class="mf-btn-ghost px-2 py-1 text-xs" (click)="download(document.id)">Download</button>
              </div>
            } @empty { <ui-empty-state title="No documents" message="Documents shared by the hospital will appear here." icon="folder" /> }
          }
        }
      </div>
    </div>
  `,
})
export class PortalRecordsPage {
  private readonly api = inject(ApiService);
  private readonly toast = inject(ToastService);
  readonly tab = signal('prescriptions');
  readonly tabs = [
    { key: 'prescriptions', label: 'Prescriptions' }, { key: 'lab', label: 'Lab reports' },
    { key: 'invoices', label: 'Invoices' }, { key: 'documents', label: 'Documents' },
  ];
  readonly prescriptions = signal<Prescription[]>([]);
  readonly reports = signal<PortalReport[]>([]);
  readonly invoices = signal<Invoice[]>([]);
  readonly documents = signal<PortalDocument[]>([]);
  readonly formatDate = formatDate;
  readonly formatDateTime = formatDateTime;
  readonly inr = inr;
  loading = signal(true);

  constructor() {
    forkJoin({
      prescriptions: this.api.get<Prescription[]>('/portal/prescriptions'),
      reports: this.api.get<PortalReport[]>('/portal/lab-reports'),
      invoices: this.api.get<Invoice[]>('/portal/invoices'),
      documents: this.api.get<PortalDocument[]>('/portal/documents'),
    }).subscribe({
      next: (data) => {
        this.prescriptions.set(data.prescriptions);
        this.reports.set(data.reports);
        this.invoices.set(data.invoices);
        this.documents.set(data.documents);
        this.loading.set(false);
      },
      error: () => this.loading.set(false),
    });
  }

  download(documentId: string): void {
    this.api.get<{ url: string }>(`/portal/documents/${documentId}/download-url`).subscribe(({ url }) => {
      this.api.download(url.replace('/api/v1', '')).subscribe((blob) => {
        const objectUrl = URL.createObjectURL(blob);
        const anchor = document.createElement('a');
        anchor.href = objectUrl;
        anchor.download = 'document';
        anchor.click();
        URL.revokeObjectURL(objectUrl);
        this.toast.success('Document downloaded');
      });
    });
  }
}
