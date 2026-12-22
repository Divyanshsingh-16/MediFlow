import { TestBed } from '@angular/core/testing';
import { ActivatedRouteSnapshot, CanActivateFn, Router, RouterStateSnapshot } from '@angular/router';

import { AuthService } from './auth.service';
import { moduleGuard, permissionGuard, platformGuard, portalGuard } from './guards';

describe('route guards', () => {
  const auth = {
    can: vi.fn(),
    hasModule: vi.fn(),
    isPatient: vi.fn(),
    isPlatformAdmin: vi.fn(),
    homeRoute: vi.fn(),
  };
  const router = { createUrlTree: vi.fn() };

  beforeEach(() => {
    vi.resetAllMocks();
    auth.homeRoute.mockReturnValue('/dashboard');
    router.createUrlTree.mockReturnValue('redirect-tree');
    TestBed.configureTestingModule({
      providers: [
        { provide: AuthService, useValue: auth },
        { provide: Router, useValue: router },
      ],
    });
  });

  const run = (guard: CanActivateFn) =>
    TestBed.runInInjectionContext(() => guard({} as ActivatedRouteSnapshot, {} as RouterStateSnapshot));

  it('allows a route when the permission is present', () => {
    auth.can.mockReturnValue(true);
    expect(run(permissionGuard('patients.read'))).toBe(true);
    expect(auth.can).toHaveBeenCalledWith('patients.read');
  });

  it('redirects to the dashboard when a permission is missing', () => {
    auth.can.mockReturnValue(false);
    expect(run(permissionGuard('audit.read'))).toBe('redirect-tree');
    expect(router.createUrlTree).toHaveBeenCalledWith(['/dashboard']);
  });

  it('redirects when a required module is disabled', () => {
    auth.hasModule.mockReturnValue(false);
    expect(run(moduleGuard('ipd'))).toBe('redirect-tree');
  });

  it('keeps non-patient users out of the portal', () => {
    auth.isPatient.mockReturnValue(false);
    expect(run(portalGuard)).toBe('redirect-tree');
    expect(auth.homeRoute).toHaveBeenCalled();
  });

  it('keeps non-platform users out of the super admin console', () => {
    auth.isPlatformAdmin.mockReturnValue(false);
    expect(run(platformGuard)).toBe('redirect-tree');
  });
});
