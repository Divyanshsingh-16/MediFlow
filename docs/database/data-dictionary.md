# Data Dictionary

Generated from the SQLAlchemy metadata in `backend/app/database/models.py`.
All timestamps are stored in UTC (`TIMESTAMPTZ` on PostgreSQL) and rendered in the organization's timezone.
Money is stored as `NUMERIC(14, 2)`, never floating point.

## `admissions`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `branch_id` | CHAR(32) | no | FK → `branches.id` |
| `patient_id` | CHAR(32) | no | FK → `patients.id` |
| `attending_doctor_id` | CHAR(32) | no | FK → `doctors.id` |
| `admission_number` | VARCHAR(40) | no | - |
| `admission_type` | VARCHAR(30) | no | - |
| `admission_date` | DATETIME | no | - |
| `expected_discharge_date` | DATE | yes | - |
| `actual_discharge_date` | DATETIME | yes | - |
| `status` | VARCHAR(30) | no | - |
| `admission_reason` | TEXT | yes | - |
| `admitted_by` | CHAR(32) | yes | FK → `users.id` |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `appointments`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `branch_id` | CHAR(32) | no | FK → `branches.id` |
| `patient_id` | CHAR(32) | no | FK → `patients.id` |
| `doctor_id` | CHAR(32) | no | FK → `doctors.id` |
| `appointment_number` | VARCHAR(40) | no | - |
| `appointment_date` | DATE | no | - |
| `start_time` | TIME | no | - |
| `end_time` | TIME | no | - |
| `appointment_type` | VARCHAR(30) | no | - |
| `status` | VARCHAR(30) | no | - |
| `booking_source` | VARCHAR(30) | no | - |
| `reason` | TEXT | yes | - |
| `created_by` | CHAR(32) | yes | FK → `users.id` |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `audit_logs`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `tenant_id` | CHAR(32) | yes | FK → `organizations.id` |
| `actor_user_id` | CHAR(32) | yes | FK → `users.id` |
| `action` | VARCHAR(100) | no | - |
| `resource_type` | VARCHAR(80) | yes | - |
| `resource_id` | VARCHAR(80) | yes | - |
| `metadata_json` | JSON | yes | - |
| `ip_address` | VARCHAR(64) | yes | - |
| `user_agent` | TEXT | yes | - |
| `created_at` | DATETIME | no | - |
| `id` | CHAR(32) | no | PK |

## `bed_allocations`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `admission_id` | CHAR(32) | no | FK → `admissions.id` |
| `bed_id` | CHAR(32) | no | FK → `beds.id` |
| `allocated_at` | DATETIME | no | - |
| `released_at` | DATETIME | yes | - |
| `status` | VARCHAR(20) | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `beds`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `room_id` | CHAR(32) | no | FK → `rooms.id` |
| `bed_number` | VARCHAR(30) | no | - |
| `status` | VARCHAR(30) | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `branches`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `name` | VARCHAR(200) | no | - |
| `branch_code` | VARCHAR(30) | no | - |
| `address` | TEXT | yes | - |
| `phone` | VARCHAR(30) | yes | - |
| `email` | VARCHAR(255) | yes | - |
| `is_active` | BOOLEAN | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `clinical_note_versions`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `clinical_note_id` | CHAR(32) | no | FK → `clinical_notes.id` |
| `version_number` | INTEGER | no | - |
| `previous_content` | TEXT | no | - |
| `changed_by` | CHAR(32) | yes | FK → `users.id` |
| `changed_at` | DATETIME | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `clinical_notes`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `encounter_id` | CHAR(32) | no | FK → `encounters.id` |
| `chief_complaint` | TEXT | yes | - |
| `history_of_present_illness` | TEXT | yes | - |
| `examination` | TEXT | yes | - |
| `assessment` | TEXT | yes | - |
| `treatment_plan` | TEXT | yes | - |
| `follow_up_date` | DATE | yes | - |
| `status` | VARCHAR(20) | no | - |
| `created_by` | CHAR(32) | yes | FK → `users.id` |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `departments`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `name` | VARCHAR(120) | no | - |
| `description` | TEXT | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `diagnoses`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `encounter_id` | CHAR(32) | no | FK → `encounters.id` |
| `diagnosis_code` | VARCHAR(30) | yes | - |
| `diagnosis_name` | VARCHAR(255) | no | - |
| `diagnosis_type` | VARCHAR(30) | no | - |
| `notes` | TEXT | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `discharge_summaries`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `admission_id` | CHAR(32) | no | FK → `admissions.id`; unique |
| `summary` | TEXT | no | - |
| `diagnosis` | TEXT | yes | - |
| `treatment_given` | TEXT | yes | - |
| `discharge_medications` | TEXT | yes | - |
| `follow_up_instructions` | TEXT | yes | - |
| `prepared_by` | CHAR(32) | yes | FK → `users.id` |
| `approved_by` | CHAR(32) | yes | FK → `users.id` |
| `finalized_at` | DATETIME | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `doctor_schedules`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `doctor_id` | CHAR(32) | no | FK → `doctors.id` |
| `branch_id` | CHAR(32) | no | FK → `branches.id` |
| `weekday` | INTEGER | no | - |
| `start_time` | TIME | no | - |
| `end_time` | TIME | no | - |
| `slot_duration_minutes` | INTEGER | no | - |
| `effective_from` | DATE | yes | - |
| `effective_until` | DATE | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `doctors`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `user_id` | CHAR(32) | no | FK → `users.id` |
| `department_id` | CHAR(32) | yes | FK → `departments.id` |
| `registration_number` | VARCHAR(80) | yes | - |
| `specialty` | VARCHAR(120) | yes | - |
| `qualifications` | VARCHAR(255) | yes | - |
| `consultation_fee` | NUMERIC(12, 2) | no | - |
| `is_active` | BOOLEAN | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `encounters`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `branch_id` | CHAR(32) | no | FK → `branches.id` |
| `patient_id` | CHAR(32) | no | FK → `patients.id` |
| `doctor_id` | CHAR(32) | no | FK → `doctors.id` |
| `appointment_id` | CHAR(32) | yes | FK → `appointments.id`; unique |
| `encounter_number` | VARCHAR(40) | no | - |
| `encounter_type` | VARCHAR(30) | no | - |
| `status` | VARCHAR(30) | no | - |
| `started_at` | DATETIME | yes | - |
| `completed_at` | DATETIME | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `invoice_items`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `invoice_id` | CHAR(32) | no | FK → `invoices.id` |
| `item_type` | VARCHAR(40) | no | - |
| `description` | VARCHAR(255) | no | - |
| `quantity` | NUMERIC(12, 2) | no | - |
| `unit_price` | NUMERIC(14, 2) | no | - |
| `discount_amount` | NUMERIC(14, 2) | no | - |
| `tax_amount` | NUMERIC(14, 2) | no | - |
| `total_amount` | NUMERIC(14, 2) | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `invoices`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `branch_id` | CHAR(32) | no | FK → `branches.id` |
| `patient_id` | CHAR(32) | no | FK → `patients.id` |
| `encounter_id` | CHAR(32) | yes | FK → `encounters.id` |
| `admission_id` | CHAR(32) | yes | FK → `admissions.id` |
| `invoice_number` | VARCHAR(40) | no | - |
| `invoice_date` | DATE | no | - |
| `subtotal` | NUMERIC(14, 2) | no | - |
| `discount_amount` | NUMERIC(14, 2) | no | - |
| `tax_amount` | NUMERIC(14, 2) | no | - |
| `total_amount` | NUMERIC(14, 2) | no | - |
| `paid_amount` | NUMERIC(14, 2) | no | - |
| `balance_amount` | NUMERIC(14, 2) | no | - |
| `status` | VARCHAR(30) | no | - |
| `notes` | TEXT | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `lab_order_items`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `order_id` | CHAR(32) | no | FK → `lab_orders.id` |
| `lab_test_id` | CHAR(32) | no | FK → `lab_tests.id` |
| `status` | VARCHAR(30) | no | - |
| `price` | NUMERIC(12, 2) | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `lab_orders`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `patient_id` | CHAR(32) | no | FK → `patients.id` |
| `encounter_id` | CHAR(32) | yes | FK → `encounters.id` |
| `doctor_id` | CHAR(32) | yes | FK → `doctors.id` |
| `order_number` | VARCHAR(40) | no | - |
| `priority` | VARCHAR(20) | no | - |
| `status` | VARCHAR(30) | no | - |
| `ordered_at` | DATETIME | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `lab_result_amendments`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `lab_result_id` | CHAR(32) | no | FK → `lab_results.id` |
| `previous_value` | TEXT | no | - |
| `new_value` | TEXT | no | - |
| `reason` | TEXT | yes | - |
| `amended_by` | CHAR(32) | yes | FK → `users.id` |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `lab_result_files`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `lab_result_id` | CHAR(32) | no | FK → `lab_results.id` |
| `storage_key` | VARCHAR(500) | no | - |
| `filename` | VARCHAR(255) | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `lab_results`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `order_item_id` | CHAR(32) | no | FK → `lab_order_items.id` |
| `result_value` | TEXT | no | - |
| `result_unit` | VARCHAR(40) | yes | - |
| `reference_range` | VARCHAR(120) | yes | - |
| `interpretation` | VARCHAR(60) | yes | - |
| `entered_by` | CHAR(32) | yes | FK → `users.id` |
| `verified_by` | CHAR(32) | yes | FK → `users.id` |
| `verified_at` | DATETIME | yes | - |
| `status` | VARCHAR(30) | no | - |
| `released_to_patient` | BOOLEAN | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `lab_samples`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `order_item_id` | CHAR(32) | no | FK → `lab_order_items.id` |
| `sample_number` | VARCHAR(40) | no | - |
| `sample_type` | VARCHAR(50) | yes | - |
| `collected_by` | CHAR(32) | yes | FK → `users.id` |
| `collected_at` | DATETIME | yes | - |
| `status` | VARCHAR(30) | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `lab_tests`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `test_code` | VARCHAR(40) | no | - |
| `name` | VARCHAR(200) | no | - |
| `category` | VARCHAR(80) | yes | - |
| `description` | TEXT | yes | - |
| `price` | NUMERIC(12, 2) | no | - |
| `sample_type` | VARCHAR(50) | yes | - |
| `turnaround_time` | VARCHAR(50) | yes | - |
| `is_active` | BOOLEAN | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `medication_administrations`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `admission_id` | CHAR(32) | no | FK → `admissions.id` |
| `prescription_item_id` | CHAR(32) | yes | FK → `prescription_items.id` |
| `administered_by` | CHAR(32) | yes | FK → `users.id` |
| `scheduled_at` | DATETIME | yes | - |
| `administered_at` | DATETIME | yes | - |
| `status` | VARCHAR(20) | no | - |
| `notes` | TEXT | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `medicine_batches`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `medicine_id` | CHAR(32) | no | FK → `medicines.id` |
| `batch_number` | VARCHAR(80) | no | - |
| `supplier_id` | CHAR(32) | yes | FK → `suppliers.id` |
| `purchase_date` | DATE | yes | - |
| `expiry_date` | DATE | no | - |
| `purchase_price` | NUMERIC(14, 2) | no | - |
| `selling_price` | NUMERIC(14, 2) | no | - |
| `quantity_received` | INTEGER | no | - |
| `quantity_available` | INTEGER | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `medicine_categories`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `name` | VARCHAR(120) | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `medicines`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `medicine_code` | VARCHAR(40) | no | - |
| `name` | VARCHAR(200) | no | - |
| `generic_name` | VARCHAR(200) | yes | - |
| `category_id` | CHAR(32) | yes | FK → `medicine_categories.id` |
| `manufacturer` | VARCHAR(200) | yes | - |
| `dosage_form` | VARCHAR(60) | yes | - |
| `strength` | VARCHAR(60) | yes | - |
| `unit` | VARCHAR(20) | no | - |
| `reorder_level` | INTEGER | no | - |
| `is_active` | BOOLEAN | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `membership_roles`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `membership_id` | CHAR(32) | no | FK → `memberships.id` |
| `role_id` | CHAR(32) | no | FK → `roles.id` |
| `id` | CHAR(32) | no | PK |

## `memberships`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `user_id` | CHAR(32) | no | FK → `users.id` |
| `branch_id` | CHAR(32) | yes | FK → `branches.id` |
| `is_active` | BOOLEAN | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `notifications`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `user_id` | CHAR(32) | yes | FK → `users.id` |
| `notification_type` | VARCHAR(60) | no | - |
| `channel` | VARCHAR(20) | no | - |
| `title` | VARCHAR(200) | no | - |
| `message` | TEXT | no | - |
| `metadata_json` | JSON | yes | - |
| `read_at` | DATETIME | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `number_sequences`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `kind` | VARCHAR(40) | no | - |
| `year` | INTEGER | no | - |
| `value` | INTEGER | no | - |
| `id` | CHAR(32) | no | PK |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `nursing_notes`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `admission_id` | CHAR(32) | no | FK → `admissions.id` |
| `patient_id` | CHAR(32) | no | FK → `patients.id` |
| `nurse_id` | CHAR(32) | yes | FK → `users.id` |
| `note` | TEXT | no | - |
| `recorded_at` | DATETIME | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `opd_tokens`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `branch_id` | CHAR(32) | no | FK → `branches.id` |
| `appointment_id` | CHAR(32) | yes | FK → `appointments.id` |
| `patient_id` | CHAR(32) | no | FK → `patients.id` |
| `doctor_id` | CHAR(32) | no | FK → `doctors.id` |
| `token_number` | INTEGER | no | - |
| `token_date` | DATE | no | - |
| `status` | VARCHAR(30) | no | - |
| `called_at` | DATETIME | yes | - |
| `completed_at` | DATETIME | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `organization_modules`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `module_key` | VARCHAR(60) | no | - |
| `is_enabled` | BOOLEAN | no | - |
| `configuration_json` | JSON | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `organizations`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `name` | VARCHAR(200) | no | - |
| `slug` | VARCHAR(100) | no | unique |
| `organization_type` | VARCHAR(30) | no | - |
| `registration_number` | VARCHAR(100) | yes | - |
| `email` | VARCHAR(255) | no | - |
| `phone` | VARCHAR(30) | yes | - |
| `address` | TEXT | yes | - |
| `logo_url` | VARCHAR(500) | yes | - |
| `timezone` | VARCHAR(60) | no | - |
| `currency` | VARCHAR(10) | no | - |
| `status` | VARCHAR(30) | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |

## `password_reset_tokens`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `user_id` | CHAR(32) | no | FK → `users.id` |
| `token_hash` | VARCHAR(128) | no | unique |
| `expires_at` | DATETIME | no | - |
| `used_at` | DATETIME | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |

## `patient_allergies`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `patient_id` | CHAR(32) | no | FK → `patients.id` |
| `allergen` | VARCHAR(150) | no | - |
| `reaction` | VARCHAR(255) | yes | - |
| `severity` | VARCHAR(20) | yes | - |
| `notes` | TEXT | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `patient_consents`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `patient_id` | CHAR(32) | no | FK → `patients.id` |
| `consent_type` | VARCHAR(80) | no | - |
| `status` | VARCHAR(20) | no | - |
| `recorded_by` | CHAR(32) | yes | FK → `users.id` |
| `recorded_at` | DATETIME | yes | - |
| `revoked_at` | DATETIME | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `patient_contacts`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `patient_id` | CHAR(32) | no | FK → `patients.id` |
| `contact_name` | VARCHAR(150) | no | - |
| `relationship` | VARCHAR(50) | yes | - |
| `phone` | VARCHAR(20) | yes | - |
| `is_primary` | BOOLEAN | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `patient_correction_requests`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `patient_id` | CHAR(32) | no | FK → `patients.id` |
| `requested_by` | CHAR(32) | yes | FK → `users.id` |
| `field_name` | VARCHAR(60) | no | - |
| `current_value` | VARCHAR(500) | yes | - |
| `requested_value` | VARCHAR(500) | no | - |
| `reason` | VARCHAR(500) | yes | - |
| `status` | VARCHAR(20) | no | - |
| `reviewed_by` | CHAR(32) | yes | FK → `users.id` |
| `reviewed_at` | DATETIME | yes | - |
| `review_notes` | VARCHAR(500) | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `patient_documents`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `patient_id` | CHAR(32) | no | FK → `patients.id` |
| `document_type` | VARCHAR(60) | no | - |
| `storage_key` | VARCHAR(500) | no | - |
| `original_filename` | VARCHAR(255) | no | - |
| `content_type` | VARCHAR(120) | yes | - |
| `size_bytes` | INTEGER | yes | - |
| `uploaded_by` | CHAR(32) | yes | FK → `users.id` |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `patient_identifiers`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `patient_id` | CHAR(32) | no | FK → `patients.id` |
| `identifier_type` | VARCHAR(50) | no | - |
| `identifier_value` | VARCHAR(120) | no | - |
| `issuing_authority` | VARCHAR(150) | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `patient_portal_accounts`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `patient_id` | CHAR(32) | no | FK → `patients.id` |
| `user_id` | CHAR(32) | no | FK → `users.id` |
| `status` | VARCHAR(20) | no | - |
| `invited_by` | CHAR(32) | yes | FK → `users.id` |
| `linked_at` | DATETIME | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `patients`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `patient_number` | VARCHAR(40) | no | - |
| `first_name` | VARCHAR(100) | no | - |
| `last_name` | VARCHAR(100) | no | - |
| `date_of_birth` | DATE | yes | - |
| `gender` | VARCHAR(20) | yes | - |
| `blood_group` | VARCHAR(10) | yes | - |
| `phone` | VARCHAR(20) | yes | - |
| `email` | VARCHAR(255) | yes | - |
| `address` | TEXT | yes | - |
| `emergency_contact_name` | VARCHAR(150) | yes | - |
| `emergency_contact_phone` | VARCHAR(20) | yes | - |
| `registration_date` | DATE | no | - |
| `status` | VARCHAR(20) | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `payments`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `invoice_id` | CHAR(32) | no | FK → `invoices.id` |
| `receipt_number` | VARCHAR(40) | no | - |
| `amount` | NUMERIC(14, 2) | no | - |
| `payment_method` | VARCHAR(30) | no | - |
| `transaction_reference` | VARCHAR(120) | yes | - |
| `status` | VARCHAR(20) | no | - |
| `received_by` | CHAR(32) | yes | FK → `users.id` |
| `paid_at` | DATETIME | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `permissions`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `key` | VARCHAR(100) | no | unique |
| `description` | TEXT | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |

## `pharmacy_purchase_items`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `purchase_id` | CHAR(32) | no | FK → `pharmacy_purchases.id` |
| `medicine_id` | CHAR(32) | no | FK → `medicines.id` |
| `batch_id` | CHAR(32) | yes | FK → `medicine_batches.id` |
| `quantity` | INTEGER | no | - |
| `unit_cost` | NUMERIC(14, 2) | no | - |
| `total_cost` | NUMERIC(14, 2) | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `pharmacy_purchases`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `supplier_id` | CHAR(32) | yes | FK → `suppliers.id` |
| `purchase_number` | VARCHAR(40) | no | - |
| `purchase_date` | DATE | no | - |
| `total_amount` | NUMERIC(14, 2) | no | - |
| `status` | VARCHAR(20) | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `pharmacy_sale_items`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `sale_id` | CHAR(32) | no | FK → `pharmacy_sales.id` |
| `medicine_id` | CHAR(32) | no | FK → `medicines.id` |
| `batch_id` | CHAR(32) | no | FK → `medicine_batches.id` |
| `quantity` | INTEGER | no | - |
| `unit_price` | NUMERIC(14, 2) | no | - |
| `total_amount` | NUMERIC(14, 2) | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `pharmacy_sales`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `patient_id` | CHAR(32) | yes | FK → `patients.id` |
| `invoice_id` | CHAR(32) | yes | FK → `invoices.id` |
| `prescription_id` | CHAR(32) | yes | FK → `prescriptions.id` |
| `sale_number` | VARCHAR(40) | no | - |
| `sale_date` | DATE | no | - |
| `total_amount` | NUMERIC(14, 2) | no | - |
| `status` | VARCHAR(20) | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `prescription_items`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `prescription_id` | CHAR(32) | no | FK → `prescriptions.id` |
| `medicine_id` | CHAR(32) | yes | FK → `medicines.id` |
| `medicine_name` | VARCHAR(200) | no | - |
| `dosage` | VARCHAR(100) | no | - |
| `route` | VARCHAR(50) | yes | - |
| `frequency` | VARCHAR(50) | yes | - |
| `duration` | VARCHAR(50) | yes | - |
| `quantity` | INTEGER | no | - |
| `instructions` | TEXT | yes | - |
| `dispensed_quantity` | INTEGER | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `prescriptions`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `patient_id` | CHAR(32) | no | FK → `patients.id` |
| `encounter_id` | CHAR(32) | no | FK → `encounters.id` |
| `doctor_id` | CHAR(32) | no | FK → `doctors.id` |
| `prescription_number` | VARCHAR(40) | no | - |
| `status` | VARCHAR(30) | no | - |
| `instructions` | TEXT | yes | - |
| `released_to_patient` | BOOLEAN | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `refresh_tokens`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `user_id` | CHAR(32) | no | FK → `users.id` |
| `tenant_id` | CHAR(32) | yes | FK → `organizations.id` |
| `token_hash` | VARCHAR(128) | no | unique |
| `expires_at` | DATETIME | no | - |
| `revoked_at` | DATETIME | yes | - |
| `user_agent` | TEXT | yes | - |
| `ip_address` | VARCHAR(64) | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |

## `refunds`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `payment_id` | CHAR(32) | no | FK → `payments.id` |
| `amount` | NUMERIC(14, 2) | no | - |
| `reason` | TEXT | no | - |
| `status` | VARCHAR(20) | no | - |
| `approved_by` | CHAR(32) | yes | FK → `users.id` |
| `refunded_at` | DATETIME | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `role_permissions`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `role_id` | CHAR(32) | no | FK → `roles.id` |
| `permission_id` | CHAR(32) | no | FK → `permissions.id` |
| `id` | CHAR(32) | no | PK |

## `roles`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `tenant_id` | CHAR(32) | yes | FK → `organizations.id` |
| `name` | VARCHAR(100) | no | - |
| `description` | TEXT | yes | - |
| `is_platform` | BOOLEAN | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |

## `rooms`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `ward_id` | CHAR(32) | no | FK → `wards.id` |
| `room_number` | VARCHAR(30) | no | - |
| `room_type` | VARCHAR(60) | yes | - |
| `capacity` | INTEGER | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `staff`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `user_id` | CHAR(32) | no | FK → `users.id` |
| `employee_code` | VARCHAR(40) | yes | - |
| `department_id` | CHAR(32) | yes | FK → `departments.id` |
| `designation` | VARCHAR(120) | yes | - |
| `joining_date` | DATE | yes | - |
| `employment_status` | VARCHAR(30) | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `stock_transactions`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `medicine_id` | CHAR(32) | no | FK → `medicines.id` |
| `batch_id` | CHAR(32) | no | FK → `medicine_batches.id` |
| `transaction_type` | VARCHAR(40) | no | - |
| `quantity` | INTEGER | no | - |
| `reference_type` | VARCHAR(40) | yes | - |
| `reference_id` | CHAR(32) | yes | - |
| `notes` | VARCHAR(500) | yes | - |
| `performed_by` | CHAR(32) | yes | FK → `users.id` |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `subscription_plans`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `name` | VARCHAR(100) | no | unique |
| `description` | TEXT | yes | - |
| `limits_json` | JSON | yes | - |
| `modules_json` | JSON | yes | - |
| `price_monthly` | NUMERIC(12, 2) | no | - |
| `is_active` | BOOLEAN | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |

## `subscriptions`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `plan_id` | CHAR(32) | no | FK → `subscription_plans.id` |
| `status` | VARCHAR(30) | no | - |
| `starts_at` | DATETIME | no | - |
| `expires_at` | DATETIME | yes | - |
| `trial_ends_at` | DATETIME | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `suppliers`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `name` | VARCHAR(200) | no | - |
| `contact_person` | VARCHAR(150) | yes | - |
| `phone` | VARCHAR(30) | yes | - |
| `email` | VARCHAR(255) | yes | - |
| `address` | TEXT | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `users`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `email` | VARCHAR(255) | no | unique |
| `phone` | VARCHAR(30) | yes | - |
| `password_hash` | VARCHAR(255) | no | - |
| `full_name` | VARCHAR(200) | no | - |
| `is_active` | BOOLEAN | no | - |
| `is_platform_admin` | BOOLEAN | no | - |
| `email_verified_at` | DATETIME | yes | - |
| `last_login_at` | DATETIME | yes | - |
| `failed_login_attempts` | INTEGER | no | - |
| `locked_until` | DATETIME | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |

## `vitals`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `encounter_id` | CHAR(32) | no | FK → `encounters.id` |
| `height` | NUMERIC(6, 2) | yes | - |
| `weight` | NUMERIC(6, 2) | yes | - |
| `temperature` | NUMERIC(5, 2) | yes | - |
| `pulse` | INTEGER | yes | - |
| `blood_pressure_systolic` | INTEGER | yes | - |
| `blood_pressure_diastolic` | INTEGER | yes | - |
| `respiratory_rate` | INTEGER | yes | - |
| `oxygen_saturation` | INTEGER | yes | - |
| `recorded_by` | CHAR(32) | yes | FK → `users.id` |
| `recorded_at` | DATETIME | yes | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `waiting_queue_events`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `token_id` | CHAR(32) | no | FK → `opd_tokens.id` |
| `event_type` | VARCHAR(30) | no | - |
| `performed_by` | CHAR(32) | yes | FK → `users.id` |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |

## `wards`

| Column | Type | Null | Key / reference |
|---|---|---|---|
| `branch_id` | CHAR(32) | no | FK → `branches.id` |
| `name` | VARCHAR(120) | no | - |
| `ward_type` | VARCHAR(60) | yes | - |
| `floor` | VARCHAR(30) | yes | - |
| `is_active` | BOOLEAN | no | - |
| `id` | CHAR(32) | no | PK |
| `created_at` | DATETIME | no | - |
| `updated_at` | DATETIME | no | - |
| `tenant_id` | CHAR(32) | no | FK → `organizations.id` |
