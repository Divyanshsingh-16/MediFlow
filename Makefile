.PHONY: help backend-install migrate seed backend-run backend-test frontend-install frontend-run frontend-test frontend-build e2e docker-up docker-migrate docker-seed docker-down

help:
	@echo "MediFlow development commands"
	@echo "  make backend-install   Install backend dependencies into the active environment"
	@echo "  make migrate           Apply database migrations"
	@echo "  make seed              Load fictitious demo data"
	@echo "  make backend-run       Start the API on port 8010"
	@echo "  make backend-test      Run the pytest suite"
	@echo "  make frontend-install  Install Angular dependencies"
	@echo "  make frontend-run      Start the Angular dev server"
	@echo "  make frontend-test     Run frontend unit tests"
	@echo "  make frontend-build    Production Angular build"
	@echo "  make e2e               Run Playwright end-to-end tests"
	@echo "  make docker-up         Build and start the compose stack"
	@echo "  make docker-migrate    Run migrations in the compose stack"
	@echo "  make docker-seed       Load demo data in the compose stack"
	@echo "  make docker-down       Stop the compose stack (volumes are kept)"

backend-install:
	cd backend && pip install -r requirements-dev.txt

migrate:
	cd backend && alembic upgrade head

seed:
	cd backend && python -m app.database.seed

backend-run:
	cd backend && uvicorn app.main:app --reload --port 8010

backend-test:
	cd backend && pytest -q

frontend-install:
	cd frontend && npm install

frontend-run:
	cd frontend && npm start

frontend-test:
	cd frontend && npx ng test --watch=false

frontend-build:
	cd frontend && npx ng build

e2e:
	cd e2e && npx playwright test

docker-up:
	docker compose up --build -d

docker-migrate:
	docker compose run --rm backend alembic upgrade head

docker-seed:
	docker compose run --rm backend python -m app.database.seed

docker-down:
	docker compose down
