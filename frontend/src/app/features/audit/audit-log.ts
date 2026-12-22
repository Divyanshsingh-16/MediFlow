import { JsonPipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { ApiService } from '../../core/api.service';
import { AuditLog, Page } from '../../core/models';
import { formatDateTime } from '../../shared/format';
import { EmptyState, PageHeader, Pager, Spinner } from '../../shared/ui';

@Component({
  selector: 'app-audit-log',
  imports: [JsonPipe, PageHeader, Pager, Spinner, EmptyState],
  template: `
    <ui-page-header title="Audit Logs" subtitle="Append-only record of sensitive actions in this organization." />
    <div class="mf-card overflow-hidden">
      <div class="flex flex-wrap items-center gap-2 border-b border-slate-100 p-3">
        <input class="mf-input w-56" placeholder="Filter by action (e.g. payment)" [value]="action()" (input)="action.set($any($event.target).value)" (keyup.enter)="load(1)" />
        <input class="mf-input w-44" placeholder="Resource type" [value]="resourceType()" (input)="resourceType.set($any($event.target).value)" (keyup.enter)="load(1)" />
        <button type="button" class="mf-btn-secondary" (click)="load(1)">Filter</button>
      </div>
      @if (loading()) {
        <ui-spinner />
      } @else if (logs().length === 0) {
        <ui-empty-state title="No audit entries" message="Sensitive actions will be recorded here." icon="history" />
      } @else {
        <div class="overflow-x-auto">
          <table class="mf-table">
            <thead><tr><th>When</th><th>Action</th><th>Resource</th><th>Actor</th><th>IP</th><th>Metadata</th></tr></thead>
            <tbody>
              @for (log of logs(); track log.id) {
                <tr>
                  <td class="whitespace-nowrap text-xs">{{ formatDateTime(log.created_at) }}</td>
                  <td class="font-medium">{{ log.action }}</td>
                  <td class="text-xs">{{ log.resource_type || '-' }}<p class="text-[10px] text-slate-400">{{ log.resource_id ? log.resource_id.slice(0, 8) : '' }}</p></td>
                  <td class="font-mono text-[10px]">{{ log.actor_user_id ? log.actor_user_id.slice(0, 8) : 'system' }}</td>
                  <td class="text-xs">{{ log.ip_address || '-' }}</td>
                  <td class="max-w-64 truncate text-[11px] text-slate-500">{{ log.metadata_json ? (log.metadata_json | json).slice(0, 80) : '-' }}</td>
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
export class AuditLogPage {
  private readonly api = inject(ApiService);
  readonly logs = signal<AuditLog[]>([]);
  readonly loading = signal(true);
  readonly page = signal(1);
  readonly pages = signal(1);
  readonly total = signal(0);
  readonly action = signal('');
  readonly resourceType = signal('');
  readonly formatDateTime = formatDateTime;

  constructor() {
    this.load(1);
  }

  load(page = 1): void {
    this.loading.set(true);
    this.api.get<Page<AuditLog>>('/audit-logs', {
      page, size: 20, action: this.action() || undefined, resource_type: this.resourceType() || undefined,
    }).subscribe({
      next: (result) => {
        this.logs.set(result.items); this.page.set(result.page); this.pages.set(result.pages); this.total.set(result.total);
        this.loading.set(false);
      },
      error: () => this.loading.set(false),
    });
  }
}
