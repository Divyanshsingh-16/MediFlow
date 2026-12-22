export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  phone?: string | null;
  is_platform_admin: boolean;
  last_login_at?: string | null;
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  organization_type: string;
  registration_number?: string | null;
  email: string;
  timezone: string;
  currency: string;
  status: string;
  phone?: string | null;
  address?: string | null;
  logo_url?: string | null;
  created_at?: string;
}

export interface Branch {
  id: string;
  name: string;
  branch_code: string;
  is_active: boolean;
  address?: string | null;
  phone?: string | null;
  email?: string | null;
}

export interface Session {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
  organization: Organization | null;
  membership_id: string | null;
  branch_id: string | null;
  roles: string[];
  permissions: string[];
  modules: string[];
  branches: Branch[];
}

export interface Me {
  user: User;
  organization: Organization | null;
  membership_id: string | null;
  branch_id: string | null;
  roles: string[];
  permissions: string[];
  modules: string[];
  branches: Branch[];
  is_platform_admin: boolean;
}

export interface Patient {
  id: string;
  patient_number: string;
  first_name: string;
  last_name: string;
  date_of_birth?: string | null;
  gender?: string | null;
  blood_group?: string | null;
  phone?: string | null;
  email?: string | null;
  address?: string | null;
  emergency_contact_name?: string | null;
  emergency_contact_phone?: string | null;
  registration_date: string;
  status: string;
  created_at?: string;
}

export interface Allergy {
  id: string;
  allergen: string;
  reaction?: string | null;
  severity?: string | null;
  notes?: string | null;
}

export interface PatientDocument {
  id: string;
  document_type: string;
  original_filename: string;
  content_type?: string | null;
  size_bytes?: number | null;
  created_at: string;
}

export interface PatientDetail extends Patient {
  allergies: Allergy[];
  contacts: { id: string; contact_name: string; relationship?: string; phone?: string; is_primary: boolean }[];
  documents: PatientDocument[];
}

export interface TimelineItem {
  type: string;
  id: string;
  title: string;
  status?: string | null;
  occurred_at: string;
  metadata: Record<string, unknown>;
}

export interface Doctor {
  id: string;
  user_id: string;
  full_name: string;
  email: string;
  phone?: string | null;
  department_id?: string | null;
  department_name?: string | null;
  registration_number?: string | null;
  specialty?: string | null;
  qualifications?: string | null;
  consultation_fee: string;
  is_active: boolean;
  temporary_password?: string | null;
}

export interface Department {
  id: string;
  name: string;
  description?: string | null;
}

export interface Appointment {
  id: string;
  appointment_number: string;
  branch_id: string;
  patient_id: string;
  patient_name: string;
  patient_number: string;
  doctor_id: string;
  doctor_name: string;
  appointment_date: string;
  start_time: string;
  end_time: string;
  appointment_type: string;
  status: string;
  booking_source: string;
  reason?: string | null;
}

export interface AvailabilitySlot {
  start_time: string;
  end_time: string;
  available: boolean;
}

export interface OpdToken {
  id: string;
  token_number: number;
  token_date: string;
  branch_id: string;
  appointment_id?: string | null;
  patient_id: string;
  patient_name: string;
  doctor_id: string;
  doctor_name: string;
  status: string;
  queue_position?: number | null;
  called_at?: string | null;
  completed_at?: string | null;
}

export interface Encounter {
  id: string;
  encounter_number: string;
  branch_id: string;
  patient_id: string;
  patient_name: string;
  doctor_id: string;
  doctor_name: string;
  appointment_id?: string | null;
  encounter_type: string;
  status: string;
  started_at?: string | null;
  completed_at?: string | null;
  created_at: string;
}

export interface Vitals {
  id: string;
  encounter_id: string;
  height?: string | null;
  weight?: string | null;
  temperature?: string | null;
  pulse?: number | null;
  blood_pressure_systolic?: number | null;
  blood_pressure_diastolic?: number | null;
  respiratory_rate?: number | null;
  oxygen_saturation?: number | null;
  recorded_at?: string | null;
  created_at?: string;
}

export interface Diagnosis {
  id: string;
  encounter_id: string;
  diagnosis_code?: string | null;
  diagnosis_name: string;
  diagnosis_type: string;
  notes?: string | null;
}

export interface ClinicalNote {
  id: string;
  encounter_id: string;
  chief_complaint?: string | null;
  history_of_present_illness?: string | null;
  examination?: string | null;
  assessment?: string | null;
  treatment_plan?: string | null;
  follow_up_date?: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface EncounterDetail extends Encounter {
  vitals: Vitals[];
  diagnoses: Diagnosis[];
  notes: ClinicalNote[];
  prescriptions: { id: string; prescription_number: string; status: string }[];
  lab_orders: { id: string; order_number: string; status: string }[];
}

export interface PrescriptionItem {
  id: string;
  medicine_id?: string | null;
  medicine_name: string;
  dosage: string;
  route?: string | null;
  frequency?: string | null;
  duration?: string | null;
  quantity: number;
  dispensed_quantity: number;
  instructions?: string | null;
}

export interface Prescription {
  id: string;
  prescription_number: string;
  patient_id: string;
  patient_name: string;
  encounter_id: string;
  doctor_id: string;
  doctor_name: string;
  status: string;
  instructions?: string | null;
  released_to_patient: boolean;
  created_at: string;
  items: PrescriptionItem[];
}

export interface InvoiceItem {
  id: string;
  item_type: string;
  description: string;
  quantity: string;
  unit_price: string;
  discount_amount: string;
  tax_amount: string;
  total_amount: string;
}

export interface Payment {
  id: string;
  invoice_id: string;
  receipt_number: string;
  amount: string;
  payment_method: string;
  transaction_reference?: string | null;
  status: string;
  paid_at?: string | null;
}

export interface Refund {
  id: string;
  payment_id: string;
  amount: string;
  reason: string;
  status: string;
  refunded_at?: string | null;
}

export interface Invoice {
  id: string;
  invoice_number: string;
  branch_id: string;
  patient_id: string;
  patient_name: string;
  encounter_id?: string | null;
  admission_id?: string | null;
  invoice_date: string;
  subtotal: string;
  discount_amount: string;
  tax_amount: string;
  total_amount: string;
  paid_amount: string;
  balance_amount: string;
  status: string;
  notes?: string | null;
  created_at: string;
  items: InvoiceItem[];
  payments: Payment[];
  refunds: Refund[];
}

export interface Medicine {
  id: string;
  medicine_code: string;
  name: string;
  generic_name?: string | null;
  category_id?: string | null;
  category_name?: string | null;
  manufacturer?: string | null;
  dosage_form?: string | null;
  strength?: string | null;
  unit: string;
  reorder_level: number;
  is_active: boolean;
  stock_available: number;
}

export interface MedicineBatch {
  id: string;
  medicine_id: string;
  medicine_name: string;
  batch_number: string;
  supplier_id?: string | null;
  purchase_date?: string | null;
  expiry_date: string;
  purchase_price: string;
  selling_price: string;
  quantity_received: number;
  quantity_available: number;
  is_expired: boolean;
}

export interface StockSummary {
  medicine_id: string;
  medicine_name: string;
  total_available: number;
  reorder_level: number;
  batches: number;
}

export interface LabTest {
  id: string;
  test_code: string;
  name: string;
  category?: string | null;
  description?: string | null;
  price: string;
  sample_type?: string | null;
  turnaround_time?: string | null;
  is_active: boolean;
}

export interface LabResult {
  id: string;
  order_item_id: string;
  result_value: string;
  result_unit?: string | null;
  reference_range?: string | null;
  interpretation?: string | null;
  verified_by?: string | null;
  verified_at?: string | null;
  status: string;
  released_to_patient: boolean;
}

export interface LabOrderItem {
  id: string;
  lab_test_id: string;
  test_code: string;
  test_name: string;
  status: string;
  price: string;
  sample?: { id: string; sample_number: string; status: string } | null;
  result?: LabResult | null;
}

export interface LabOrder {
  id: string;
  order_number: string;
  patient_id: string;
  patient_name: string;
  encounter_id?: string | null;
  doctor_id?: string | null;
  priority: string;
  status: string;
  ordered_at?: string | null;
  created_at: string;
  items: LabOrderItem[];
}

export interface Ward {
  id: string;
  branch_id: string;
  name: string;
  ward_type?: string | null;
  floor?: string | null;
  is_active: boolean;
}

export interface Bed {
  id: string;
  room_id: string;
  room_number: string;
  ward_id: string;
  ward_name: string;
  bed_number: string;
  status: string;
  current_admission_id?: string | null;
  current_patient_name?: string | null;
}

export interface Admission {
  id: string;
  admission_number: string;
  branch_id: string;
  patient_id: string;
  patient_name: string;
  attending_doctor_id: string;
  doctor_name: string;
  admission_type: string;
  admission_date: string;
  expected_discharge_date?: string | null;
  actual_discharge_date?: string | null;
  status: string;
  admission_reason?: string | null;
  bed_id?: string | null;
  bed_number?: string | null;
  ward_name?: string | null;
  room_number?: string | null;
}

export interface NotificationItem {
  id: string;
  notification_type: string;
  channel: string;
  title: string;
  message: string;
  read_at?: string | null;
  created_at: string;
}

export interface AuditLog {
  id: string;
  tenant_id?: string | null;
  actor_user_id?: string | null;
  action: string;
  resource_type?: string | null;
  resource_id?: string | null;
  metadata_json?: Record<string, unknown> | null;
  ip_address?: string | null;
  created_at: string;
}

export interface Member {
  membership_id: string;
  user_id: string;
  full_name: string;
  email: string;
  phone?: string | null;
  roles: string[];
  branch_id?: string | null;
  is_active: boolean;
  last_login_at?: string | null;
  created_at: string;
  temporary_password?: string | null;
}

export interface Role {
  id: string;
  name: string;
  description?: string | null;
  permissions: string[];
  member_count: number;
}

export interface Room {
  id: string;
  ward_id: string;
  room_number: string;
  room_type?: string | null;
  capacity: number;
}
