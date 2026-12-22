export interface NavItem {
  label: string;
  icon: string;
  route: string;
  permission?: string;
  module?: string;
}

export interface NavSection {
  title: string;
  items: NavItem[];
}

export const STAFF_NAV: NavSection[] = [
  {
    title: 'Overview',
    items: [{ label: 'Dashboard', icon: 'space_dashboard', route: '/dashboard', module: 'dashboard' }],
  },
  {
    title: 'Care delivery',
    items: [
      { label: 'Patients', icon: 'group', route: '/patients', permission: 'patients.read', module: 'patients' },
      { label: 'Appointments', icon: 'event', route: '/appointments', permission: 'appointments.read', module: 'appointments' },
      { label: 'OPD Queue', icon: 'queue', route: '/opd', permission: 'appointments.read', module: 'opd' },
      { label: 'IPD & Beds', icon: 'hotel', route: '/ipd', permission: 'admissions.read', module: 'ipd' },
      { label: 'Pharmacy', icon: 'medication', route: '/pharmacy', permission: 'pharmacy.read', module: 'pharmacy' },
      { label: 'Laboratory', icon: 'science', route: '/laboratory', permission: 'laboratory.read', module: 'laboratory' },
      { label: 'Billing', icon: 'receipt_long', route: '/billing', permission: 'billing.read', module: 'billing' },
    ],
  },
  {
    title: 'Insights',
    items: [
      { label: 'Reports', icon: 'bar_chart', route: '/reports', permission: 'reports.read', module: 'reports' },
      { label: 'Audit Logs', icon: 'history', route: '/audit-logs', permission: 'audit.read', module: 'audit' },
    ],
  },
  {
    title: 'Administration',
    items: [{ label: 'Settings', icon: 'settings', route: '/settings', permission: 'settings.manage', module: 'settings' }],
  },
];

export const PORTAL_NAV: NavItem[] = [
  { label: 'Overview', icon: 'home', route: '/portal' },
  { label: 'Appointments', icon: 'event', route: '/portal/appointments' },
  { label: 'My Records', icon: 'folder_shared', route: '/portal/records' },
];
