import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { catchError, map, of } from 'rxjs';

import { AuthService } from './auth.service';

export const authGuard: CanActivateFn = (_route, state) => {
  const auth = inject(AuthService);
  const router = inject(Router);
  return auth.ensureSession().pipe(
    map((ok) => (ok ? true : router.createUrlTree(['/login'], { queryParams: { redirect: state.url } }))),
    catchError(() => of(router.createUrlTree(['/login']))),
  );
};

export const guestGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  return auth.ensureSession().pipe(map((ok) => (ok ? router.createUrlTree([auth.homeRoute()]) : true)));
};

export const permissionGuard = (permission: string): CanActivateFn => () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  return auth.can(permission) ? true : router.createUrlTree(['/dashboard']);
};

export const moduleGuard = (moduleKey: string): CanActivateFn => () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  return auth.hasModule(moduleKey) ? true : router.createUrlTree(['/dashboard']);
};

export const portalGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  return auth.isPatient() ? true : router.createUrlTree([auth.homeRoute()]);
};

export const platformGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  return auth.isPlatformAdmin() ? true : router.createUrlTree([auth.homeRoute()]);
};

export const staffGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  if (auth.isPatient()) return router.createUrlTree(['/portal']);
  if (auth.isPlatformAdmin() && !auth.session()?.organization) return router.createUrlTree(['/super-admin']);
  return true;
};
