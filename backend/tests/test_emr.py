from datetime import date, timedelta


def _patient_doctor(client, tenant):
    headers = tenant["headers"]
    doctor = client.post(
        "/api/v1/doctors", headers=headers,
        json={"full_name": "Dr Meera", "email": "meera@tenant-a.example.com", "specialty": "Physician"},
    ).json()
    patient = client.post(
        "/api/v1/patients", headers=headers, json={"first_name": "Ravi", "last_name": "Kumar", "gender": "male"}
    ).json()
    branch = client.get("/api/v1/organizations/current/branches", headers=headers).json()[0]
    return doctor, patient, branch


def test_consultation_and_prescription_flow(client, tenant_a):
    headers = tenant_a["headers"]
    doctor, patient, branch = _patient_doctor(client, tenant_a)
    encounter = client.post(
        "/api/v1/encounters", headers=headers,
        json={"branch_id": branch["id"], "patient_id": patient["id"], "doctor_id": doctor["id"]},
    )
    assert encounter.status_code == 201, encounter.text
    encounter_id = encounter.json()["id"]

    vitals = client.post(
        f"/api/v1/encounters/{encounter_id}/vitals", headers=headers,
        json={"pulse": 78, "blood_pressure_systolic": 120, "blood_pressure_diastolic": 80, "temperature": "98.4"},
    )
    assert vitals.status_code == 201, vitals.text

    diagnosis = client.post(
        f"/api/v1/encounters/{encounter_id}/diagnoses", headers=headers,
        json={"diagnosis_name": "Acute pharyngitis", "diagnosis_code": "J02.9"},
    )
    assert diagnosis.status_code == 201, diagnosis.text

    note = client.post(
        f"/api/v1/encounters/{encounter_id}/notes", headers=headers,
        json={"chief_complaint": "Sore throat", "assessment": "Pharyngitis", "status": "finalized"},
    )
    assert note.status_code == 201, note.text
    note_id = note.json()["id"]
    amended = client.patch(
        f"/api/v1/encounters/{encounter_id}/notes/{note_id}", headers=headers,
        json={"assessment": "Acute pharyngitis", "reason": "Clarified diagnosis"},
    )
    assert amended.status_code == 200, amended.text
    versions = client.get(f"/api/v1/encounters/{encounter_id}/notes/{note_id}/versions", headers=headers)
    assert len(versions.json()) == 1

    prescription = client.post(
        "/api/v1/prescriptions", headers=headers,
        json={
            "patient_id": patient["id"], "encounter_id": encounter_id,
            "instructions": "Take after food", "released_to_patient": True,
            "items": [{"medicine_name": "Azithromycin 500mg", "dosage": "1 tablet", "frequency": "OD", "duration": "3 days", "quantity": 3}],
        },
    )
    assert prescription.status_code == 201, prescription.text
    rx_id = prescription.json()["id"]
    pdf = client.get(f"/api/v1/prescriptions/{rx_id}/pdf", headers=headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"

    history = client.get(f"/api/v1/patients/{patient['id']}/medical-history", headers=headers)
    assert history.status_code == 200
    assert len(history.json()["encounters"]) == 1
