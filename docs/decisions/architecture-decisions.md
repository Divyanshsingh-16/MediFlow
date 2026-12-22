# Architecture Decisions

Short ADR log for the main choices in MediFlow.

## ADR-001: Modular monolith

**Context:** A small HMS team needs fast delivery and easy deployment.
**Decision:** One FastAPI application with domain modules, one PostgreSQL
database, plus Celery for background work.
**Consequences:** Simple operations and transactions; modules stay separated by
folder and service boundaries. Extract services only when a measured need
appears.

## ADR-002: Shared schema multi-tenancy with `tenant_id`

**Context:** Many small organizations; per-database isolation is operationally
heavy.
**Decision:** Shared tables with `tenant_id`, enforced from the authenticated
membership in every query; cross-tenant tests required.
**Consequences:** Efficient operations; isolation depends on disciplined data
access. Tenant-scoped repositories, parent-based lookups and tests mitigate
risk. PostgreSQL RLS is planned as a second layer.

## ADR-003: JWT access token + rotating opaque refresh token

**Context:** SPA needs stateless API auth without exposing long-lived tokens.
**Decision:** 30-minute JWT access token kept in memory; refresh token stored
hashed, delivered as HttpOnly SameSite=Lax cookie, rotated and revocable.
**Consequences:** XSS cannot read the refresh token; logout and password reset
can revoke sessions; silent refresh on reload.

## ADR-004: Permission-based RBAC with tenant roles

**Context:** Hospitals need different duties and custom roles.
**Decision:** Global permission catalogue, per-tenant roles, membership-role
join. Platform admin is a separate user flag with its own routes.
**Consequences:** Flexible roles; the permission set is computed per request.

## ADR-005: Sync SQLAlchemy with PostgreSQL row locks

**Context:** Financial, stock and bed workflows need strong consistency.
**Decision:** Synchronous SQLAlchemy sessions and explicit transactions;
`SELECT … FOR UPDATE` on invoice, batch, doctor and bed rows; unique/partial
indexes as final guards.
**Consequences:** Predictable correctness; FastAPI threadpool handles sync
endpoints. SQLite is used for fast tests, PostgreSQL for CI and production.

## ADR-6: FEFO stock allocation with an immutable ledger

**Context:** Expiry and stock errors are dangerous.
**Decision:** All stock changes go through `stock_transactions`; dispensing
locks non-expired batches by expiry ascending; negative stock is impossible by
check constraint and service logic.
**Consequences:** Auditable inventory; slightly more writes per sale.

## ADR-007: Angular 22 standalone + signals

**Context:** Modern Angular with less boilerplate.
**Decision:** Standalone components, lazy routes, functional guards and
interceptors, signal-based auth state, Material overlays with Tailwind styling.
**Consequences:** Small bundles and simple state; access token stays in memory.

## ADR-008: ReportLab PDFs generated from persisted records

**Context:** Clinical and financial documents must match stored data.
**Decision:** Server-side ReportLab generation using database records only.
**Consequences:** No client-controlled totals; PDFs share a consistent layout.

## ADR-009: Storage abstraction with local volume default

**Context:** Deployments range from a VPS to cloud object storage.
**Decision:** Store generated storage keys; local volume in development/Docker,
S3-compatible provider in production. Downloads use short-lived HMAC tokens and
an authenticated ownership check.
**Consequences:** Portable; production must provide its object storage driver
and encryption at rest.
