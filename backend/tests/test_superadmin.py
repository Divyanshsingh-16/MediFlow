import pytest

from app.core.security import hash_password
from app.modules.users.models import User


@pytest.fixture
def platform_admin(db):
    user = User(
        email="platform@mediflow.example.com", full_name="Platform Admin",
        password_hash=hash_password("Platform123"), is_platform_admin=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _platform_login(client, platform_admin):
    response = client.post(
        "/api/v1/auth/login", json={"email": "platform@mediflow.example.com", "password": "Platform123"}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_platform_admin_lists_and_suspends_organizations(client, tenant_a, tenant_b, platform_admin):
    headers = _platform_login(client, platform_admin)
    orgs = client.get("/api/v1/super-admin/organizations", headers=headers)
    assert orgs.status_code == 200, orgs.text
    assert orgs.json()["total"] == 2
    stats = client.get("/api/v1/super-admin/stats", headers=headers).json()
    assert stats["organizations"] == 2

    target = orgs.json()["items"][0]
    suspended = client.patch(
        f"/api/v1/super-admin/organizations/{target['id']}/status", headers=headers,
        json={"status": "suspended", "reason": "Non-payment"},
    )
    assert suspended.status_code == 200, suspended.text
    assert suspended.json()["status"] == "suspended"

    tenant = tenant_a if target["id"] == tenant_a["organization"]["id"] else tenant_b
    blocked = client.get("/api/v1/auth/me", headers=tenant["headers"])
    assert blocked.status_code == 403


def test_regular_admin_cannot_use_platform_routes(client, tenant_a):
    response = client.get("/api/v1/super-admin/organizations", headers=tenant_a["headers"])
    assert response.status_code == 403


def test_platform_plans(client, platform_admin):
    headers = _platform_login(client, platform_admin)
    created = client.post(
        "/api/v1/super-admin/plans", headers=headers,
        json={"name": "Professional", "price_monthly": "4999.00", "modules_json": ["dashboard", "patients"]},
    )
    assert created.status_code == 201, created.text
    plans = client.get("/api/v1/super-admin/plans", headers=headers).json()
    assert any(p["name"] == "Professional" for p in plans)
