import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatIconModule } from '@angular/material/icon';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../../core/auth.service';
import { errorMessage } from '../../core/error.interceptor';

@Component({
  selector: 'app-register',
  imports: [ReactiveFormsModule, RouterLink, MatIconModule],
  template: `
    <div class="min-h-screen bg-slate-50 px-4 py-10">
      <div class="mx-auto max-w-3xl">
        <a routerLink="/login" class="mb-6 flex items-center gap-2 text-sm text-slate-500 hover:text-slate-700">
          <mat-icon class="text-[18px]">arrow_back</mat-icon> Back to sign in
        </a>
        <div class="mf-card p-6 md:p-8">
          <div class="mb-6 flex items-center gap-3">
            <div class="flex h-11 w-11 items-center justify-center rounded-2xl bg-teal-700 text-white"><mat-icon>local_hospital</mat-icon></div>
            <div>
              <h1 class="text-xl font-bold text-slate-900">Create your organization workspace</h1>
              <p class="text-sm text-slate-500">Set up a hospital, nursing home or clinic on MediFlow.</p>
            </div>
          </div>

          <form [formGroup]="form" (ngSubmit)="submit()" class="grid gap-5 md:grid-cols-2">
            <div class="md:col-span-2">
              <p class="mb-2 text-xs font-bold uppercase tracking-widest text-teal-700">Organization</p>
            </div>
            <div>
              <label class="mf-label">Organization name</label>
              <input class="mf-input" formControlName="organization_name" placeholder="CityCare Hospital" />
            </div>
            <div>
              <label class="mf-label">Slug</label>
              <input class="mf-input" formControlName="slug" placeholder="citycare-hospital" />
              <p class="mt-1 text-[11px] text-slate-400">Lowercase letters, numbers and dashes.</p>
            </div>
            <div>
              <label class="mf-label">Type</label>
              <select class="mf-input" formControlName="organization_type">
                <option value="clinic">Clinic</option>
                <option value="hospital">Hospital</option>
                <option value="nursing_home">Nursing home</option>
              </select>
            </div>
            <div>
              <label class="mf-label">Main branch name</label>
              <input class="mf-input" formControlName="branch_name" />
            </div>
            <div>
              <label class="mf-label">Organization email</label>
              <input class="mf-input" type="email" formControlName="organization_email" />
            </div>
            <div>
              <label class="mf-label">Organization phone</label>
              <input class="mf-input" formControlName="organization_phone" placeholder="+91 98765 43210" />
            </div>

            <div class="md:col-span-2 mt-2">
              <p class="mb-2 text-xs font-bold uppercase tracking-widest text-teal-700">Administrator account</p>
            </div>
            <div>
              <label class="mf-label">Full name</label>
              <input class="mf-input" formControlName="admin_full_name" />
            </div>
            <div>
              <label class="mf-label">Email</label>
              <input class="mf-input" type="email" formControlName="admin_email" />
            </div>
            <div class="md:col-span-2">
              <label class="mf-label">Password</label>
              <input class="mf-input" type="password" formControlName="admin_password" />
              <p class="mt-1 text-[11px] text-slate-400">At least 8 characters with a letter and a number.</p>
            </div>

            @if (error()) {
              <p class="md:col-span-2 rounded-xl bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">{{ error() }}</p>
            }
            <div class="md:col-span-2 flex justify-end gap-2">
              <a routerLink="/login" class="mf-btn-secondary">Cancel</a>
              <button type="submit" class="mf-btn-primary" [disabled]="loading() || form.invalid">
                {{ loading() ? 'Creating workspace...' : 'Create workspace' }}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  `,
})
export class RegisterPage {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly fb = inject(FormBuilder);
  readonly loading = signal(false);
  readonly error = signal('');
  readonly form = this.fb.nonNullable.group({
    organization_name: ['', Validators.required],
    slug: ['', [Validators.required, Validators.pattern(/^[a-z0-9]+(?:-[a-z0-9]+)*$/)]],
    organization_type: ['clinic', Validators.required],
    branch_name: ['Main Branch'],
    organization_email: ['', [Validators.required, Validators.email]],
    organization_phone: [''],
    admin_full_name: ['', Validators.required],
    admin_email: ['', [Validators.required, Validators.email]],
    admin_password: ['', [Validators.required, Validators.minLength(8)]],
  });

  submit(): void {
    if (this.form.invalid) return;
    this.loading.set(true);
    this.error.set('');
    this.auth.registerOrganization(this.form.getRawValue()).subscribe({
      next: () => this.router.navigateByUrl('/dashboard'),
      error: (err) => {
        this.loading.set(false);
        this.error.set(errorMessage(err));
      },
    });
  }
}
