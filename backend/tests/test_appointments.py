from datetime import date, timedelta


def _setup(client, tenant, weekday=None):
    headers = tenant["headers"]
    dept = client.post("/api/v1/departments", headers=headers, json={"name": "General Medicine"})
    assert dept.status_code == 201, dept.text
    doctor = client.post(
        "/api/v1/doctors", headers=headers,
        json={"full_name": "Dr Rao", "email": "dr.rao@tenant-a.example.com", "specialty": "General Medicine",
              "department_id": dept.json()["id"], "consultation_fee": "500.00"},
    )
    assert doctor.status_code == 201, doctor.text
    patient = client.post(
        "/api/v1/patients", headers=headers, json={"first_name": "Asha", "last_name": "Rao"}
    )
    assert patient.status_code == 201, patient.text
    return doctor.json(), patient.json()


def test_booking_prevents_doctor_double_booking(client, tenant_a):
    headers = tenant_a["headers"]
    doctor, patient = _setup(client, tenant_a)
    day = date.today() + timedelta(days=1)
    branch = client.get("/api/v1/organizations/current/branches", headers=headers).json()[0]
    payload = {
        "branch_id": branch["id"], "patient_id": patient["id"], "doctor_id": doctor["id"],
        "appointment_date": str(day), "start_time": "10:00:00", "end_time": "10:15:00",
    }
    first = client.post("/api/v1/appointments", headers=headers, json=payload)
    assert first.status_code == 201, first.text
    second = client.post("/api/v1/appointments", headers=headers, json=payload)
    assert second.status_code == 409


def test_schedule_and_availability(client, tenant_a):
    headers = tenant_a["headers"]
    doctor, _patient = _setup(client, tenant_a)
    branch = client.get("/api/v1/organizations/current/branches", headers=headers).json()[0]
    schedule = client.post(
        f"/api/v1/doctors/{doctor['id']}/schedules", headers=headers,
        json={"branch_id": branch["id"], "weekday": 0, "start_time": "09:00:00", "end_time": "10:00:00",
              "slot_duration_minutes": 30},
    )
    assert schedule.status_code == 201, schedule.text
    from datetime import date, timedelta
    next_monday = date.today() + timedelta(days=(7 - date.today().weekday()) % 7 or 7)
    slots = client.get(
        f"/api/v1/appointments/availability?doctor_id={doctor['id']}&branch_id={branch['id']}&date={next_monday}",
        headers=headers,
    )
    assert slots.status_code == 200, slots.text
    assert len(slots.json()) == 2


def test_opd_token_queue(client, tenant_a):
    headers = tenant_a["headers"]
    doctor, patient = _setup(client, tenant_a)
    branch = client.get("/api/v1/organizations/current/branches", headers=headers).json()[0]
    token = client.post(
        "/api/v1/opd/tokens", headers=headers,
        json={"branch_id": branch["id"], "patient_id": patient["id"], "doctor_id": doctor["id"]},
    )
    assert token.status_code == 201, token.text
    token_id = token.json()["id"]
    assert token.json()["token_number"] == 1
    called = client.post(f"/api/v1/opd/tokens/{token_id}/call", headers=headers)
    assert called.status_code == 200
    assert called.json()["status"] == "called"
    completed = client.post(f"/api/v1/opd/tokens/{token_id}/complete", headers=headers)
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"
