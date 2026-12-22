import os
import uuid
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_mediflow.db")
os.environ.setdefault("SECRET_KEY", "test-secret-key-with-at-least-32-bytes!!")
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("STORAGE_DIR", "./test_storage")

import pytest
from fastapi.testclient import TestClient

from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.main import app
import app.database.models as _models  # noqa: F401


@pytest.fixture(autouse=True)
def clean_database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def register_organization(client: TestClient, *, slug: str | None = None, org_type: str = "hospital") -> dict:
    slug = slug or f"org-{uuid.uuid4().hex[:8]}"
    payload = {
        "organization_name": f"Test {slug}",
        "slug": slug,
        "organization_type": org_type,
        "organization_email": f"contact@{slug}.example.com",
        "admin_full_name": "Admin User",
        "admin_email": f"admin@{slug}.example.com",
        "admin_password": "Passw0rd123",
    }
    response = client.post("/api/v1/auth/register-organization", json=payload)
    assert response.status_code == 201, response.text
    data = response.json()
    data["headers"] = {"Authorization": f"Bearer {data['access_token']}"}
    data["slug"] = slug
    return data


@pytest.fixture
def tenant_a(client):
    return register_organization(client, slug="tenant-a")


@pytest.fixture
def tenant_b(client):
    return register_organization(client, slug="tenant-b")
