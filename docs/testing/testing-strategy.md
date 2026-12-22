# Testing Strategy

## Principles

- Test business rules at the service/API boundary, not only controllers.
- Every security control that can leak tenant data gets a negative test.
- Critical workflows are tested end-to-end with persisted data, not mocks.
- Tests use isolated tenants and fictitious fixtures.

## Backend (Pytest + HTTPX TestClient)

Run: `cd backend && pytest -q` (43 tests at the time of writing). In CI the
same suite runs against PostgreSQL 16 with Redis available.

Coverage map:

| Area | Tests |
|---|---|
| Auth | registration/login, wrong password, refresh rotation/reuse, reset token |
| RBAC | portal role denied patient creation |
| Patients | registration, generated number, search, detail |
| Appointments | doctor double-booking rejected, schedule availability, OPD queue transitions |
| EMR | vitals, diagnosis, note amendment history, prescription + PDF, medical history |
| Billing | partial payment balances, overpayment rejected, refund approval restores balance, refund limit, receipt PDF |
| Pharmacy | purchase ledger, FEFO allocation, expired-stock block, insufficient stock, negative adjustment guard |
| Laboratory | sample → result → verify → release, report PDF, amendment requires reason and keeps history |
| IPD | bed allocation, double-allocation rejected, transfer releases old bed, nursing note, discharge releases bed |
| Portal | profile access, staff endpoints denied, released-only records, appointment request, correction request review |
| Super admin | organization listing/suspension, platform-only access, plans |
| Reports | dashboard metrics, bed occupancy |
| Tenant isolation | cross-tenant patient/appointment/invoice/document/pharmacy/lab access and tenant switching |
| Security edges | branch-scoped staff, disabled module gates, expired batch sales, refresh-token revocation, reschedule conflicts |

The test database is created per test (`drop_all`/`create_all`), so tests never
depend on ordering or leftover data.

## Frontend (Vitest via Angular CLI)

Run: `cd frontend && npx ng test --watch=false` (13 tests).

- `auth.service.spec.ts`: in-memory access token, permission checks, session
  clearing on logout, patient routing.
- `format.spec.ts`: INR/date/age formatting.
- `ui.spec.ts`: status badge tones.
- `guards.spec.ts`: permission/module/role guard redirects.

## End-to-end (Playwright)

The `e2e/` workspace drives the real Angular app against the real API:

1. Organization admin login and dashboard.
2. Patient registration through the UI.
3. Appointment booking with slot availability.
4. Patient portal login and released-records view.
5. Cross-tenant API access denial.

Start the backend (seeded demo DB) and `ng serve`, then:

```bash
cd e2e && npm install && npx playwright test
```

Set `E2E_BASE_URL` if the frontend is not on `http://localhost:4300`.

## CI

- Backend CI: PostgreSQL + Redis services, dependency install, compile check,
  full pytest suite, Alembic upgrade/downgrade, Docker image build.
- Frontend CI: `npm ci`, unit tests, production build.
- Security CI: pip-audit, npm audit, gitleaks secret scan.
- Deployment is a manual, environment-approved workflow; no automatic deploy.

## Test data

`backend/tests/conftest.py` registers isolated organizations via the real API.
The optional demo seed (`app.database.seed`) is fictitious and only for local
development.
