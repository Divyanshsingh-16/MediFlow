# API Conventions

Base path: `/api/v1`. OpenAPI is at `/api/docs` and `/api/openapi.json`.

## Authentication

`Authorization: Bearer <access token>` on all endpoints except
`/auth/register-organization`, `/auth/login`, `/auth/refresh`,
`/auth/forgot-password` and `/auth/reset-password`.

The refresh token is returned by login/refresh and also set as an HttpOnly
cookie (`mediflow_refresh`, path `/api/v1/auth`). Rotate it on every refresh;
reusing a rotated token returns `401`.

## Tenant context

Tenant context comes from the membership embedded in the access token. There is
no tenant id query parameter or header. Users with memberships in several
organizations pass `organization_slug` when logging in.

## RBAC

Endpoints declare required permissions (see the endpoint's OpenAPI description
and `backend/app/core/permissions.py`). Missing permission returns `403`;
missing/invalid authentication returns `401`.

## Requests and responses

- JSON with `snake_case` fields.
- Lists are paginated: `page`, `size` (max 100), `sort`, `order`, plus
  resource filters. Responses:

```json
{ "items": [], "total": 0, "page": 1, "size": 20, "pages": 1 }
```

- Timestamps are ISO-8601 UTC; dates are `YYYY-MM-DD`; times `HH:MM:SS`.
- Money is serialized from `NUMERIC(14,2)`; never send client-computed invoice
  totals (the server recalculates).

## Errors

```json
{ "error": { "code": "conflict", "message": "The doctor already has an appointment in this slot", "details": null } }
```

| Status | Meaning |
|---|---|
| 400 | Malformed request |
| 401 | Missing/expired credentials |
| 403 | Authenticated but not permitted (or module/tenant inactive) |
| 404 | Not found **or not visible in your tenant** (no existence leak) |
| 409 | Business conflict (double booking, bed taken, insufficient stock) |
| 422 | Validation error |
| 429 | Login throttled |
| 500 | Unexpected server error (safe message only) |

## Long-running or sensitive operations

Document numbers (patient, appointment, invoice, receipt, lab order, admission)
are generated server-side per tenant. Sensitive retry-prone endpoints
(payments, refunds, dispensing, bed allocation) are transactional and validate
current state; clients should not auto-retry without checking the resource
state first.

## Example

```bash
curl -X POST http://localhost:8010/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@citycare-demo.example.com","password":"Demo1234!"}'
```
