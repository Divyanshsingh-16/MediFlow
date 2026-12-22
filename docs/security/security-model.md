# Security Model

Healthcare data is sensitive. MediFlow treats security as a product
requirement.

## Assets and trust boundaries

- Patient identity, clinical notes, prescriptions, lab results, financial records.
- Staff identities, roles and audit history.
- Tenant boundary: one organization must never read or mutate another's data.
- Platform boundary: Super Admin actions are restricted and audited.

## Authentication controls

| Control | Implementation |
|---|---|
| Password hashing | Argon2id (`argon2-cffi` defaults) |
| Access tokens | JWT, HS256, 30 min default, include membership + tenant |
| Refresh tokens | 48-byte random, SHA-256 hash stored, rotated, revocable |
| Browser token storage | Access token in memory; refresh token HttpOnly SameSite=Lax cookie |
| Login throttling | Failed-attempt counter and time-based lockout |
| Password reset | Single-use hashed token, expiry, revokes all refresh tokens |
| Logout | Revokes the presented refresh token and clears the cookie |

Production must set `SECRET_KEY` to a strong random value and `COOKIE_SECURE=true`
behind TLS.

## Authorization controls

- Permission checks on the backend for every protected route.
- Tenant id only from the signed membership claim.
- Branch-scoped memberships enforced by `enforce_branch`.
- Doctors can only modify encounters assigned to their own doctor profile
  (admins without a doctor profile manage all).
- Patient portal identity is resolved from `patient_portal_accounts`; a patient
  only sees records explicitly released and linked to their patient id.
- Super Admin routes require `is_platform_admin`, are separate from tenant
  routes and are audited with actor and target organization.

## Data protection

- Parameterized SQLAlchemy queries (no string-built SQL).
- Uploads: extension/content-type allowlist, size limit, generated storage keys,
  path resolution confined to the storage root.
- Downloads use short-lived HMAC-signed URLs plus an authenticated ownership
  check.
- No card numbers, CVVs or banking credentials are stored.
- Logs avoid passwords, tokens and clinical content; the dev-only password reset
  token is logged only outside production.
- CORS allowlist, security headers (`nosniff`, `DENY`, no-referrer), request
  ids, and Pydantic validation.
- Per-IP rate limiting on authentication endpoints (60 requests/minute by
  default). The in-process limiter should be backed by Redis when running
  multiple API replicas.
- Secrets through environment variables; `.env` is git-ignored and CI scans for
  leaked secrets.

## Audit

`audit_logs` is append-only from application workflows: there are no update or
delete endpoints, and the table has no `updated_at`. A database trigger also
rejects `UPDATE` and `DELETE` on `audit_logs` (PostgreSQL and SQLite), so even a
buggy query cannot rewrite history. Events include login and
failed login, user/role changes, patient document upload/download, clinical
records, prescriptions, invoices/payments/refunds, stock adjustments, lab
verification/release, admissions/discharge and platform administration.

## Tenant isolation testing

`backend/tests/test_tenant_isolation.py` proves tenant A cannot read or update
tenant B patients, appointments, invoices, documents, pharmacy or laboratory
records, and that a tenant id supplied by the client does not switch context.

## Remaining hardening items

- PostgreSQL RLS as a second layer (planned).
- External secret manager and KMS-backed encryption at rest.
- Email/SMS provider credentials and templates.
- CSRF tokens if cookie-authenticated state-changing endpoints are added.
- Automated dependency scanning is configured in GitHub Actions.
