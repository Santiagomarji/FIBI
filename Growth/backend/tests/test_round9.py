"""Round 9: Invoice lifecycle, calculations, and CX edge cases"""
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_invoice_full_lifecycle(client):
    """Create → verify totals → update → mark paid → verify status"""
    # Create
    r = client.post("/api/invoices", json={
        "number": "INV-LC-001", "customer_name": "Lifecycle Corp",
        "customer_email": "billing@example.com", "date": "2026-05-01", "due_date": "2026-06-01",
        "tax_rate": 10, "notes": "Net 30",
        "items": [
            {"description": "Design work", "quantity": 20, "unit_price": 100},
            {"description": "Development", "quantity": 40, "unit_price": 150},
        ]
    })
    assert r.status_code == 201
    inv = r.json()
    inv_id = inv["id"]

    # Verify calculations
    assert inv["subtotal"] == 8000  # 2000 + 6000
    assert inv["tax_amount"] == 800  # 8000 * 10%
    assert inv["total"] == 8800
    assert inv["status"] == "draft"
    assert len(inv["items"]) == 2

    # Get by ID
    r = client.get(f"/api/invoices/{inv_id}")
    assert r.status_code == 200
    assert r.json()["number"] == "INV-LC-001"

    # Update — change items and tax
    r = client.put(f"/api/invoices/{inv_id}", json={
        "number": "INV-LC-001", "customer_name": "Lifecycle Corp Updated",
        "date": "2026-05-01", "due_date": "2026-06-15", "tax_rate": 8.5,
        "items": [
            {"description": "Design work (revised)", "quantity": 25, "unit_price": 100},
            {"description": "Development", "quantity": 40, "unit_price": 150},
            {"description": "QA Testing", "quantity": 10, "unit_price": 80},
        ]
    })
    assert r.status_code == 200
    updated = r.json()
    assert updated["customer_name"] == "Lifecycle Corp Updated"
    assert updated["subtotal"] == 9300  # 2500 + 6000 + 800
    assert updated["tax_amount"] == 790.5  # 9300 * 8.5%
    assert updated["total"] == 10090.5
    assert len(updated["items"]) == 3

    # Mark paid
    r = client.post(f"/api/invoices/{inv_id}/mark-paid")
    assert r.json()["status"] == "paid"

    # Verify in list
    all_inv = client.get("/api/invoices").json()
    this = [i for i in all_inv if i["id"] == inv_id][0]
    assert this["status"] == "paid"

    # Delete
    assert client.delete(f"/api/invoices/{inv_id}").status_code == 204


def test_invoice_zero_tax(client):
    r = client.post("/api/invoices", json={
        "number": "INV-NOTAX", "customer_name": "No Tax LLC", "date": "2026-05-01",
        "tax_rate": 0, "items": [{"description": "Service", "quantity": 1, "unit_price": 500}]
    })
    inv = r.json()
    assert inv["tax_amount"] == 0
    assert inv["total"] == 500
    client.delete(f"/api/invoices/{inv['id']}")


def test_invoice_fractional_quantities(client):
    r = client.post("/api/invoices", json={
        "number": "INV-FRAC", "customer_name": "Frac Inc", "date": "2026-05-01",
        "tax_rate": 0, "items": [{"description": "Hours", "quantity": 2.5, "unit_price": 100}]
    })
    assert r.json()["subtotal"] == 250
    client.delete(f"/api/invoices/{r.json()['id']}")


def test_invoice_high_precision_tax(client):
    r = client.post("/api/invoices", json={
        "number": "INV-PREC", "customer_name": "Precision Co", "date": "2026-05-01",
        "tax_rate": 8.875, "items": [{"description": "Item", "quantity": 1, "unit_price": 99.99}]
    })
    inv = r.json()
    assert inv["subtotal"] == 99.99
    expected_tax = round(99.99 * 0.08875, 2)
    assert inv["tax_amount"] == expected_tax
    client.delete(f"/api/invoices/{inv['id']}")


def test_invoice_list_ordering(client):
    """Invoices should be ordered by date descending"""
    client.post("/api/invoices", json={"number": "INV-OLD", "customer_name": "A", "date": "2026-01-01", "tax_rate": 0, "items": [{"description": "x", "quantity": 1, "unit_price": 10}]})
    client.post("/api/invoices", json={"number": "INV-NEW", "customer_name": "B", "date": "2026-12-01", "tax_rate": 0, "items": [{"description": "x", "quantity": 1, "unit_price": 10}]})
    invs = client.get("/api/invoices").json()
    if len(invs) >= 2:
        assert invs[0]["date"] >= invs[-1]["date"]


def test_invoice_multiple_status_filters(client):
    # Create draft and paid invoices
    r1 = client.post("/api/invoices", json={"number": "INV-D1", "customer_name": "Draft", "date": "2026-05-01", "tax_rate": 0, "items": [{"description": "x", "quantity": 1, "unit_price": 10}]})
    r2 = client.post("/api/invoices", json={"number": "INV-P1", "customer_name": "Paid", "date": "2026-05-01", "tax_rate": 0, "items": [{"description": "x", "quantity": 1, "unit_price": 10}]})
    client.post(f"/api/invoices/{r2.json()['id']}/mark-paid")

    drafts = client.get("/api/invoices", params={"status": "draft"}).json()
    assert all(i["status"] == "draft" for i in drafts)

    paid = client.get("/api/invoices", params={"status": "paid"}).json()
    assert all(i["status"] == "paid" for i in paid)


def test_expense_deductible_toggle(client):
    r = client.post("/api/expenses", json={"date": "2026-05-01", "description": "Personal lunch", "amount": 25, "is_deductible": False})
    assert r.json()["is_deductible"] == False
    exp_id = r.json()["id"]

    r = client.put(f"/api/expenses/{exp_id}", json={"date": "2026-05-01", "description": "Business lunch", "amount": 25, "is_deductible": True})
    assert r.json()["is_deductible"] == True
    client.delete(f"/api/expenses/{exp_id}")


def test_category_filter_by_type(client):
    income_cats = client.get("/api/categories", params={"type": "income"}).json()
    assert all(c["type"] == "income" for c in income_cats)
    assert len(income_cats) >= 3

    expense_cats = client.get("/api/categories", params={"type": "expense"}).json()
    assert all(c["type"] == "expense" for c in expense_cats)
    assert len(expense_cats) >= 20
