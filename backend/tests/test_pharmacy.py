from datetime import date, timedelta


def _medicine(client, tenant, name="Paracetamol 500mg"):
    return client.post(
        "/api/v1/pharmacy/medicines", headers=tenant["headers"],
        json={"name": name, "generic_name": "Paracetamol", "reorder_level": 5, "unit": "tablet"},
    ).json()


def _purchase(client, tenant, medicine_id, batch_number, qty, expiry_days=365, price="10.00"):
    response = client.post(
        "/api/v1/pharmacy/purchases", headers=tenant["headers"],
        json={"items": [{
            "medicine_id": medicine_id, "batch_number": batch_number,
            "expiry_date": str(date.today() + timedelta(days=expiry_days)),
            "quantity": qty, "unit_cost": "5.00", "selling_price": price,
        }]},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _rx(client, tenant):
    headers = tenant["headers"]
    doctor = client.post(
        "/api/v1/doctors", headers=headers,
        json={"full_name": "Dr Rx", "email": "rx-doctor@tenant-a.example.com"},
    ).json()
    patient = client.post("/api/v1/patients", headers=headers, json={"first_name": "Rx", "last_name": "Patient"}).json()
    branch = client.get("/api/v1/organizations/current/branches", headers=headers).json()[0]
    encounter = client.post(
        "/api/v1/encounters", headers=headers,
        json={"branch_id": branch["id"], "patient_id": patient["id"], "doctor_id": doctor["id"]},
    ).json()
    medicine = _medicine(client, tenant)
    rx = client.post(
        "/api/v1/prescriptions", headers=headers,
        json={
            "patient_id": patient["id"], "encounter_id": encounter["id"],
            "items": [{"medicine_id": medicine["id"], "medicine_name": medicine["name"], "dosage": "1 tab", "quantity": 3}],
        },
    ).json()
    return rx, medicine


def test_purchase_updates_batch_and_ledger(client, tenant_a):
    medicine = _medicine(client, tenant_a)
    _purchase(client, tenant_a, medicine["id"], "B-001", 10)
    stock = client.get("/api/v1/pharmacy/stock", headers=tenant_a["headers"]).json()
    assert stock[0]["total_available"] == 10
    ledger = client.get("/api/v1/pharmacy/stock-transactions", headers=tenant_a["headers"]).json()
    assert ledger["total"] == 1
    assert ledger["items"][0]["transaction_type"] == "purchase"


def test_dispense_uses_fefo_and_creates_invoice(client, tenant_a):
    rx, medicine = _rx(client, tenant_a)
    _purchase(client, tenant_a, medicine["id"], "LATE", 5, expiry_days=300, price="12.00")
    _purchase(client, tenant_a, medicine["id"], "SOON", 5, expiry_days=30, price="12.00")
    response = client.post(
        "/api/v1/pharmacy/dispense", headers=tenant_a["headers"],
        json={"prescription_id": rx["id"], "create_invoice": True},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["prescription_status"] == "dispensed"
    assert data["invoice_id"]
    batches = client.get(
        f"/api/v1/pharmacy/batches?medicine_id={medicine['id']}", headers=tenant_a["headers"]
    ).json()
    by_number = {b["batch_number"]: b for b in batches}
    assert by_number["SOON"]["quantity_available"] == 2
    assert by_number["LATE"]["quantity_available"] == 5


def test_dispense_blocks_expired_and_insufficient_stock(client, tenant_a):
    rx, medicine = _rx(client, tenant_a)
    _purchase(client, tenant_a, medicine["id"], "EXPIRED", 10, expiry_days=-1)
    response = client.post(
        "/api/v1/pharmacy/dispense", headers=tenant_a["headers"],
        json={"prescription_id": rx["id"], "create_invoice": False},
    )
    assert response.status_code == 409
    assert "expired" in response.json()["error"]["message"].lower()


def test_stock_adjustment_cannot_go_negative(client, tenant_a):
    medicine = _medicine(client, tenant_a)
    _purchase(client, tenant_a, medicine["id"], "B-002", 5)
    batch = client.get(f"/api/v1/pharmacy/batches?medicine_id={medicine['id']}", headers=tenant_a["headers"]).json()[0]
    bad = client.post(
        "/api/v1/pharmacy/stock-adjustments", headers=tenant_a["headers"],
        json={"batch_id": batch["id"], "quantity": -10, "reason": "Damaged stock"},
    )
    assert bad.status_code == 409
    good = client.post(
        "/api/v1/pharmacy/stock-adjustments", headers=tenant_a["headers"],
        json={"batch_id": batch["id"], "quantity": -2, "reason": "Damaged stock"},
    )
    assert good.status_code == 200
    assert good.json()["quantity_available"] == 3
