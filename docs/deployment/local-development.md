# Local Development

## Prerequisites

- Python 3.13+ and pip
- Node.js 22+ and npm
- PostgreSQL 16 (or use Docker Compose)
- Redis only for Celery jobs

## Option A – run services manually

```bash
# 1. Database (Docker example)
docker run --name mediflow-pg -e POSTGRES_USER=mediflow -e POSTGRES_PASSWORD=mediflow \
  -e POSTGRES_DB=mediflow -p 5432:5432 -d postgres:16-alpine

# 2. Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
export DATABASE_URL="postgresql+psycopg2://mediflow:mediflow@localhost:5432/mediflow"
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
alembic upgrade head
python -m app.database.seed
uvicorn app.main:app --reload --port 8010

# 3. Frontend (new terminal)
cd frontend
npm install
npm start
```

Open http://localhost:4200. The dev server proxies `/api` to
`http://localhost:8010` by default (`frontend/proxy.conf.json`); change the port
if your API runs elsewhere.

SQLite quick start:

```bash
cd backend
DATABASE_URL=sqlite:///./dev.db alembic upgrade head
DATABASE_URL=sqlite:///./dev.db python -m app.database.seed
DATABASE_URL=sqlite:///./dev.db uvicorn app.main:app --reload --port 8010
```

## Option B – Docker Compose

```bash
cp .env.example .env     # edit SECRET_KEY, POSTGRES_PASSWORD, ...
docker compose up --build -d
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend python -m app.database.seed
open http://localhost:8080
```

Services and volumes:

- `postgres` (persistent `postgres_data`)
- `redis` (persistent `redis_data`)
- `backend`, `worker`, `beat`
- `frontend` (nginx-served Angular build)
- `nginx` reverse proxy on `${APP_PORT:-8080}`
- uploaded documents in `mediflow_storage`

Useful commands:

```bash
docker compose logs -f backend
docker compose exec backend alembic upgrade head
docker compose down            # keep volumes
docker compose down -v         # delete demo data and storage
```

## Demo accounts

`python -m app.database.seed` prints the demo credentials. They are fictitious
and for local development only.

## Troubleshooting

- **Port already in use**: change `--port` for uvicorn or `--port 4300` for
  `ng serve`; update `proxy.conf.json`.
- **CORS errors**: add the frontend origin to `CORS_ORIGINS`.
- **401 after reload**: refresh cookie is scoped to `/api/v1/auth`; make sure the
  frontend calls the API through the same origin/proxy.
- **Empty navigation**: modules are organization settings – enable them in
  Settings or re-login after changing.
