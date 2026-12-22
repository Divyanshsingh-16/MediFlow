import io
from datetime import date, timedelta


def _patient(client, tenant, name="Alice"):
    response = client.post(
        "/api/v1/patients", headers=tenant["headers"], json={"first_name": name, "last_name": "Isolation"}
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_tenant_cannot_read_or_update_other_tenant_patient(client, tenant_a, tenant_b):
    patient = _patient(client, tenant_a)
    read = client.get(f"/api/v1/patients/{patient['id']}", headers=tenant_b["headers"])
    assert read.status_code == 404
    update = client.patch(
        f"/api/v1/patients/{patient['id']}", headers=tenant_b["headers"], json={"first_name": "Hacked"}
    )
    assert update.status_code == 404
    listing = client.get("/api/v1/patients", headers=tenant_b["headers"]).json()
    assert listing["total"] == 0


def test_tenant_cannot_access_other_tenant_appointment(client, tenant_a, tenant_b):
    headers = tenant_a["headers"]
    doctor = client.post(
        "/api/v1/doctors", headers=headers,
        json={"full_name": "Dr A", "email": "dr.a@tenant-a.example.com"},
    ).json()
    patient = _patient(client, tenant_a)
    branch = client.get("/api/v1/organizations/current/branches", headers=headers).json()[0]
    appointment = client.post(
        "/api/v1/appointments", headers=headers,
        json={
            "branch_id": branch["id"], "patient_id": patient["id"], "doctor_id": doctor["id"],
            "appointment_date": str(date.today() + timedelta(days=1)),
            "start_time": "10:00:00", "end_time": "10:15:00",
        },
    ).json()
    assert client.get(f"/api/v1/appointments/{appointment['id']}", headers=tenant_b["headers"]).status_code == 404
    assert client.post(f"/api/v1/appointments/{appointment['id']}/cancel", headers=tenant_b["headers"], json={}).status_code == 404


def test_tenant_cannot_access_other_tenant_invoice_and_document(client, tenant_a, tenant_b):
    headers_a = tenant_a["headers"]
    patient = _patient(client, tenant_a)
    branch = client.get("/api/v1/organizations/current/branches", headers=headers_a).json()[0]
    invoice = client.post(
        "/api/v1/invoices", headers=headers_a,
        json={"branch_id": branch["id"], "patient_id": patient["id"],
              "items": [{"description": "Consultation", "unit_price": "500.00"}]},
    ).json()
    assert client.get(f"/api/v1/invoices/{invoice['id']}", headers=tenant_b["headers"]).status_code == 404
    assert client.get(f"/api/v1/invoices/{invoice['id']}/receipt", headers=tenant_b["headers"]).status_code == 404

    document = client.post(
        f"/api/v1/patients/{patient['id']}/documents",
        headers=headers_a,
        files={"file": ("report.pdf", io.BytesIO(b"%PDF-1.4 test"), "application/pdf")},
        data={"document_type": "report"},
    )
    assert document.status_code == 201, document.text
    doc_id = document.json()["id"]
    assert client.get(
        f"/api/v1/patients/{patient['id']}/documents/{doc_id}/download-url", headers=tenant_b["headers"]
    ).status_code == 404
    url = client.get(
        f"/api/v1/patients/{patient['id']}/documents/{doc_id}/download-url", headers=headers_a
    ).json()["url"]
    assert client.get(url, headers=tenant_b["headers"]).status_code == 404
    assert client.get(url, headers=headers_a).status_code == 200


def test_tenant_cannot_access_other_tenant_pharmacy_or_lab(client, tenant_a, tenant_b):
    headers = tenant_a["headers"]
    medicine = client.post(
        "/api/v1/pharmacy/medicines", headers=headers, json={"name": "Amoxicillin 500mg"}
    ).json()
    assert client.patch(
        f"/api/v1/pharmacy/medicines/{medicine['id']}", headers=tenant_b["headers"], json={"name": "X"}
    ).status_code == 404

    test = client.post("/api/v1/laboratory/tests", headers=headers, json={"name": "CBC"}).json()
    assert client.patch(
        f"/api/v1/laboratory/tests/{test['id']}", headers=tenant_b["headers"], json={"name": "X"}
    ).status_code == 404
    patient = _patient(client, tenant_a)
    order = client.post(
        "/api/v1/laboratory/orders", headers=headers,
        json={"patient_id": patient["id"], "test_ids": [test["id"]]},
    ).json()
    assert client.get(f"/api/v1/laboratory/orders/{order['id']}", headers=tenant_b["headers"]).status_code == 404


def test_tenant_switch_requires_membership(client, tenant_a, tenant_b):
    # Tenant identifiers are never accepted from the client: the tenant comes from the
    # authenticated membership in the access token.
    response = client.post(
        "/api/v1/auth/login",
        json={"email": tenant_a["user"]["email"], "password": "Passw0rd123", "organization_slug": tenant_b["slug"]},
    )
    assert response.status_code == 403
