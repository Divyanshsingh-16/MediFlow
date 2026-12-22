def _bed_setup(client, tenant):
    headers = tenant["headers"]
    branch = client.get("/api/v1/organizations/current/branches", headers=headers).json()[0]
    ward = client.post(
        "/api/v1/wards", headers=headers, json={"branch_id": branch["id"], "name": "General Ward", "ward_type": "general"}
    ).json()
    room = client.post(
        "/api/v1/rooms", headers=headers, json={"ward_id": ward["id"], "room_number": "101", "capacity": 2}
    ).json()
    bed1 = client.post("/api/v1/beds", headers=headers, json={"room_id": room["id"], "bed_number": "A"}).json()
    bed2 = client.post("/api/v1/beds", headers=headers, json={"room_id": room["id"], "bed_number": "B"}).json()
    doctor = client.post(
        "/api/v1/doctors", headers=headers,
        json={"full_name": "Dr IPD", "email": "ipd-doctor@tenant-a.example.com"},
    ).json()
    patient = client.post("/api/v1/patients", headers=headers, json={"first_name": "IPD", "last_name": "Patient"}).json()
    return branch, bed1, bed2, doctor, patient


def test_admission_allocates_bed_and_prevents_double_allocation(client, tenant_a):
    headers = tenant_a["headers"]
    branch, bed1, bed2, doctor, patient = _bed_setup(client, tenant_a)
    payload = {
        "branch_id": branch["id"], "patient_id": patient["id"], "attending_doctor_id": doctor["id"],
        "bed_id": bed1["id"], "admission_reason": "Observation",
    }
    first = client.post("/api/v1/admissions", headers=headers, json=payload)
    assert first.status_code == 201, first.text
    second = client.post("/api/v1/admissions", headers=headers, json={**payload, "bed_id": bed1["id"]})
    assert second.status_code == 409
    beds = client.get("/api/v1/beds", headers=headers).json()
    by_number = {b["bed_number"]: b for b in beds}
    assert by_number["A"]["status"] == "occupied"
    assert by_number["B"]["status"] == "available"


def test_transfer_and_discharge_release_bed(client, tenant_a):
    headers = tenant_a["headers"]
    branch, bed1, bed2, doctor, patient = _bed_setup(client, tenant_a)
    admission = client.post(
        "/api/v1/admissions", headers=headers,
        json={"branch_id": branch["id"], "patient_id": patient["id"], "attending_doctor_id": doctor["id"], "bed_id": bed1["id"]},
    ).json()
    transferred = client.post(
        f"/api/v1/admissions/{admission['id']}/transfer-bed", headers=headers, json={"bed_id": bed2["id"]}
    )
    assert transferred.status_code == 200, transferred.text
    beds = {b["bed_number"]: b for b in client.get("/api/v1/beds", headers=headers).json()}
    assert beds["A"]["status"] == "available"
    assert beds["B"]["status"] == "occupied"

    note = client.post(
        f"/api/v1/admissions/{admission['id']}/nursing-notes", headers=headers,
        json={"note": "Patient stable, vitals monitored."},
    )
    assert note.status_code == 201, note.text

    summary = client.post(
        f"/api/v1/admissions/{admission['id']}/discharge", headers=headers,
        json={"summary": "Recovered and stable for discharge.", "diagnosis": "Observation", "finalize": True},
    )
    assert summary.status_code == 200, summary.text
    detail = client.get(f"/api/v1/admissions/{admission['id']}", headers=headers).json()
    assert detail["status"] == "discharged"
    beds = {b["bed_number"]: b for b in client.get("/api/v1/beds", headers=headers).json()}
    assert beds["B"]["status"] == "available"
