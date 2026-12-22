def test_register_and_login(client):
    from tests.conftest import register_organization

    session = register_organization(client, slug="acme-clinic", org_type="clinic")
    assert session["organization"]["slug"] == "acme-clinic"
    assert "Hospital Admin" in session["roles"]
    me = client.get("/api/v1/auth/me", headers=session["headers"])
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "admin@acme-clinic.example.com"


def test_login_wrong_password(client, tenant_a):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": tenant_a["user"]["email"], "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_me_requires_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401


def test_refresh_rotates_token(client, tenant_a):
    response = client.post("/api/v1/auth/refresh", json={"refresh_token": tenant_a["refresh_token"]})
    assert response.status_code == 200
    new_token = response.json()["refresh_token"]
    assert new_token and new_token != tenant_a["refresh_token"]
    reused = client.post("/api/v1/auth/refresh", json={"refresh_token": tenant_a["refresh_token"]})
    assert reused.status_code == 401


def test_password_reset_flow(client, tenant_a, db):
    from app.modules.users.models import PasswordResetToken

    response = client.post("/api/v1/auth/forgot-password", json={"email": tenant_a["user"]["email"]})
    assert response.status_code == 200
    token_row = db.query(PasswordResetToken).first()
    assert token_row is not None
    # The raw token is not stored; only its hash is. Exercise the invalid-token path.
    bad = client.post("/api/v1/auth/reset-password", json={"token": "nope", "new_password": "NewPassw0rd"})
    assert bad.status_code == 401
