import { Component, computed, inject } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatMenuModule } from '@angular/material/menu';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { AuthService } from '../core/auth.service';
import { PORTAL_NAV } from '../shared/nav';

@Component({
  selector: 'app-portal-shell',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, MatIconModule, MatMenuModule, MatButtonModule],
  template: `
    <div class="min-h-screen bg-slate-50">
      <header class="sticky top-0 z-30 border-b border-slate-200 bg-white/90 backdrop-blur">
        <div class="mx-auto flex h-16 max-w-6xl items-center gap-4 px-4">
          <a routerLink="/portal" class="flex items-center gap-2">
            <div class="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-700 text-white">
              <mat-icon class="text-[20px]">favorite</mat-icon>
            </div>
            <div>
              <p class="text-sm font-extrabold tracking-tight text-slate-900">{{ auth.organization()?.name }}</p>
              <p class="text-[10px] uppercase tracking-widest text-teal-600">Patient portal</p>
            </div>
          </a>
          <nav class="ml-6 hidden items-center gap-1 md:flex">
            @for (item of nav; track item.route) {
              <a
                [routerLink]="item.route"
                routerLinkActive="bg-teal-50 text-teal-800"
                class="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-600 hover:bg-slate-50"
              >{{ item.label }}</a>
            }
          </nav>
          <div class="ml-auto flex items-center gap-2">
            <span class="hidden text-sm text-slate-500 sm:block">{{ auth.user()?.full_name }}</span>
            <button type="button" class="rounded-full" [matMenuTriggerFor]="menu">
              <div class="flex h-9 w-9 items-center justify-center rounded-full bg-teal-700 text-xs font-bold text-white">{{ initials() }}</div>
            </button>
            <mat-menu #menu="matMenu">
              <button mat-menu-item (click)="logout()"><mat-icon>logout</mat-icon><span>Sign out</span></button>
            </mat-menu>
          </div>
        </div>
        <nav class="flex gap-1 overflow-x-auto border-t border-slate-100 px-3 py-1.5 md:hidden">
          @for (item of nav; track item.route) {
            <a [routerLink]="item.route" routerLinkActive="bg-teal-50 text-teal-800" class="whitespace-nowrap rounded-lg px-3 py-1 text-xs font-medium text-slate-600">{{ item.label }}</a>
          }
        </nav>
      </header>
      <main class="mx-auto max-w-6xl p-4 md:p-6">
        <router-outlet />
      </main>
    </div>
  `,
})
export class PortalShell {
  readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  readonly nav = PORTAL_NAV;
  readonly initials = computed(() =>
    (this.auth.user()?.full_name ?? 'P').split(' ').map((p) => p.charAt(0)).join('').slice(0, 2).toUpperCase(),
  );

  logout(): void {
    this.auth.logout();
    this.router.navigate(['/login']);
  }
}
