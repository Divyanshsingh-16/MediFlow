import { Component, computed, input, output } from '@angular/core';

@Component({
  selector: 'ui-page-header',
  template: `
    <div class="mb-5 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 class="text-xl font-bold tracking-tight text-slate-900 md:text-2xl">{{ title() }}</h1>
        @if (subtitle()) {
          <p class="mt-1 text-sm text-slate-500">{{ subtitle() }}</p>
        }
      </div>
      <div class="flex flex-wrap items-center gap-2"><ng-content /></div>
    </div>
  `,
})
export class PageHeader {
  readonly title = input.required<string>();
  readonly subtitle = input<string>('');
}

@Component({
  selector: 'ui-stat-card',
  template: `
    <div class="mf-card flex items-start gap-3 p-4">
      <div class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl" [class]="toneClasses()">
        <span class="material-icons text-[20px]">{{ icon() }}</span>
      </div>
      <div class="min-w-0">
        <p class="truncate text-xs font-medium uppercase tracking-wide text-slate-500">{{ label() }}</p>
        <p class="mt-1 text-xl font-bold text-slate-900">{{ value() }}</p>
        @if (hint()) {
          <p class="mt-0.5 text-xs text-slate-400">{{ hint() }}</p>
        }
      </div>
    </div>
  `,
})
export class StatCard {
  readonly label = input.required<string>();
  readonly value = input.required<string | number>();
  readonly icon = input<string>('insights');
  readonly hint = input<string>('');
  readonly tone = input<'teal' | 'blue' | 'amber' | 'rose' | 'violet' | 'slate'>('teal');

  readonly toneClasses = computed(() => {
    const tones: Record<string, string> = {
      teal: 'bg-teal-50 text-teal-700',
      blue: 'bg-sky-50 text-sky-700',
      amber: 'bg-amber-50 text-amber-700',
      rose: 'bg-rose-50 text-rose-700',
      violet: 'bg-violet-50 text-violet-700',
      slate: 'bg-slate-100 text-slate-700',
    };
    return tones[this.tone()] ?? tones['teal'];
  });
}

@Component({
  selector: 'ui-status-badge',
  template: `<span class="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold" [class]="classes()">{{ label() }}</span>`,
})
export class StatusBadge {
  readonly status = input.required<string>();

  readonly label = computed(() => this.status().replaceAll('_', ' '));
  readonly classes = computed(() => {
    const value = this.status().toLowerCase();
    if (['active', 'completed', 'paid', 'verified', 'approved', 'dispensed', 'available', 'released', 'given'].includes(value))
      return 'bg-emerald-50 text-emerald-700';
    if (['pending', 'pending_verification', 'requested', 'partially_paid', 'in_progress', 'waiting', 'called', 'trialing'].includes(value))
      return 'bg-amber-50 text-amber-700';
    if (['cancelled', 'rejected', 'failed', 'expired', 'suspended', 'skipped', 'no_show', 'refunded'].includes(value))
      return 'bg-rose-50 text-rose-700';
    if (['booked', 'checked_in', 'issued', 'ordered', 'sample_collected', 'occupied', 'admitted'].includes(value))
      return 'bg-sky-50 text-sky-700';
    return 'bg-slate-100 text-slate-600';
  });
}

@Component({
  selector: 'ui-empty-state',
  template: `
    <div class="flex flex-col items-center justify-center px-6 py-12 text-center">
      <span class="material-icons mb-2 text-3xl text-slate-300">{{ icon() }}</span>
      <p class="text-sm font-semibold text-slate-700">{{ title() }}</p>
      <p class="mt-1 max-w-sm text-xs text-slate-400">{{ message() }}</p>
      <div class="mt-3"><ng-content /></div>
    </div>
  `,
})
export class EmptyState {
  readonly title = input('Nothing here yet');
  readonly message = input('New records will appear here.');
  readonly icon = input<string>('inbox');
}

@Component({
  selector: 'ui-spinner',
  template: `<div class="flex items-center justify-center py-8"><div class="h-6 w-6 animate-spin rounded-full border-2 border-teal-600 border-t-transparent"></div></div>`,
})
export class Spinner {}

@Component({
  selector: 'ui-pager',
  template: `
    <div class="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 px-3 py-2 text-xs text-slate-500">
      <span>{{ total() }} records</span>
      <div class="flex items-center gap-1">
        <button type="button" class="mf-btn-ghost px-2 py-1" [disabled]="page() <= 1" (click)="pageChange.emit(page() - 1)">Prev</button>
        <span class="px-2">Page {{ page() }} of {{ pages() }}</span>
        <button type="button" class="mf-btn-ghost px-2 py-1" [disabled]="page() >= pages()" (click)="pageChange.emit(page() + 1)">Next</button>
      </div>
    </div>
  `,
})
export class Pager {
  readonly page = input.required<number>();
  readonly pages = input.required<number>();
  readonly total = input.required<number>();
  readonly pageChange = output<number>();
}

@Component({
  selector: 'ui-tabs',
  template: `
    <div class="flex flex-wrap gap-1 border-b border-slate-200">
      @for (tab of tabs(); track tab.key) {
        <button
          type="button"
          class="border-b-2 px-3 py-2 text-sm font-medium transition"
          [class]="active() === tab.key ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-700'"
          (click)="tabChange.emit(tab.key)"
        >
          {{ tab.label }}
        </button>
      }
    </div>
  `,
})
export class Tabs {
  readonly tabs = input.required<{ key: string; label: string }[]>();
  readonly active = input.required<string>();
  readonly tabChange = output<string>();
}
