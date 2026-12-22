def test_patient_registration_and_search(client, tenant_a):
    headers = tenant_a["headers"]
    created = client.post(
        "/api/v1/patients",
        headers=headers,
        json={"first_name": "Asha", "last_name": "Rao", "phone": "+919876543210", "gender": "female"},
    )
    assert created.status_code == 201, created.text
    patient = created.json()
    assert patient["patient_number"].startswith("PAT-")
    listed = client.get("/api/v1/patients?q=asha", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    detail = client.get(f"/api/v1/patients/{patient['id']}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["first_name"] == "Asha"


def test_patient_requires_permission(client, tenant_a):
    # A patient-portal style role has no patients.create permission.
    headers = tenant_a["headers"]
    created = client.post(
        "/api/v1/users", headers=headers,
        json={"full_name": "Portal Person", "email": "portal@tenant.example.com", "role_names": ["Patient"]},
    )
    assert created.status_code == 201, created.text
    temp = created.json()["temporary_password"]
    login = client.post("/api/v1/auth/login", json={"email": "portal@tenant.example.com", "password": temp})
    portal_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    denied = client.post("/api/v1/patients", headers=portal_headers, json={"first_name": "X", "last_name": "Y"})
    assert denied.status_code == 403
