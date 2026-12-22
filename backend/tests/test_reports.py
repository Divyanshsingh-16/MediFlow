def test_dashboard_uses_real_data(client, tenant_a):
    headers = tenant_a["headers"]
    client.post("/api/v1/patients", headers=headers, json={"first_name": "Metric", "last_name": "Patient"})
    dashboard = client.get("/api/v1/reports/dashboard", headers=headers)
    assert dashboard.status_code == 200, dashboard.text
    data = dashboard.json()
    assert data["patients_total"] == 1
    assert data["beds_total"] == 0


def test_bed_occupancy_report(client, tenant_a):
    headers = tenant_a["headers"]
    branch = client.get("/api/v1/organizations/current/branches", headers=headers).json()[0]
    ward = client.post(
        "/api/v1/wards", headers=headers, json={"branch_id": branch["id"], "name": "ICU"}
    ).json()
    room = client.post(
        "/api/v1/rooms", headers=headers, json={"ward_id": ward["id"], "room_number": "1", "capacity": 2}
    ).json()
    client.post("/api/v1/beds", headers=headers, json={"room_id": room["id"], "bed_number": "1"})
    client.post("/api/v1/beds", headers=headers, json={"room_id": room["id"], "bed_number": "2"})
    report = client.get("/api/v1/reports/bed-occupancy", headers=headers)
    assert report.status_code == 200, report.text
    assert report.json()["total_beds"] == 2
    assert report.json()["available_beds"] == 2
