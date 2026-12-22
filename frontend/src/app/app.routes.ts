import { Routes } from '@angular/router';

import { authGuard, guestGuard, platformGuard, portalGuard, staffGuard } from './core/guards';
import { PortalShell } from './layouts/portal-shell';
import { StaffShell } from './layouts/staff-shell';

export const routes: Routes = [
  {
    path: 'login',
    canActivate: [guestGuard],
    loadComponent: () => import('./features/auth/login').then((m) => m.LoginPage),
  },
  {
    path: 'register',
    canActivate: [guestGuard],
    loadComponent: () => import('./features/auth/register').then((m) => m.RegisterPage),
  },
  {
    path: '',
    canActivate: [authGuard, staffGuard],
    component: StaffShell,
    children: [
      {
        path: 'dashboard',
        loadComponent: () => import('./features/dashboard/dashboard').then((m) => m.DashboardPage),
      },
      {
        path: 'patients',
        loadComponent: () => import('./features/patients/patient-list').then((m) => m.PatientListPage),
      },
      {
        path: 'patients/:id',
        loadComponent: () => import('./features/patients/patient-detail').then((m) => m.PatientDetailPage),
      },
      {
        path: 'appointments',
        loadComponent: () => import('./features/appointments/appointments').then((m) => m.AppointmentsPage),
      },
      {
        path: 'opd',
        loadComponent: () => import('./features/opd/opd-queue').then((m) => m.OpdQueuePage),
      },
      {
        path: 'consultations/:id',
        loadComponent: () => import('./features/consultations/consultation').then((m) => m.ConsultationPage),
      },
      {
        path: 'billing',
        loadComponent: () => import('./features/billing/invoice-list').then((m) => m.InvoiceListPage),
      },
      {
        path: 'pharmacy',
        loadComponent: () => import('./features/pharmacy/pharmacy').then((m) => m.PharmacyPage),
      },
      {
        path: 'laboratory',
        loadComponent: () => import('./features/laboratory/laboratory').then((m) => m.LaboratoryPage),
      },
      {
        path: 'ipd',
        loadComponent: () => import('./features/ipd/ipd-board').then((m) => m.IpdBoardPage),
      },
      {
        path: 'ipd/admissions/:id',
        loadComponent: () => import('./features/ipd/admission-detail').then((m) => m.AdmissionDetailPage),
      },
      {
        path: 'settings',
        loadComponent: () => import('./features/settings/settings').then((m) => m.SettingsPage),
      },
      {
        path: 'staff',
        loadComponent: () => import('./features/settings/staff-page').then((m) => m.StaffPage),
      },
      {
        path: 'reports',
        loadComponent: () => import('./features/reports/reports').then((m) => m.ReportsPage),
      },
      {
        path: 'audit-logs',
        loadComponent: () => import('./features/audit/audit-log').then((m) => m.AuditLogPage),
      },
      {
        path: 'billing/:id',
        loadComponent: () => import('./features/billing/invoice-detail').then((m) => m.InvoiceDetailPage),
      },
      { path: '', pathMatch: 'full', redirectTo: 'dashboard' },
    ],
  },
  {
    path: 'super-admin',
    canActivate: [authGuard, platformGuard],
    loadComponent: () => import('./features/super-admin/super-admin').then((m) => m.SuperAdminPage),
  },
  {
    path: 'portal',
    canActivate: [authGuard, portalGuard],
    component: PortalShell,
    children: [
      { path: '', loadComponent: () => import('./features/portal/portal-home').then((m) => m.PortalHomePage) },
      { path: 'appointments', loadComponent: () => import('./features/portal/portal-appointments').then((m) => m.PortalAppointmentsPage) },
      { path: 'records', loadComponent: () => import('./features/portal/portal-records').then((m) => m.PortalRecordsPage) },
    ],
  },
  { path: '**', redirectTo: '' },
];
