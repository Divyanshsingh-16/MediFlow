from datetime import date, timedelta


def _branch(headers, client, code="MAIN"):
    branches = client.get("/api/v1/organizations/current/branches", headers=headers).json()
    return next(b for b in branches if b["branch_code"] == code)


def _patient_doctor(client, tenant):
    headers = tenant["headers"]
    doctor = client.post(
        "/api/v1/doctors", headers=headers,
        json={"full_name": "Dr Edge", "email": "dr.edge@tenant-a.example.com"},
    ).json()
    patient = client.post(
        "/api/v1/patients", headers=headers, json={"first_name": "Edge", "last_name": "Case"}
    ).json()
    return doctor, patient


def test_branch_scoped_staff_cannot_book_other_branch(client, tenant_a):
    headers = tenant_a["headers"]
    branch_a = _branch(headers, client)
    branch_b = client.post(
        "/api/v1/organizations/current/branches", headers=headers,
        json={"name": "Satellite", "branch_code": "SAT"},
    ).json()
    doctor, patient = _patient_doctor(client, tenant_a)
    created = client.post(
        "/api/v1/staff", headers=headers,
        json={
            "full_name": "Branch Reception", "email": "branch.reception@tenant-a.example.com",
            "role_name": "Receptionist", "branch_id": branch_b["id"], "password": "Passw0rd123",
        },
    )
    assert created.status_code == 201, created.text
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "branch.reception@tenant-a.example.com", "password": "Passw0rd123", "organization_slug": tenant_a["slug"]},
    )
    scoped = {"Authorization": f"Bearer {login.json()['access_token']}"}
    payload = {
        "patient_id": patient["id"], "doctor_id": doctor["id"],
        "appointment_date": str(date.today() + timedelta(days=2)),
        "start_time": "11:00:00", "end_time": "11:15:00",
    }
    denied = client.post("/api/v1/appointments", headers=scoped, json={**payload, "branch_id": branch_a["id"]})
    assert denied.status_code == 403
    allowed = client.post("/api/v1/appointments", headers=scoped, json={**payload, "branch_id": branch_b["id"]})
    assert allowed.status_code == 201, allowed.text


def test_disabled_module_is_rejected(client):
    from tests.conftest import register_organization

    clinic = register_organization(client, slug="edge-clinic", org_type="clinic")
    response = client.get("/api/v1/wards", headers=clinic["headers"])
    assert response.status_code == 403
    assert "module" in response.json()["error"]["message"].lower()


def test_lab_technician_cannot_verify_results(client, tenant_a):
    headers = tenant_a["headers"]
    test = client.post("/api/v1/laboratory/tests", headers=headers, json={"name": "Edge Lab"}).json()
    patient = client.post("/api/v1/patients", headers=headers, json={"first_name": "Lab", "last_name": "Edge"}).json()
    order = client.post(
        "/api/v1/laboratory/orders", headers=headers, json={"patient_id": patient["id"], "test_ids": [test["id"]]}
    ).json()
    item_id = order["items"][0]["id"]
    client.post("/api/v1/laboratory/samples/collect", headers=headers, json={"order_item_id": item_id})
    result = client.post(
        "/api/v1/laboratory/results", headers=headers, json={"order_item_id": item_id, "result_value": "5.1"}
    ).json()
    client.post(
        "/api/v1/staff", headers=headers,
        json={
            "full_name": "Lab Tech Edge", "email": "lab.edge@tenant-a.example.com",
            "role_name": "Lab Technician", "password": "Passw0rd123",
        },
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "lab.edge@tenant-a.example.com", "password": "Passw0rd123", "organization_slug": tenant_a["slug"]},
    )
    tech = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert client.post(f"/api/v1/laboratory/results/{result['id']}/verify", headers=tech).status_code == 403


def test_expired_batch_cannot_be_sold(client, tenant_a):
    headers = tenant_a["headers"]
    medicine = client.post("/api/v1/pharmacy/medicines", headers=headers, json={"name": "Expired Edge"}).json()
    purchase = client.post(
        "/api/v1/pharmacy/purchases", headers=headers,
        json={"items": [{
            "medicine_id": medicine["id"], "batch_number": "EXP-1",
            "expiry_date": str(date.today() - timedelta(days=5)),
            "quantity": 5, "unit_cost": "2.00", "selling_price": "4.00",
        }]},
    )
    assert purchase.status_code == 201, purchase.text
    batch = client.get(f"/api/v1/pharmacy/batches?medicine_id={medicine['id']}&available_only=false", headers=headers).json()[0]
    sale = client.post("/api/v1/pharmacy/sales", headers=headers, json={"items": [{"batch_id": batch["id"], "quantity": 1}]})
    assert sale.status_code == 409


def test_logout_revokes_refresh_token(client, tenant_a):
    revoked = client.post("/api/v1/auth/logout", json={"refresh_token": tenant_a["refresh_token"]})
    assert revoked.status_code == 200
    reused = client.post("/api/v1/auth/refresh", json={"refresh_token": tenant_a["refresh_token"]})
    assert reused.status_code == 401


def test_reschedule_into_conflicting_slot_is_rejected(client, tenant_a):
    headers = tenant_a["headers"]
    doctor, patient = _patient_doctor(client, tenant_a)
    branch = _branch(headers, client)
    day = str(date.today() + timedelta(days=3))
    first = client.post(
        "/api/v1/appointments", headers=headers,
        json={"branch_id": branch["id"], "patient_id": patient["id"], "doctor_id": doctor["id"],
              "appointment_date": day, "start_time": "09:00:00", "end_time": "09:15:00"},
    ).json()
    second = client.post(
        "/api/v1/appointments", headers=headers,
        json={"branch_id": branch["id"], "patient_id": patient["id"], "doctor_id": doctor["id"],
              "appointment_date": day, "start_time": "10:00:00", "end_time": "10:15:00"},
    ).json()
    conflict = client.post(
        f"/api/v1/appointments/{second['id']}/reschedule", headers=headers,
        json={"appointment_date": day, "start_time": "09:05:00", "end_time": "09:20:00"},
    )
    assert conflict.status_code == 409
    ok = client.post(
        f"/api/v1/appointments/{second['id']}/reschedule", headers=headers,
        json={"appointment_date": day, "start_time": "11:00:00", "end_time": "11:15:00"},
    )
    assert ok.status_code == 200
