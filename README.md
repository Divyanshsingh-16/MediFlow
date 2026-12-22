# MediFlow HMS

MediFlow is a multi-tenant Hospital Management System for small hospitals,
nursing homes and clinics. One deployment serves many organizations, each with
its own branches, users, patients, clinical records, pharmacy, laboratory,
billing and inpatient data.

This repository contains a working application: FastAPI + PostgreSQL backend,
Angular frontend, Celery background jobs, Docker deployment, tests and
documentation.

## Screenshots

Captured from the running application with the demo seed data.

| Sign in | Dashboard |
|---|---|
| ![Sign in](docs/screenshots/login.png) | ![Dashboard](docs/screenshots/dashboard.png) |

| Patients | Pharmacy |
|---|---|
| ![Patients](docs/screenshots/patients.png) | ![Pharmacy](docs/screenshots/pharmacy.png) |

| IPD bed board | Patient portal | Platform admin |
|---|---|---|
| ![IPD bed board](docs/screenshots/ipd-bed-board.png) | ![Patient portal](docs/screenshots/patient-portal.png) | ![Super admin](docs/screenshots/super-admin.png) |

## Features

- Multi-tenant SaaS with organization onboarding, branches, subscriptions and
  per-organization module enablement.
- JWT authentication with rotating refresh tokens, Argon2id password hashing,
  login throttling and password reset.
- Permission-based RBAC with per-organization roles, plus a separate and
  audited platform Super Admin console.
- Patient registry with documents, allergies, contacts, timeline and portal
  invitations.
- Doctors, staff, departments and weekly consulting schedules.
- Appointment booking with availability slots and race-safe double-booking
  prevention; OPD token queue with call/start/complete/skip events.
- Consultation/EMR workspace: vitals, diagnoses, clinical notes with
  versioned amendments, prescriptions (PDF) and lab ordering.
- Billing: invoices, partial payments, refund request/approval, receipts (PDF).
- Pharmacy: catalogue, suppliers, batch inventory, purchases, FEFO dispensing,
  stock ledger, adjustments, low-stock and expiry alerts.
- Laboratory: test catalogue, orders, sample collection, result entry,
  amendment history, verification, release to patient and printable reports.
- IPD: wards, rooms, beds, admissions, bed allocation/transfer, nursing notes,
  medication administration and finalized discharge summaries.
- Patient portal: profile, appointment requests, released prescriptions, lab
  reports, invoices, documents and correction requests.
- Reports and analytics backed by persisted data; append-only audit log;
  in-app notifications; Celery tasks for reminders and stock alerts.
- Docker Compose stack with PostgreSQL, Redis, API, Celery worker/beat,
  frontend and nginx reverse proxy.

## Technology

| Layer | Technology |
|---|---|
| Frontend | Angular 22 (standalone components, signals), TypeScript strict, Angular Material, Tailwind CSS, RxJS |
| Backend | Python 3.13+, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic |
| Data | PostgreSQL 16, Redis 7 |
| Background jobs | Celery |
| Auth | JWT access tokens, rotating refresh tokens, Argon2id |
| Documents | ReportLab PDFs; S3-compatible storage abstraction for uploads |
| Testing | Pytest + HTTPX, Angular/Vitest, Playwright E2E |
| Infrastructure | Docker, Docker Compose, nginx, GitHub Actions |

## Architecture

```text
Internet
   |
   v
nginx  ──►  Angular frontend (static)
   |
   └────►  FastAPI API  ──►  PostgreSQL
                |  └────►  Redis ──► Celery worker / beat
                └────►  document storage
```

The backend is a modular monolith. Tenant context is resolved from the
authenticated membership in the access token, never from a client-supplied
tenant id. Every tenant-owned query is filtered by `tenant_id`; database
constraints and row locks protect financial, stock and bed workflows.

See [system architecture](docs/architecture/system-architecture.md) and the
[ERD](docs/database/erd.md).

## Repository layout

```text
backend/        FastAPI application, models, services, routers, tasks, tests
frontend/       Angular application (staff workspace + patient portal)
infrastructure/ nginx and deployment assets
docs/           architecture, database, API, security, workflows, deployment
docker-compose.yml
```

## Prerequisites

- Python 3.13+ (3.15 was used during development)
- Node.js 22+ and npm
- PostgreSQL 16+ (or Docker)
- Redis (only needed for background jobs)
- Docker + Docker Compose (optional for local development)

## Local development

### 1. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

# PostgreSQL (example)
export DATABASE_URL="postgresql+psycopg2://mediflow:mediflow@localhost:5432/mediflow"
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"

alembic upgrade head
python -m app.database.seed        # optional fictitious demo data
uvicorn app.main:app --reload --port 8010
```

SQLite works for quick local runs too:
`DATABASE_URL=sqlite:///./dev.db alembic upgrade head`.

### 2. Frontend

```bash
cd frontend
npm install
npm start        # http://localhost:4200, proxies /api to http://localhost:8010
```

The dev proxy target is configured in `frontend/proxy.conf.json` (port `8010`
by default; change it to match your API port).

### 3. Demo credentials (local only)

After `python -m app.database.seed`:

| Role | Email | Password |
|---|---|---|
| Platform admin | `platform@mediflow.example.com` | `Platform123!` |
| Hospital admin | `admin@citycare-demo.example.com` | `Demo1234!` |
| Clinic admin | `admin@greenleaf-demo.example.com` | `Demo1234!` |
| Doctor | `dr.ananya@citycare-demo.example.com` | `Demo1234!` |
| Receptionist | `reception@citycare-demo.example.com` | `Demo1234!` |
| Nurse | `nurse@citycare-demo.example.com` | `Demo1234!` |
| Pharmacist | `pharmacist@citycare-demo.example.com` | `Demo1234!` |
| Lab technician | `lab@citycare-demo.example.com` | `Demo1234!` |
| Accountant | `accounts@citycare-demo.example.com` | `Demo1234!` |
| Patient portal | `patient.portal@citycare-demo.example.com` | `Demo1234!` |

All demo data and credentials are fictitious. Never reuse them in production.

## Environment configuration

Copy [`.env.example`](.env.example) to `.env` and replace all placeholders.
Important settings:

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | JWT and download-token signing key (32+ random bytes) |
| `DATABASE_URL` | SQLAlchemy PostgreSQL URL |
| `REDIS_URL` | Celery broker/backend |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins |
| `COOKIE_SECURE` | `true` behind HTTPS in production |
| `STORAGE_DIR` | Local document storage root (mount a volume) |
| `ACCESS_TOKEN_MINUTES`, `REFRESH_TOKEN_DAYS` | Token lifetimes |

Never commit `.env` or real credentials.

## Database migrations

```bash
cd backend
alembic upgrade head
alembic downgrade -1
alembic revision --autogenerate -m "change description"
```

The initial migration creates all 66 tables, including the partial unique
index that prevents double bed allocation.

## Seed data

```bash
cd backend
python -m app.database.seed
```

The script is safe to run against an empty database and skips organizations
that already exist. It creates two fictitious tenants (a hospital and a clinic)
with branches, staff, patients, appointments, medicines/batches, lab tests,
wards/beds and one admission.

## Tests

```bash
# Backend (43+ tests, SQLite by default; CI runs them on PostgreSQL)
cd backend && pytest -q

# Frontend unit tests
cd frontend && npx ng test --watch=false

# Playwright E2E (requires the app and seeded database to be running)
cd e2e && npm run e2e
```

Backend tests cover authentication, RBAC, patients, appointments, OPD, EMR,
prescriptions, billing/refunds, pharmacy FEFO and stock rules, laboratory
verification, IPD bed allocation, portal ownership, reports and cross-tenant
isolation.

## Docker

```bash
cp .env.example .env    # set real values
docker compose up --build -d
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend python -m app.database.seed
open http://localhost:8080
```

Services: `postgres`, `redis`, `backend`, `worker`, `beat`, `frontend`,
`nginx`. Volumes persist the database, Redis and uploaded documents.
`docker compose logs -f backend` follows API logs.

## API documentation

Interactive OpenAPI documentation is served at `/api/docs` (Swagger UI) and
`/api/redoc` when the backend is running; the schema is at
`/api/openapi.json`.

## Deployment

See [local development](docs/deployment/local-development.md) and
[production deployment](docs/deployment/production-deployment.md). The
included GitHub Actions workflows run backend/frontend CI, security scans, and
a **manual** image build; deployment to a live environment is never automatic
and requires explicit authorization.

## Security and clinical safety

MediFlow is a record-management and workflow system. It does not diagnose,
prescribe autonomously or replace a clinician. Prescriptions, notes and lab
verification require an authorized healthcare professional. See the
[security model](docs/security/security-model.md).

## License

Proprietary. All rights reserved unless a license is added by the owner.
