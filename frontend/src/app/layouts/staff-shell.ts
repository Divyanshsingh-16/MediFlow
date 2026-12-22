import { Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatMenuModule } from '@angular/material/menu';
import { NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { Subject, debounceTime, distinctUntilChanged, filter, of, switchMap } from 'rxjs';

import { ApiService } from '../core/api.service';
import { AuthService } from '../core/auth.service';
import { BranchContextService } from '../core/branch-context.service';
import { NotificationItem, Page, Patient } from '../core/models';
import { ToastService } from '../core/toast.service';
import { STAFF_NAV } from '../shared/nav';

@Component({
  selector: 'app-staff-shell',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, MatIconModule, MatMenuModule, MatButtonModule],
  template: `
    <div class="flex min-h-screen bg-slate-50">
      <!-- Desktop sidebar -->
      <aside
        class="sticky top-0 hidden h-screen shrink-0 flex-col border-r border-slate-200 bg-white transition-all duration-200 lg:flex"
        [style.width]="collapsed() ? '76px' : '256px'"
      >
        <div class="flex h-16 items-center gap-2.5 border-b border-slate-100 px-4">
          <div class="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-teal-700 text-white">
            <mat-icon class="text-[20px]">local_hospital</mat-icon>
          </div>
          @if (!collapsed()) {
            <div class="min-w-0">
              <p class="truncate text-sm font-extrabold tracking-tight text-slate-900">MediFlow</p>
              <p class="truncate text-[10px] uppercase tracking-widest text-teal-600">Hospital suite</p>
            </div>
          }
        </div>

        <nav class="flex-1 overflow-y-auto px-2 py-3">
          @for (section of navSections(); track section.title) {
            <div class="mb-4">
              @if (!collapsed()) {
                <p class="mb-1 px-3 text-[10px] font-bold uppercase tracking-widest text-slate-400">{{ section.title }}</p>
              }
              @for (item of section.items; track item.route) {
                <a
                  [routerLink]="item.route"
                  routerLinkActive="bg-teal-50 text-teal-800"
                  class="mb-0.5 flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-50 hover:text-slate-900"
                  [title]="collapsed() ? item.label : ''"
                >
                  <mat-icon class="text-[20px]">{{ item.icon }}</mat-icon>
                  @if (!collapsed()) { <span class="truncate">{{ item.label }}</span> }
                </a>
              }
            </div>
          }
        </nav>

        <div class="border-t border-slate-100 p-3">
          <div class="flex items-center gap-2 rounded-xl bg-slate-50 p-2">
            <div class="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-teal-700 text-xs font-bold text-white">
              {{ initials() }}
            </div>
            @if (!collapsed()) {
              <div class="min-w-0">
                <p class="truncate text-xs font-semibold text-slate-800">{{ auth.user()?.full_name }}</p>
                <p class="truncate text-[10px] text-slate-400">{{ auth.roles().join(', ') }}</p>
              </div>
            }
          </div>
          <button
            type="button"
            class="mt-2 flex w-full items-center justify-center gap-2 rounded-lg py-1.5 text-xs text-slate-500 hover:bg-slate-100"
            (click)="collapsed.set(!collapsed())"
          >
            <mat-icon class="text-[18px]">{{ collapsed() ? 'chevron_right' : 'chevron_left' }}</mat-icon>
            @if (!collapsed()) { <span>Collapse</span> }
          </button>
        </div>
      </aside>

      <!-- Mobile sidebar -->
      @if (mobileOpen()) {
        <div class="fixed inset-0 z-40 flex lg:hidden">
          <div class="absolute inset-0 bg-slate-900/40" (click)="mobileOpen.set(false)"></div>
          <aside class="relative z-50 flex h-full w-72 flex-col bg-white shadow-2xl">
            <div class="flex h-16 items-center justify-between border-b border-slate-100 px-4">
              <div class="flex items-center gap-2">
                <div class="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-700 text-white">
                  <mat-icon class="text-[18px]">local_hospital</mat-icon>
                </div>
                <span class="text-sm font-bold">MediFlow</span>
              </div>
              <button type="button" class="rounded-lg p-1 text-slate-400" (click)="mobileOpen.set(false)">
                <mat-icon>close</mat-icon>
              </button>
            </div>
            <nav class="flex-1 overflow-y-auto p-3">
              @for (section of navSections(); track section.title) {
                <p class="mb-1 mt-3 px-2 text-[10px] font-bold uppercase tracking-widest text-slate-400">{{ section.title }}</p>
                @for (item of section.items; track item.route) {
                  <a
                    [routerLink]="item.route"
                    routerLinkActive="bg-teal-50 text-teal-800"
                    class="mb-0.5 flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50"
                  >
                    <mat-icon class="text-[20px]">{{ item.icon }}</mat-icon>
                    {{ item.label }}
                  </a>
                }
              }
            </nav>
          </aside>
        </div>
      }

      <div class="flex min-w-0 flex-1 flex-col">
        <header class="sticky top-0 z-30 border-b border-slate-200 bg-white/90 backdrop-blur">
          <div class="flex h-16 items-center gap-2 px-3 md:px-5">
            <button type="button" class="rounded-lg p-2 text-slate-500 hover:bg-slate-100 lg:hidden" (click)="mobileOpen.set(true)">
              <mat-icon>menu</mat-icon>
            </button>
            <button type="button" class="hidden rounded-lg p-2 text-slate-500 hover:bg-slate-100 lg:block" (click)="collapsed.set(!collapsed())">
              <mat-icon>menu_open</mat-icon>
            </button>

            <div class="hidden min-w-0 items-center gap-1 text-xs text-slate-400 md:flex">
              @for (crumb of breadcrumbs(); track crumb.url; let last = $last) {
                <span class="truncate" [class.font-semibold]="last" [class.text-slate-700]="last">{{ crumb.label }}</span>
                @if (!last) { <mat-icon class="text-[14px]">chevron_right</mat-icon> }
              }
            </div>

            <div class="ml-auto flex items-center gap-1.5">
              @if (auth.can('patients.read')) {
                <div class="relative hidden md:block">
                  <div class="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5">
                    <mat-icon class="text-[18px] text-slate-400">search</mat-icon>
                    <input
                      class="w-40 bg-transparent text-sm outline-none placeholder:text-slate-400 xl:w-56"
                      placeholder="Search patients..."
                      [value]="searchQuery()"
                      (input)="onSearch($any($event.target).value)"
                      (focus)="searchOpen.set(!!searchQuery())"
                    />
                  </div>
                  @if (searchOpen() && searchResults().length) {
                    <div class="absolute right-0 top-11 z-40 w-80 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xl">
                      @for (patient of searchResults(); track patient.id) {
                        <button type="button" class="flex w-full items-center gap-3 px-3 py-2 text-left hover:bg-slate-50" (click)="openPatient(patient)">
                          <div class="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-50 text-xs font-bold text-teal-700">
                            {{ patient.first_name.charAt(0) }}{{ patient.last_name.charAt(0) }}
                          </div>
                          <div class="min-w-0">
                            <p class="truncate text-sm font-medium text-slate-800">{{ patient.first_name }} {{ patient.last_name }}</p>
                            <p class="text-[11px] text-slate-400">{{ patient.patient_number }} · {{ patient.phone || 'No phone' }}</p>
                          </div>
                        </button>
                      }
                    </div>
                  }
                </div>
              }

              @if (auth.branches().length > 1) {
                <select
                  class="hidden max-w-40 rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs font-medium text-slate-600 outline-none sm:block"
                  [value]="branch.selectedBranchId()"
                  (change)="branch.selectedBranchId.set($any($event.target).value)"
                >
                  @for (b of auth.branches(); track b.id) { <option [value]="b.id">{{ b.name }}</option> }
                </select>
              } @else if (auth.branches().length === 1) {
                <span class="hidden rounded-lg bg-slate-100 px-2 py-1 text-[11px] font-medium text-slate-500 sm:inline">{{ auth.branches()[0].name }}</span>
              }

              <button
                type="button"
                class="relative rounded-lg p-2 text-slate-500 hover:bg-slate-100"
                [matMenuTriggerFor]="notificationsMenu"
                (menuOpened)="loadNotifications()"
              >
                <mat-icon>notifications</mat-icon>
                @if (unreadCount() > 0) {
                  <span class="absolute right-1 top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-rose-500 px-1 text-[9px] font-bold text-white">
                    {{ unreadCount() > 9 ? '9+' : unreadCount() }}
                  </span>
                }
              </button>
              <mat-menu #notificationsMenu="matMenu" class="!w-80">
                <div class="w-80 px-3 py-2">
                  <div class="mb-2 flex items-center justify-between">
                    <p class="text-sm font-semibold">Notifications</p>
                    <button type="button" class="text-[11px] font-medium text-teal-700" (click)="markAllRead()">Mark all read</button>
                  </div>
                  @for (notification of notifications(); track notification.id) {
                    <button
                      type="button"
                      class="mb-1 block w-full rounded-lg px-2 py-2 text-left hover:bg-slate-50"
                      [class.bg-teal-50/60]="!notification.read_at"
                      (click)="markRead(notification)"
                    >
                      <p class="text-xs font-semibold text-slate-700">{{ notification.title }}</p>
                      <p class="mt-0.5 line-clamp-2 text-[11px] text-slate-500">{{ notification.message }}</p>
                    </button>
                  } @empty {
                    <p class="py-4 text-center text-xs text-slate-400">No notifications</p>
                  }
                </div>
              </mat-menu>

              <button type="button" class="ml-1 rounded-full" [matMenuTriggerFor]="profileMenu">
                <div class="flex h-9 w-9 items-center justify-center rounded-full bg-teal-700 text-xs font-bold text-white">{{ initials() }}</div>
              </button>
              <mat-menu #profileMenu="matMenu">
                <div class="px-4 py-3">
                  <p class="text-sm font-semibold text-slate-800">{{ auth.user()?.full_name }}</p>
                  <p class="text-xs text-slate-400">{{ auth.user()?.email }}</p>
                  <p class="mt-1 text-[11px] font-medium text-teal-700">{{ auth.roles().join(', ') }}</p>
                </div>
                <button mat-menu-item (click)="logout()">
                  <mat-icon>logout</mat-icon>
                  <span>Sign out</span>
                </button>
              </mat-menu>
            </div>
          </div>
        </header>

        <main class="flex-1 p-3 md:p-6">
          <router-outlet />
        </main>
      </div>
    </div>
  `,
})
export class StaffShell {
  readonly auth = inject(AuthService);
  readonly branch = inject(BranchContextService);
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);
  private readonly toast = inject(ToastService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly search$ = new Subject<string>();

  readonly collapsed = signal(false);
  readonly mobileOpen = signal(false);
  readonly searchQuery = signal('');
  readonly searchResults = signal<Patient[]>([]);
  readonly searchOpen = signal(false);
  readonly notifications = signal<NotificationItem[]>([]);
  readonly unreadCount = signal(0);
  readonly breadcrumbs = signal<{ label: string; url: string }[]>([]);

  readonly navSections = computed(() =>
    STAFF_NAV.map((section) => ({
      ...section,
      items: section.items.filter((item) => this.auth.can(item.permission) && this.auth.hasModule(item.module)),
    })).filter((section) => section.items.length > 0),
  );
  readonly initials = computed(() =>
    (this.auth.user()?.full_name ?? 'U')
      .split(' ')
      .map((part) => part.charAt(0))
      .join('')
      .slice(0, 2)
      .toUpperCase(),
  );

  private readonly labels: Record<string, string> = {
    dashboard: 'Dashboard', patients: 'Patients', appointments: 'Appointments', opd: 'OPD Queue',
    ipd: 'IPD & Beds', admissions: 'Admissions', pharmacy: 'Pharmacy', laboratory: 'Laboratory',
    billing: 'Billing', invoices: 'Invoices', reports: 'Reports', settings: 'Settings',
    'audit-logs': 'Audit Logs', 'super-admin': 'Super Admin', portal: 'Patient Portal',
    doctors: 'Doctors', staff: 'Staff', consultations: 'Consultations',
  };

  constructor() {
    this.search$
      .pipe(
        debounceTime(250),
        distinctUntilChanged(),
        switchMap((query) =>
          query.length ? this.api.get<Page<Patient>>('/patients', { q: query, size: 5 }) : of(null),
        ),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe((page) => this.searchResults.set(page?.items ?? []));

    this.router.events
      .pipe(
        filter((event) => event instanceof NavigationEnd),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe(() => {
        this.buildBreadcrumbs();
        this.mobileOpen.set(false);
        this.searchOpen.set(false);
      });
    this.buildBreadcrumbs();
    this.loadUnreadCount();
  }

  onSearch(value: string): void {
    this.searchQuery.set(value);
    this.searchOpen.set(value.trim().length > 0);
    this.search$.next(value.trim());
  }

  openPatient(patient: Patient): void {
    this.router.navigate(['/patients', patient.id]);
    this.searchQuery.set('');
    this.searchResults.set([]);
    this.searchOpen.set(false);
  }

  loadNotifications(): void {
    this.api.get<Page<NotificationItem>>('/notifications', { size: 6 }).subscribe((page) => this.notifications.set(page.items));
  }

  loadUnreadCount(): void {
    this.api
      .get<Page<NotificationItem>>('/notifications', { unread_only: true, size: 1 })
      .subscribe({ next: (page) => this.unreadCount.set(page.total), error: () => undefined });
  }

  markRead(notification: NotificationItem): void {
    if (notification.read_at) return;
    this.api.post(`/notifications/${notification.id}/read`).subscribe(() => {
      this.loadNotifications();
      this.loadUnreadCount();
    });
  }

  markAllRead(): void {
    this.api.post('/notifications/read-all').subscribe(() => {
      this.loadNotifications();
      this.unreadCount.set(0);
      this.toast.success('All notifications marked as read');
    });
  }

  logout(): void {
    this.auth.logout();
    this.router.navigate(['/login']);
  }

  private buildBreadcrumbs(): void {
    const segments = this.router.url.split('?')[0].split('/').filter(Boolean);
    const crumbs = [{ label: 'Home', url: '/' }];
    let path = '';
    for (const segment of segments) {
      path += `/${segment}`;
      if (/^[0-9a-f-]{20,}$/i.test(segment)) {
        crumbs.push({ label: 'Details', url: path });
      } else {
        crumbs.push({ label: this.labels[segment] ?? segment.replaceAll('-', ' '), url: path });
      }
    }
    this.breadcrumbs.set(crumbs);
  }
}
