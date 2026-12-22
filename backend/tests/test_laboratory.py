def _order(client, tenant):
    headers = tenant["headers"]
    test = client.post(
        "/api/v1/laboratory/tests", headers=headers,
        json={"name": "Complete Blood Count", "category": "Haematology", "price": "350.00", "sample_type": "blood"},
    ).json()
    doctor = client.post(
        "/api/v1/doctors", headers=headers,
        json={"full_name": "Dr Lab", "email": "lab-doctor@tenant-a.example.com"},
    ).json()
    patient = client.post("/api/v1/patients", headers=headers, json={"first_name": "Lab", "last_name": "Patient"}).json()
    order = client.post(
        "/api/v1/laboratory/orders", headers=headers,
        json={"patient_id": patient["id"], "doctor_id": doctor["id"], "test_ids": [test["id"]]},
    )
    assert order.status_code == 201, order.text
    return order.json()


def test_lab_workflow_verify_and_release(client, tenant_a):
    headers = tenant_a["headers"]
    order = _order(client, tenant_a)
    item_id = order["items"][0]["id"]
    sample = client.post("/api/v1/laboratory/samples/collect", headers=headers, json={"order_item_id": item_id})
    assert sample.status_code == 201, sample.text
    result = client.post(
        "/api/v1/laboratory/results", headers=headers,
        json={"order_item_id": item_id, "result_value": "13.2", "result_unit": "g/dL", "reference_range": "12-16"},
    )
    assert result.status_code == 201, result.text
    result_id = result.json()["id"]
    early_release = client.post(f"/api/v1/laboratory/results/{result_id}/release", headers=headers)
    assert early_release.status_code == 409
    verified = client.post(f"/api/v1/laboratory/results/{result_id}/verify", headers=headers)
    assert verified.status_code == 200, verified.text
    released = client.post(f"/api/v1/laboratory/results/{result_id}/release", headers=headers)
    assert released.status_code == 200
    assert released.json()["released_to_patient"] is True
    report = client.get(f"/api/v1/laboratory/results/{result_id}/report", headers=headers)
    assert report.status_code == 200
    assert report.content[:4] == b"%PDF"


def test_amend_verified_result_keeps_history(client, tenant_a):
    headers = tenant_a["headers"]
    order = _order(client, tenant_a)
    item_id = order["items"][0]["id"]
    client.post("/api/v1/laboratory/samples/collect", headers=headers, json={"order_item_id": item_id})
    result = client.post(
        "/api/v1/laboratory/results", headers=headers, json={"order_item_id": item_id, "result_value": "13.2"}
    ).json()
    client.post(f"/api/v1/laboratory/results/{result['id']}/verify", headers=headers)
    no_reason = client.patch(
        f"/api/v1/laboratory/results/{result['id']}", headers=headers, json={"result_value": "13.4"}
    )
    assert no_reason.status_code == 422
    amended = client.patch(
        f"/api/v1/laboratory/results/{result['id']}", headers=headers,
        json={"result_value": "13.4", "reason": "Transcription correction"},
    )
    assert amended.status_code == 200, amended.text
    assert amended.json()["status"] == "pending_verification"
    history = client.get(f"/api/v1/laboratory/results/{result['id']}/amendments", headers=headers).json()
    assert len(history) == 1
    assert history[0]["previous_value"] == "13.2"
