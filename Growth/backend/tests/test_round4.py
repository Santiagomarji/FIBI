"""Round 4: Bug hunting — error handling, data integrity, boundary conditions"""
import io
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


# === Transaction data integrity ===

def test_transaction_large_amount(client):
    r = client.post("/api/transactions", json={"date": "2026-01-01", "description": "Big sale", "amount": 999999.99, "type": "income"})
    assert r.status_code == 201
    assert r.json()["amount"] == 999999.99
    client.delete(f"/api/transactions/{r.json()['id']}")


def test_transaction_small_amount(client):
    r = client.post("/api/transactions", json={"date": "2026-01-01", "description": "Penny", "amount": 0.01, "type": "expense"})
    assert r.status_code == 201
    assert r.json()["amount"] == 0.01
    client.delete(f"/api/transactions/{r.json()['id']}")


def test_transaction_special_chars_description(client):
    r = client.post("/api/transactions", json={"date": "2026-01-01", "description": "O'Brien & Co. — payment #123 <test>", "amount": 100, "type": "income"})
    assert r.status_code == 201
    assert "O'Brien" in r.json()["description"]
    client.delete(f"/api/transactions/{r.json()['id']}")


def test_transaction_long_description(client):
    desc = "A" * 500  # max length
    r = client.post("/api/transactions", json={"date": "2026-01-01", "description": desc, "amount": 10, "type": "income"})
    assert r.status_code == 201
    client.delete(f"/api/transactions/{r.json()['id']}")


def test_transaction_over_max_description(client):
    desc = "A" * 501
    r = client.post("/api/transactions", json={"date": "2026-01-01", "description": desc, "amount": 10, "type": "income"})
    assert r.status_code == 422


# === Expense receipt upload ===

def test_receipt_upload_to_nonexistent_expense(client):
    r = client.post("/api/expenses/99999/receipt", files={"file": ("receipt.jpg", b"fake", "image/jpeg")})
    assert r.status_code == 404


def test_receipt_upload_works(client):
    exp = client.post("/api/expenses", json={"date": "2026-01-01", "description": "Test", "amount": 10}).json()
    r = client.post(f"/api/expenses/{exp['id']}/receipt", files={"file": ("receipt.png", b"PNG_DATA", "image/png")})
    assert r.status_code == 200
    assert "path" in r.json()
    client.delete(f"/api/expenses/{exp['id']}")


# === Invoice edge cases ===

def test_invoice_zero_items(client):
    r = client.post("/api/invoices", json={"number": "INV-ZERO", "customer_name": "Test", "date": "2026-01-01", "tax_rate": 0, "items": []})
    assert r.status_code == 201
    assert r.json()["total"] == 0
    client.delete(f"/api/invoices/{r.json()['id']}")


def test_invoice_many_items(client):
    items = [{"description": f"Item {i}", "quantity": i + 1, "unit_price": 10.0} for i in range(20)]
    r = client.post("/api/invoices", json={"number": "INV-MANY", "customer_name": "Test", "date": "2026-01-01", "tax_rate": 10, "items": items})
    assert r.status_code == 201
    inv = r.json()
    expected_subtotal = sum((i + 1) * 10.0 for i in range(20))
    assert inv["subtotal"] == expected_subtotal
    assert inv["total"] == round(expected_subtotal * 1.1, 2)
    client.delete(f"/api/invoices/{inv['id']}")


def test_invoice_update(client):
    r = client.post("/api/invoices", json={"number": "INV-UPD", "customer_name": "Old", "date": "2026-01-01", "tax_rate": 0, "items": [{"description": "A", "quantity": 1, "unit_price": 100}]})
    inv_id = r.json()["id"]
    r = client.put(f"/api/invoices/{inv_id}", json={"number": "INV-UPD", "customer_name": "New", "date": "2026-02-01", "tax_rate": 5, "items": [{"description": "B", "quantity": 2, "unit_price": 200}]})
    assert r.status_code == 200
    assert r.json()["customer_name"] == "New"
    assert r.json()["subtotal"] == 400
    assert len(r.json()["items"]) == 1
    client.delete(f"/api/invoices/{inv_id}")


# === CSV import with various formats ===

def test_csv_import_with_debit_credit_columns(client):
    csv = "Date,Description,Debit,Credit\n2026-04-01,Payment,,500\n2026-04-02,Rent,1200,\n"
    r = client.post("/api/import/upload", files={"file": ("bank.csv", io.BytesIO(csv.encode()), "text/csv")})
    assert r.status_code == 200
    assert r.json()["row_count"] == 2


def test_csv_import_with_dollar_signs(client):
    csv = "Date,Description,Amount\n2026-04-01,Sale,$1000.00\n2026-04-02,Expense,($50.00)\n"
    r = client.post("/api/import/upload", files={"file": ("bank2.csv", io.BytesIO(csv.encode()), "text/csv")})
    assert r.status_code == 200


# === Reports with specific date ranges ===

def test_report_single_day(client):
    client.post("/api/transactions", json={"date": "2026-06-15", "description": "Single day", "amount": 100, "type": "income"})
    pl = client.get("/api/reports/profit-loss", params={"start_date": "2026-06-15", "end_date": "2026-06-15"}).json()
    assert pl["total_income"] >= 100


def test_monthly_trend_returns_list(client):
    trend = client.get("/api/transactions/monthly-trend", params={"months": 3}).json()
    assert isinstance(trend, list)
    for item in trend:
        assert "month" in item and "income" in item and "expenses" in item


# === Tax with no data ===

def test_tax_quarterly_all_quarters(client):
    for q in [1, 2, 3, 4]:
        r = client.get("/api/tax/quarterly-estimate", params={"year": 2026, "quarter": q})
        assert r.status_code == 200
        assert "due_date" in r.json()


def test_tax_invalid_quarter(client):
    r = client.get("/api/tax/quarterly-estimate", params={"year": 2026, "quarter": 5})
    assert r.status_code == 422

    r = client.get("/api/tax/quarterly-estimate", params={"year": 2026, "quarter": 0})
    assert r.status_code == 422
