# API Endpoint Catalogue

Generated from the FastAPI OpenAPI schema. Run the backend and open `/api/docs`
for interactive documentation.

## Appointments

| Method | Path | Summary | Access |
|---|---|---|---|
| `GET` | `/api/v1/appointments` | List Appointments | auth |
| `POST` | `/api/v1/appointments` | Book Appointment | auth |
| `GET` | `/api/v1/appointments/availability` | Get Availability | auth |
| `GET` | `/api/v1/appointments/{appointment_id}` | Read Appointment | auth |
| `PATCH` | `/api/v1/appointments/{appointment_id}` | Update Appointment | auth |
| `POST` | `/api/v1/appointments/{appointment_id}/cancel` | Cancel Appointment | auth |
| `POST` | `/api/v1/appointments/{appointment_id}/reschedule` | Reschedule Appointment | auth |

## Audit

| Method | Path | Summary | Access |
|---|---|---|---|
| `GET` | `/api/v1/audit-logs` | List Audit Logs | auth |

## Auth

| Method | Path | Summary | Access |
|---|---|---|---|
| `POST` | `/api/v1/auth/forgot-password` | Forgot Password | public |
| `POST` | `/api/v1/auth/login` | Login | public |
| `POST` | `/api/v1/auth/logout` | Logout | public |
| `GET` | `/api/v1/auth/me` | Me | auth |
| `GET` | `/api/v1/auth/memberships` | Memberships | auth |
| `POST` | `/api/v1/auth/refresh` | Refresh | public |
| `POST` | `/api/v1/auth/register-organization` | Register Organization | public |
| `POST` | `/api/v1/auth/reset-password` | Reset Password | public |

## Billing

| Method | Path | Summary | Access |
|---|---|---|---|
| `GET` | `/api/v1/invoices` | List Invoices | auth |
| `POST` | `/api/v1/invoices` | Add Invoice | auth |
| `GET` | `/api/v1/invoices/{invoice_id}` | Read Invoice | auth |
| `POST` | `/api/v1/invoices/{invoice_id}/payments` | Add Payment | auth |
| `GET` | `/api/v1/invoices/{invoice_id}/payments` | List Payments | auth |
| `GET` | `/api/v1/invoices/{invoice_id}/receipt` | Invoice Receipt | auth |
| `GET` | `/api/v1/payments/{payment_id}/receipt` | Payment Receipt | auth |
| `POST` | `/api/v1/payments/{payment_id}/refunds` | Create Refund | auth |
| `POST` | `/api/v1/refunds/{refund_id}/approve` | Approve | auth |
| `POST` | `/api/v1/refunds/{refund_id}/reject` | Reject | auth |

## Clinical Records

| Method | Path | Summary | Access |
|---|---|---|---|
| `POST` | `/api/v1/encounters` | Start Encounter | auth |
| `GET` | `/api/v1/encounters/{encounter_id}` | Read Encounter | auth |
| `PATCH` | `/api/v1/encounters/{encounter_id}` | Edit Encounter | auth |
| `POST` | `/api/v1/encounters/{encounter_id}/diagnoses` | Add Diagnosis | auth |
| `POST` | `/api/v1/encounters/{encounter_id}/notes` | Create Note | auth |
| `PATCH` | `/api/v1/encounters/{encounter_id}/notes/{note_id}` | Amend Note | auth |
| `GET` | `/api/v1/encounters/{encounter_id}/notes/{note_id}/versions` | Note Versions | auth |
| `POST` | `/api/v1/encounters/{encounter_id}/vitals` | Record Vitals | auth |
| `GET` | `/api/v1/patients/{patient_id}/medical-history` | Medical History | auth |

## Doctors And Staff

| Method | Path | Summary | Access |
|---|---|---|---|
| `GET` | `/api/v1/departments` | List Departments | auth |
| `POST` | `/api/v1/departments` | Create Department | auth |
| `GET` | `/api/v1/doctors` | List Doctors | auth |
| `POST` | `/api/v1/doctors` | Create Doctor | auth |
| `PATCH` | `/api/v1/doctors/{doctor_id}` | Update Doctor | auth |
| `GET` | `/api/v1/doctors/{doctor_id}/schedules` | List Schedules | auth |
| `POST` | `/api/v1/doctors/{doctor_id}/schedules` | Create Schedule | auth |
| `GET` | `/api/v1/staff` | List Staff | auth |
| `POST` | `/api/v1/staff` | Create Staff | auth |
| `PATCH` | `/api/v1/staff/{staff_id}` | Update Staff | auth |

## Ipd

| Method | Path | Summary | Access |
|---|---|---|---|
| `POST` | `/api/v1/admissions` | Admit Patient | auth |
| `GET` | `/api/v1/admissions` | List Admissions | auth |
| `GET` | `/api/v1/admissions/{admission_id}` | Read Admission | auth |
| `POST` | `/api/v1/admissions/{admission_id}/discharge` | Discharge Patient | auth |
| `POST` | `/api/v1/admissions/{admission_id}/medications` | Add Medication Admin | auth |
| `POST` | `/api/v1/admissions/{admission_id}/nursing-notes` | Add Nursing Note | auth |
| `POST` | `/api/v1/admissions/{admission_id}/transfer-bed` | Transfer | auth |
| `GET` | `/api/v1/beds` | List Beds | auth |
| `POST` | `/api/v1/beds` | Add Bed | auth |
| `GET` | `/api/v1/beds/availability` | Bed Availability | auth |
| `GET` | `/api/v1/rooms` | List Rooms | auth |
| `POST` | `/api/v1/rooms` | Add Room | auth |
| `GET` | `/api/v1/wards` | List Wards | auth |
| `POST` | `/api/v1/wards` | Add Ward | auth |
| `PATCH` | `/api/v1/wards/{ward_id}` | Edit Ward | auth |

## Laboratory

| Method | Path | Summary | Access |
|---|---|---|---|
| `POST` | `/api/v1/laboratory/orders` | Place Order | auth |
| `GET` | `/api/v1/laboratory/orders` | List Orders | auth |
| `GET` | `/api/v1/laboratory/orders/{order_id}` | Read Order | auth |
| `POST` | `/api/v1/laboratory/results` | Add Result | auth |
| `PATCH` | `/api/v1/laboratory/results/{result_id}` | Amend | auth |
| `GET` | `/api/v1/laboratory/results/{result_id}/amendments` | Amendments | auth |
| `POST` | `/api/v1/laboratory/results/{result_id}/release` | Release | auth |
| `GET` | `/api/v1/laboratory/results/{result_id}/report` | Result Report | auth |
| `POST` | `/api/v1/laboratory/results/{result_id}/verify` | Verify | auth |
| `POST` | `/api/v1/laboratory/samples/collect` | Collect | auth |
| `GET` | `/api/v1/laboratory/tests` | List Tests | auth |
| `POST` | `/api/v1/laboratory/tests` | Add Test | auth |
| `PATCH` | `/api/v1/laboratory/tests/{test_id}` | Edit Test | auth |

## Notifications

| Method | Path | Summary | Access |
|---|---|---|---|
| `GET` | `/api/v1/notifications` | List Notifications | auth |
| `POST` | `/api/v1/notifications/read-all` | Read All | auth |
| `POST` | `/api/v1/notifications/{notification_id}/read` | Read Notification | auth |

## Opd

| Method | Path | Summary | Access |
|---|---|---|---|
| `GET` | `/api/v1/opd/queue` | Queue | auth |
| `POST` | `/api/v1/opd/tokens` | Create Token | auth |
| `POST` | `/api/v1/opd/tokens/{token_id}/call` | Call Token | auth |
| `POST` | `/api/v1/opd/tokens/{token_id}/complete` | Complete Token | auth |
| `GET` | `/api/v1/opd/tokens/{token_id}/events` | Token Events | auth |
| `POST` | `/api/v1/opd/tokens/{token_id}/skip` | Skip Token | auth |
| `POST` | `/api/v1/opd/tokens/{token_id}/start` | Start Consultation | auth |

## Organizations

| Method | Path | Summary | Access |
|---|---|---|---|
| `GET` | `/api/v1/organizations/current` | Get Current | auth |
| `PATCH` | `/api/v1/organizations/current` | Update Current | auth |
| `GET` | `/api/v1/organizations/current/branches` | List Branches | auth |
| `POST` | `/api/v1/organizations/current/branches` | Create Branch Endpoint | auth |
| `PATCH` | `/api/v1/organizations/current/branches/{branch_id}` | Update Branch | auth |
| `GET` | `/api/v1/organizations/current/modules` | List Modules | auth |
| `PATCH` | `/api/v1/organizations/current/modules` | Update Modules | auth |
| `GET` | `/api/v1/organizations/current/subscription` | Get Subscription | auth |

## Patient Portal

| Method | Path | Summary | Access |
|---|---|---|---|
| `GET` | `/api/v1/correction-requests` | List Corrections | auth |
| `POST` | `/api/v1/correction-requests/{request_id}/review` | Review Correction | auth |
| `GET` | `/api/v1/portal/appointments` | Portal Appointments | auth |
| `POST` | `/api/v1/portal/appointments` | Request Appointment | auth |
| `GET` | `/api/v1/portal/correction-requests` | My Corrections | auth |
| `POST` | `/api/v1/portal/correction-requests` | Request Correction | auth |
| `GET` | `/api/v1/portal/doctors` | Portal Doctors | auth |
| `GET` | `/api/v1/portal/documents` | Portal Documents | auth |
| `GET` | `/api/v1/portal/documents/{document_id}/download` | Portal Document Download | auth |
| `GET` | `/api/v1/portal/documents/{document_id}/download-url` | Portal Document Url | auth |
| `POST` | `/api/v1/portal/invitations` | Invite Patient | auth |
| `GET` | `/api/v1/portal/invoices` | Portal Invoices | auth |
| `GET` | `/api/v1/portal/lab-reports` | Portal Lab Reports | auth |
| `GET` | `/api/v1/portal/prescriptions` | Portal Prescriptions | auth |
| `GET` | `/api/v1/portal/profile` | Profile | auth |
| `PATCH` | `/api/v1/portal/profile` | Update Profile | auth |

## Patients

| Method | Path | Summary | Access |
|---|---|---|---|
| `GET` | `/api/v1/patients` | List Patients | auth |
| `POST` | `/api/v1/patients` | Register Patient | auth |
| `GET` | `/api/v1/patients/{patient_id}` | Read Patient | auth |
| `PATCH` | `/api/v1/patients/{patient_id}` | Edit Patient | auth |
| `GET` | `/api/v1/patients/{patient_id}/allergies` | List Allergies | auth |
| `POST` | `/api/v1/patients/{patient_id}/allergies` | Add Allergy | auth |
| `GET` | `/api/v1/patients/{patient_id}/appointments` | Patient Appointments | auth |
| `GET` | `/api/v1/patients/{patient_id}/contacts` | List Contacts | auth |
| `POST` | `/api/v1/patients/{patient_id}/contacts` | Add Contact | auth |
| `GET` | `/api/v1/patients/{patient_id}/documents` | List Documents | auth |
| `POST` | `/api/v1/patients/{patient_id}/documents` | Upload Document | auth |
| `GET` | `/api/v1/patients/{patient_id}/documents/{document_id}/download` | Download Document | auth |
| `GET` | `/api/v1/patients/{patient_id}/documents/{document_id}/download-url` | Document Download Url | auth |
| `GET` | `/api/v1/patients/{patient_id}/timeline` | Timeline | auth |

## Pharmacy

| Method | Path | Summary | Access |
|---|---|---|---|
| `GET` | `/api/v1/pharmacy/batches` | List Batches | auth |
| `GET` | `/api/v1/pharmacy/categories` | List Categories | auth |
| `POST` | `/api/v1/pharmacy/categories` | Add Category | auth |
| `POST` | `/api/v1/pharmacy/dispense` | Dispense | auth |
| `GET` | `/api/v1/pharmacy/expiring` | Expiring Batches | auth |
| `GET` | `/api/v1/pharmacy/low-stock` | Low Stock | auth |
| `GET` | `/api/v1/pharmacy/medicines` | List Medicines | auth |
| `POST` | `/api/v1/pharmacy/medicines` | Add Medicine | auth |
| `PATCH` | `/api/v1/pharmacy/medicines/{medicine_id}` | Edit Medicine | auth |
| `POST` | `/api/v1/pharmacy/purchases` | Add Purchase | auth |
| `GET` | `/api/v1/pharmacy/purchases` | List Purchases | auth |
| `POST` | `/api/v1/pharmacy/sales` | Add Sale | auth |
| `GET` | `/api/v1/pharmacy/sales` | List Sales | auth |
| `GET` | `/api/v1/pharmacy/stock` | Stock Summary | auth |
| `POST` | `/api/v1/pharmacy/stock-adjustments` | Stock Adjustment | auth |
| `GET` | `/api/v1/pharmacy/stock-transactions` | Stock Transactions | auth |
| `GET` | `/api/v1/pharmacy/suppliers` | List Suppliers | auth |
| `POST` | `/api/v1/pharmacy/suppliers` | Add Supplier | auth |

## Prescriptions

| Method | Path | Summary | Access |
|---|---|---|---|
| `POST` | `/api/v1/prescriptions` | Issue Prescription | auth |
| `GET` | `/api/v1/prescriptions` | List Prescriptions | auth |
| `GET` | `/api/v1/prescriptions/patients/{patient_id}/prescriptions` | Patient Prescriptions | auth |
| `GET` | `/api/v1/prescriptions/{prescription_id}` | Read Prescription | auth |
| `GET` | `/api/v1/prescriptions/{prescription_id}/pdf` | Prescription Pdf | auth |
| `PATCH` | `/api/v1/prescriptions/{prescription_id}/release` | Release Prescription | auth |

## Reports

| Method | Path | Summary | Access |
|---|---|---|---|
| `GET` | `/api/v1/reports/appointments` | Appointment Report | auth |
| `GET` | `/api/v1/reports/bed-occupancy` | Bed Occupancy | auth |
| `GET` | `/api/v1/reports/dashboard` | Dashboard | auth |
| `GET` | `/api/v1/reports/laboratory` | Laboratory Report | auth |
| `GET` | `/api/v1/reports/patients` | Patient Report | auth |
| `GET` | `/api/v1/reports/pharmacy` | Pharmacy Report | auth |
| `GET` | `/api/v1/reports/revenue` | Revenue | auth |

## Super Admin

| Method | Path | Summary | Access |
|---|---|---|---|
| `GET` | `/api/v1/super-admin/audit-logs` | Platform Audit | auth |
| `GET` | `/api/v1/super-admin/organizations` | List Organizations | auth |
| `GET` | `/api/v1/super-admin/organizations/{organization_id}` | Organization Detail | auth |
| `PATCH` | `/api/v1/super-admin/organizations/{organization_id}/status` | Set Organization Status | auth |
| `GET` | `/api/v1/super-admin/plans` | List Plans | auth |
| `POST` | `/api/v1/super-admin/plans` | Create Plan | auth |
| `PATCH` | `/api/v1/super-admin/plans/{plan_id}` | Update Plan | auth |
| `GET` | `/api/v1/super-admin/stats` | Platform Stats | auth |

## System

| Method | Path | Summary | Access |
|---|---|---|---|
| `GET` | `/health` | Health | public |

## Users And Roles

| Method | Path | Summary | Access |
|---|---|---|---|
| `GET` | `/api/v1/permissions` | List Permissions | auth |
| `GET` | `/api/v1/roles` | List Roles | auth |
| `POST` | `/api/v1/roles` | Create Role | auth |
| `PATCH` | `/api/v1/roles/{role_id}` | Update Role | auth |
| `GET` | `/api/v1/users` | List Users | auth |
| `POST` | `/api/v1/users` | Create User | auth |
| `PATCH` | `/api/v1/users/{membership_id}` | Update User | auth |
