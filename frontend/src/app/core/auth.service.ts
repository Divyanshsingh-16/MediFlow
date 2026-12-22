import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Observable, catchError, finalize, map, of, shareReplay, tap } from 'rxjs';

import { Me, Session } from './models';

export interface LoginPayload {
  email: string;
  password: string;
  organization_slug?: string | null;
}

export interface RegisterOrganizationPayload {
  organization_name: string;
  slug: string;
  organization_type: string;
  organization_email: string;
  organization_phone?: string;
  branch_name?: string;
  admin_full_name: string;
  admin_email: string;
  admin_password: string;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly base = '/api/v1/auth';

  readonly session = signal<Session | null>(null);
  readonly user = computed(() => this.session()?.user ?? null);
  readonly organization = computed(() => this.session()?.organization ?? null);
  readonly branches = computed(() => this.session()?.branches ?? []);
  readonly roles = computed(() => this.session()?.roles ?? []);
  readonly permissions = computed(() => new Set(this.session()?.permissions ?? []));
  readonly modules = computed(() => new Set(this.session()?.modules ?? []));
  readonly isPlatformAdmin = computed(() => !!this.session()?.user.is_platform_admin);
  readonly isPatient = computed(() => this.roles().includes('Patient'));

  accessToken: string | null = null;
  private refreshInFlight$: Observable<Session> | null = null;

  login(payload: LoginPayload): Observable<Session> {
    return this.http.post<Session>(`${this.base}/login`, payload).pipe(tap((session) => this.apply(session)));
  }

  registerOrganization(payload: RegisterOrganizationPayload): Observable<Session> {
    return this.http.post<Session>(`${this.base}/register-organization`, payload).pipe(tap((session) => this.apply(session)));
  }

  refresh(): Observable<Session> {
    if (this.refreshInFlight$) return this.refreshInFlight$;
    this.refreshInFlight$ = this.http.post<Session>(`${this.base}/refresh`, {}).pipe(
      tap((session) => this.apply(session)),
      finalize(() => (this.refreshInFlight$ = null)),
      shareReplay(1),
    );
    return this.refreshInFlight$;
  }

  ensureSession(): Observable<boolean> {
    if (this.accessToken) return of(true);
    return this.refresh().pipe(
      map(() => true),
      catchError(() => of(false)),
    );
  }

  me(): Observable<Me> {
    return this.http.get<Me>(`${this.base}/me`);
  }

  logout(): void {
    this.http.post(`${this.base}/logout`, {}).subscribe({ error: () => undefined });
    this.clear();
  }

  clear(): void {
    this.accessToken = null;
    this.session.set(null);
  }

  can(permission?: string): boolean {
    return !permission || this.permissions().has(permission);
  }

  canAny(...permissions: string[]): boolean {
    return permissions.some((permission) => this.permissions().has(permission));
  }

  hasModule(moduleKey?: string): boolean {
    return !moduleKey || this.modules().has(moduleKey);
  }

  homeRoute(): string {
    if (this.isPlatformAdmin() && !this.session()?.organization) return '/super-admin';
    if (this.isPatient()) return '/portal';
    return '/dashboard';
  }

  private apply(session: Session): void {
    this.accessToken = session.access_token;
    this.session.set(session);
  }
}
