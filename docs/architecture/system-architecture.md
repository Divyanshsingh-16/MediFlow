# System Architecture

## Overview

MediFlow is a multi-tenant SaaS HMS built as a modular monolith. A single
FastAPI deployment serves every organization; tenant isolation is enforced in
the data-access layer and backed by database constraints.

```text
Browser (Angular SPA)
   |
   | HTTPS, HttpOnly refresh cookie + short-lived bearer access token
   v
nginx  ──────────────►  FastAPI /api/v1
                           │
                           ├── PostgreSQL (shared schema, tenant_id)
                           ├── Redis (Celery broker, rate-limit backing)
                           ├── Celery worker / beat
                           └── document storage (local volume or S3-compatible)
```

## Backend modules

`backend/app/modules/<domain>` contains, per domain:

- `models.py` – SQLAlchemy 2.x ORM entities.
- `schemas.py` – Pydantic v2 request/response contracts.
- `service.py` – business rules, transactions and reusable queries.
- `router.py` – HTTP endpoints, permission/tenant dependencies.

Cross-cutting code lives in `core/` (configuration, security, dependencies,
permissions, errors), `common/` (numbering, pagination, PDF, storage, audit) and
`tasks/` (Celery jobs).

## Multi-tenancy

- Shared database, shared tables, `tenant_id` on tenant-owned rows.
- The access token embeds `membership_id` and `tenant_id`, signed by the server.
- `get_auth_context()` reloads the membership, checks that it is active and the
  organization is active, then loads roles and permission keys.
- No endpoint accepts a tenant id from the client. Queries always compare
  `Model.tenant_id == ctx.tenant_id`.
- Child resources are resolved through their tenant-scoped parent.
- Platform Super Admin routes use a separate `require_platform_admin`
  dependency and are audited.
- Membership can be branch-scoped; `enforce_branch()` rejects other branches.

PostgreSQL Row-Level Security is a planned additional defense; the application
level enforcement and cross-tenant test suite are the current primary control.

## Authentication

- Argon2id password hashing (`argon2-cffi`).
- Short-lived JWT access tokens (30 minutes by default).
- Opaque refresh tokens stored as SHA-256 hashes, rotated on every refresh and
  revocable on logout/password reset. Browsers receive the refresh token in an
  HttpOnly, SameSite=Lax cookie scoped to `/api/v1/auth`.
- Progressive lockout after repeated failed logins (`users.locked_until`).
- Password reset uses single-use, expiring hashed tokens.
- The Angular client keeps the access token in memory only and silently
  refreshes on reload or 401.

## Authorization

Roles belong to an organization (platform roles are separate). Permissions are
global keys attached to roles. A membership may have several roles; the union
of their permissions forms the request context. The frontend hides navigation
using the same permission list, but the backend is the security boundary.

## Transactions and concurrency

- Appointment booking locks the doctor row before checking overlaps.
- Payments lock the invoice row and validate against the remaining balance.
- Refund approval locks the refund, payment and invoice before adjusting totals.
- Pharmacy dispensing locks batches in expiry order (FEFO) and appends to the
  stock ledger.
- Bed allocation locks the bed row; a partial unique index on active
  allocations is the final guard against double occupancy.
- All multi-record clinical/financial operations run in one database
  transaction and roll back entirely on failure.

## Frontend

Angular 22 standalone application:

- `core/` – API client, auth state (signals), guards, interceptors, models.
- `layouts/` – staff workspace, patient portal.
- `shared/` – UI primitives, formatting, navigation.
- `features/` – lazy-loaded pages for each domain.
- Route guards check authentication and roles; permission-aware navigation and
  module enablement come from the session payload.

## Background jobs

Celery + Redis run appointment reminders, expiring-batch alerts and low-stock
alerts. The notification service is channel-abstracted (`in_app` today; email
and SMS/WhatsApp providers are integration points).
