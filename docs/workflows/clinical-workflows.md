# Clinical Workflows

## Organization onboarding

1. Visitor submits organization details, type and administrator account.
2. Slug and admin email uniqueness are validated.
3. Organization, first branch, administrator user and membership are created.
4. Default roles and permissions are seeded; the administrator gets
   `Hospital Admin`.
5. Modules are enabled according to organization type (clinic modules only, or
   the full hospital set including IPD/nursing/discharge).
6. A 30-day trial subscription is created.
7. A session is returned and the dashboard opens.

## Patient registration and appointment

1. Reception searches by name, phone or patient number.
2. If absent, they register the patient; the server allocates a per-tenant
   `PAT-…` number.
3. Reception picks branch, patient, doctor and date.
4. `/appointments/availability` returns slots from the doctor's schedule minus
   existing active appointments.
5. Booking locks the doctor row, re-checks overlap, and rejects conflicts with
   `409`; the appointment number is generated in the same transaction.
6. The appointment appears in the doctor's day view and can be confirmed,
   rescheduled, cancelled, checked in or turned into an encounter.

## Walk-in and OPD

1. Reception registers/identifies the patient and selects a doctor.
2. `POST /opd/tokens` allocates the next token for that branch/day and marks a
   linked appointment `checked_in`.
3. Queue events record created/called/consultation_started/completed/skipped.
4. Doctor calls the token, opens the consultation, and MediFlow starts an
   encounter linked to the appointment when one exists.
5. Token completion follows the consultation.

## Doctor consultation and prescription

1. Doctor opens the encounter workspace.
2. Patient demographics, allergies and previous vitals are loaded.
3. Vitals and diagnoses are recorded.
4. Clinical notes can be saved as draft or finalized. Editing a finalized note
   requires a reason and writes a `clinical_note_versions` snapshot.
5. Prescription items are added manually (no auto-generation); medicine ids
   must belong to the tenant catalogue when supplied.
6. Optional lab tests are ordered.
7. Follow-up date is saved with the note.
8. The encounter is completed; completed encounters are read-only.
9. Releasing the prescription makes it visible in the patient portal.

## Billing

1. Authorized staff create an invoice with line items.
2. The server computes subtotal, discounts, tax, total and balance.
3. Partial or full payments are recorded under an invoice row lock; overpayment
   is rejected.
4. Receipts are generated from persisted records.
5. Refund requests require approval by a user with `payments.refund`; approval
   restores the invoice balance and preserves history.

## Patient portal

1. Staff invite the patient by email from the patient record.
2. A user with the `Patient` role and a `patient_portal_account` is linked to
   exactly one patient in that tenant.
3. The patient logs in like staff, then lands in the portal.
4. The portal exposes only released prescriptions, verified/released lab
   results, their invoices, their documents and appointment requests.
5. Contact updates are limited to permitted fields; other corrections are
   submitted as requests reviewed by staff.
