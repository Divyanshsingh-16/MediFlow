import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, throwError } from 'rxjs';

import { ToastService } from './toast.service';

export function errorMessage(error: unknown): string {
  const err = error as { error?: { error?: { message?: string }; detail?: unknown; message?: string } };
  const apiError = err?.error?.error?.message;
  if (apiError) return apiError;
  const detail = err?.error?.detail;
  if (Array.isArray(detail) && detail.length) {
    const first = detail[0] as { msg?: string; loc?: string[] };
    return `${(first.loc ?? []).slice(1).join('.')}: ${first.msg ?? 'Validation error'}`;
  }
  if (typeof detail === 'string') return detail;
  return err?.error?.message || 'Something went wrong. Please try again.';
}

export const errorInterceptor: HttpInterceptorFn = (req, next) => {
  const toast = inject(ToastService);
  return next(req).pipe(
    catchError((error) => {
      if (error?.status && error.status !== 401) {
        toast.error(errorMessage(error));
      }
      return throwError(() => error);
    }),
  );
};
