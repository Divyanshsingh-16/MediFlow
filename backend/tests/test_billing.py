from decimal import Decimal


def _invoice(client, tenant, amount="1000.00"):
    headers = tenant["headers"]
    patient = client.post(
        "/api/v1/patients", headers=headers, json={"first_name": "Billing", "last_name": "Patient"}
    ).json()
    branch = client.get("/api/v1/organizations/current/branches", headers=headers).json()[0]
    response = client.post(
        "/api/v1/invoices", headers=headers,
        json={
            "branch_id": branch["id"], "patient_id": patient["id"],
            "items": [
                {"item_type": "consultation", "description": "Consultation", "quantity": 1, "unit_price": amount},
            ],
        },
    )
    assert response.status_code == 201, response.text
    return response.json(), headers


def test_partial_payment_updates_balance(client, tenant_a):
    invoice, headers = _invoice(client, tenant_a)
    assert invoice["status"] == "unpaid"
    payment = client.post(
        f"/api/v1/invoices/{invoice['id']}/payments", headers=headers,
        json={"amount": "300.00", "payment_method": "upi", "transaction_reference": "UPI-1"},
    )
    assert payment.status_code == 201, payment.text
    updated = client.get(f"/api/v1/invoices/{invoice['id']}", headers=headers).json()
    assert Decimal(str(updated["paid_amount"])) == Decimal("300.00")
    assert Decimal(str(updated["balance_amount"])) == Decimal("700.00")
    assert updated["status"] == "partially_paid"


def test_payment_cannot_exceed_balance(client, tenant_a):
    invoice, headers = _invoice(client, tenant_a)
    response = client.post(
        f"/api/v1/invoices/{invoice['id']}/payments", headers=headers,
        json={"amount": "1001.00", "payment_method": "cash"},
    )
    assert response.status_code == 422


def test_refund_requires_approval_and_restores_balance(client, tenant_a):
    invoice, headers = _invoice(client, tenant_a)
    payment = client.post(
        f"/api/v1/invoices/{invoice['id']}/payments", headers=headers,
        json={"amount": "400.00", "payment_method": "card"},
    ).json()
    refund = client.post(
        f"/api/v1/payments/{payment['id']}/refunds", headers=headers,
        json={"amount": "150.00", "reason": "Duplicate charge"},
    )
    assert refund.status_code == 201, refund.text
    assert refund.json()["status"] == "pending"
    approved = client.post(f"/api/v1/refunds/{refund.json()['id']}/approve", headers=headers)
    assert approved.status_code == 200, approved.text
    updated = client.get(f"/api/v1/invoices/{invoice['id']}", headers=headers).json()
    assert Decimal(str(updated["paid_amount"])) == Decimal("250.00")
    assert Decimal(str(updated["balance_amount"])) == Decimal("750.00")


def test_refund_cannot_exceed_payment(client, tenant_a):
    invoice, headers = _invoice(client, tenant_a)
    payment = client.post(
        f"/api/v1/invoices/{invoice['id']}/payments", headers=headers,
        json={"amount": "100.00", "payment_method": "cash"},
    ).json()
    refund = client.post(
        f"/api/v1/payments/{payment['id']}/refunds", headers=headers,
        json={"amount": "150.00", "reason": "Too much"},
    )
    assert refund.status_code == 422


def test_receipt_pdf(client, tenant_a):
    invoice, headers = _invoice(client, tenant_a)
    response = client.get(f"/api/v1/invoices/{invoice['id']}/receipt", headers=headers)
    assert response.status_code == 200
    assert response.content[:4] == b"%PDF"
