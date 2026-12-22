import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { AuthService } from './auth.service';
import { Session } from './models';

const session: Session = {
  access_token: 'access-token',
  token_type: 'bearer',
  expires_in: 1800,
  user: { id: 'u1', email: 'admin@example.com', full_name: 'Admin User', is_platform_admin: false },
  organization: {
    id: 't1', name: 'Demo Hospital', slug: 'demo', organization_type: 'hospital',
    email: 'info@example.com', timezone: 'Asia/Kolkata', currency: 'INR', status: 'active',
  },
  membership_id: 'm1',
  branch_id: null,
  roles: ['Hospital Admin'],
  permissions: ['patients.read', 'billing.read'],
  modules: ['patients', 'billing'],
  branches: [],
};

describe('AuthService', () => {
  let service: AuthService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    service = TestBed.inject(AuthService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('keeps the access token in memory and exposes permissions', () => {
    service.login({ email: 'admin@example.com', password: 'secret' }).subscribe();
    const request = http.expectOne('/api/v1/auth/login');
    expect(request.request.method).toBe('POST');
    request.flush(session);
    expect(service.accessToken).toBe('access-token');
    expect(service.can('patients.read')).toBe(true);
    expect(service.can('audit.read')).toBe(false);
    expect(service.hasModule('patients')).toBe(true);
    expect(service.homeRoute()).toBe('/dashboard');
  });

  it('clears the session on logout', () => {
    service.login({ email: 'admin@example.com', password: 'secret' }).subscribe();
    http.expectOne('/api/v1/auth/login').flush(session);
    service.logout();
    http.expectOne('/api/v1/auth/logout').flush({ message: 'Logged out' });
    expect(service.accessToken).toBeNull();
    expect(service.session()).toBeNull();
  });

  it('routes patients to the portal', () => {
    service.login({ email: 'patient@example.com', password: 'secret' }).subscribe();
    http.expectOne('/api/v1/auth/login').flush({
      ...session,
      roles: ['Patient'],
      permissions: [],
      user: { ...session.user, email: 'patient@example.com' },
    });
    expect(service.homeRoute()).toBe('/portal');
  });
});
