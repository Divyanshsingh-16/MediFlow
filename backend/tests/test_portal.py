def _portal_patient(client, tenant):
    headers = tenant["headers"]
    patient = client.post(
        "/api/v1/patients", headers=headers, json={"first_name": "Portal", "last_name": "Patient"}
    ).json()
    invite = client.post(
        "/api/v1/portal/invitations", headers=headers,
        json={"patient_id": patient["id"], "email": "portal-patient@tenant-a.example.com"},
    )
    assert invite.status_code == 201, invite.text
    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "portal-patient@tenant-a.example.com", "password": invite.json()["temporary_password"],
            "organization_slug": tenant["slug"],
        },
    )
    assert login.status_code == 200, login.text
    portal_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    return patient, portal_headers


def test_portal_profile_and_staff_data_denied(client, tenant_a):
    patient, portal_headers = _portal_patient(client, tenant_a)
    profile = client.get("/api/v1/portal/profile", headers=portal_headers)
    assert profile.status_code == 200
    assert profile.json()["patient_id"] == patient["id"]
    # portal users must not reach staff endpoints
    assert client.get("/api/v1/patients", headers=portal_headers).status_code == 403
    assert client.get("/api/v1/invoices", headers=portal_headers).status_code == 403


def test_portal_only_sees_released_records(client, tenant_a):
    headers = tenant_a["headers"]
    patient, portal_headers = _portal_patient(client, tenant_a)
    doctor = client.post(
        "/api/v1/doctors", headers=headers, json={"full_name": "Dr Portal", "email": "portal-doctor@tenant-a.example.com"}
    ).json()
    branch = client.get("/api/v1/organizations/current/branches", headers=headers).json()[0]
    encounter = client.post(
        "/api/v1/encounters", headers=headers,
        json={"branch_id": branch["id"], "patient_id": patient["id"], "doctor_id": doctor["id"]},
    ).json()
    hidden = client.post(
        "/api/v1/prescriptions", headers=headers,
        json={"patient_id": patient["id"], "encounter_id": encounter["id"], "released_to_patient": False,
              "items": [{"medicine_name": "Hidden med", "dosage": "1", "quantity": 1}]},
    ).json()
    visible = client.post(
        "/api/v1/prescriptions", headers=headers,
        json={"patient_id": patient["id"], "encounter_id": encounter["id"], "released_to_patient": True,
              "items": [{"medicine_name": "Visible med", "dosage": "1", "quantity": 1}]},
    ).json()
    prescriptions = client.get("/api/v1/portal/prescriptions", headers=portal_headers).json()
    numbers = {p["prescription_number"] for p in prescriptions}
    assert visible["prescription_number"] in numbers
    assert hidden["prescription_number"] not in numbers


def test_portal_appointment_request_and_correction(client, tenant_a):
    headers = tenant_a["headers"]
    patient, portal_headers = _portal_patient(client, tenant_a)
    doctor = client.post(
        "/api/v1/doctors", headers=headers, json={"full_name": "Dr Req", "email": "req-doctor@tenant-a.example.com"}
    ).json()
    from datetime import date, timedelta

    requested = client.post(
        "/api/v1/portal/appointments", headers=portal_headers,
        json={"doctor_id": doctor["id"], "preferred_date": str(date.today() + timedelta(days=2)),
              "preferred_time": "11:00:00", "reason": "Fever"},
    )
    assert requested.status_code == 201, requested.text
    assert requested.json()["status"] == "requested"
    appointment_list = client.get("/api/v1/portal/appointments", headers=portal_headers).json()
    assert len(appointment_list) == 1

    correction = client.post(
        "/api/v1/portal/correction-requests", headers=portal_headers,
        json={"field_name": "phone", "requested_value": "+919876543210", "reason": "New number"},
    )
    assert correction.status_code == 201, correction.text
    staff_list = client.get("/api/v1/correction-requests?status=pending", headers=headers).json()
    assert len(staff_list) == 1
    reviewed = client.post(
        f"/api/v1/correction-requests/{staff_list[0]['id']}/review", headers=headers,
        json={"status": "approved", "review_notes": "Verified"},
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["status"] == "approved"
