import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import { AuthService } from '../../core/auth.service';
import { errorMessage } from '../../core/error.interceptor';

@Component({
  selector: 'app-login',
  imports: [ReactiveFormsModule, RouterLink, MatIconModule],
  template: `
    <div class="grid min-h-screen lg:grid-cols-2">
      <section class="relative hidden overflow-hidden bg-gradient-to-br from-teal-800 via-teal-700 to-cyan-800 p-12 text-white lg:flex lg:flex-col lg:justify-between">
        <div class="absolute -right-24 -top-24 h-96 w-96 rounded-full bg-white/10 blur-2xl"></div>
        <div class="absolute -bottom-32 -left-16 h-96 w-96 rounded-full bg-cyan-300/20 blur-3xl"></div>
        <div class="relative flex items-center gap-3">
          <div class="flex h-11 w-11 items-center justify-center rounded-2xl bg-white/15 backdrop-blur">
            <mat-icon>local_hospital</mat-icon>
          </div>
          <div>
            <p class="text-lg font-extrabold tracking-tight">MediFlow</p>
            <p class="text-xs uppercase tracking-[0.2em] text-teal-200">Hospital management suite</p>
          </div>
        </div>
        <div class="relative max-w-md">
          <h2 class="text-3xl font-bold leading-tight">One calm workspace for the whole care team.</h2>
          <p class="mt-3 text-sm leading-relaxed text-teal-100">
            Patients, appointments, consultations, pharmacy, laboratory, billing and inpatient care in a single
            multi-tenant platform built for hospitals and clinics.
          </p>
          <div class="mt-8 grid grid-cols-2 gap-3 text-xs text-teal-50">
            <div class="rounded-xl bg-white/10 p-3 backdrop-blur"><span class="block text-lg font-bold">OPD + IPD</span>Complete care journeys</div>
            <div class="rounded-xl bg-white/10 p-3 backdrop-blur"><span class="block text-lg font-bold">Pharmacy</span>Batch-level stock control</div>
            <div class="rounded-xl bg-white/10 p-3 backdrop-blur"><span class="block text-lg font-bold">Laboratory</span>Verified diagnostic reports</div>
            <div class="rounded-xl bg-white/10 p-3 backdrop-blur"><span class="block text-lg font-bold">Billing</span>Auditable payments</div>
          </div>
        </div>
        <p class="relative text-xs text-teal-200">Multi-tenant · Permission based · Audit logged</p>
      </section>

      <section class="flex items-center justify-center bg-white px-5 py-12">
        <div class="w-full max-w-sm">
          <div class="mb-8 lg:hidden">
            <div class="mb-3 flex h-11 w-11 items-center justify-center rounded-2xl bg-teal-700 text-white"><mat-icon>local_hospital</mat-icon></div>
            <p class="text-xl font-extrabold">MediFlow</p>
          </div>
          <h1 class="text-2xl font-bold tracking-tight text-slate-900">Welcome back</h1>
          <p class="mt-1 text-sm text-slate-500">Sign in to your organization workspace.</p>

          <form class="mt-7 space-y-4" [formGroup]="form" (ngSubmit)="submit()">
            <div>
              <label class="mf-label" for="email">Email</label>
              <input id="email" data-testid="login-email" class="mf-input" type="email" formControlName="email" autocomplete="email" placeholder="you@hospital.com" />
            </div>
            <div>
              <label class="mf-label" for="password">Password</label>
              <input id="password" data-testid="login-password" class="mf-input" type="password" formControlName="password" autocomplete="current-password" placeholder="••••••••" />
            </div>
            <div>
              <label class="mf-label" for="org">Organization slug <span class="normal-case text-slate-400">(only if you belong to more than one)</span></label>
              <input id="org" class="mf-input" formControlName="organization_slug" placeholder="citycare-demo" />
            </div>
            @if (error()) {
              <p class="rounded-xl bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">{{ error() }}</p>
            }
            <button type="submit" data-testid="login-submit" class="mf-btn-primary w-full py-2.5" [disabled]="loading() || form.invalid">
              @if (loading()) { Signing in... } @else { Sign in }
            </button>
          </form>

          <p class="mt-6 text-center text-xs text-slate-500">
            New organization?
            <a routerLink="/register" class="font-semibold text-teal-700 hover:underline">Create a workspace</a>
          </p>
        </div>
      </section>
    </div>
  `,
})
export class LoginPage {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  private readonly fb = inject(FormBuilder);

  readonly loading = signal(false);
  readonly error = signal('');
  readonly form = this.fb.nonNullable.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', Validators.required],
    organization_slug: [''],
  });

  submit(): void {
    if (this.form.invalid) return;
    this.loading.set(true);
    this.error.set('');
    const value = this.form.getRawValue();
    this.auth.login({ ...value, organization_slug: value.organization_slug || null }).subscribe({
      next: () => {
        this.loading.set(false);
        const redirect = this.route.snapshot.queryParamMap.get('redirect');
        this.router.navigateByUrl(redirect || this.auth.homeRoute());
      },
      error: (err) => {
        this.loading.set(false);
        this.error.set(errorMessage(err));
      },
    });
  }
}
