"""Round 2: Edge cases — validation, bad input, empty states, 404s"""
import io
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


# === Validation ===

def test_transaction_missing_fields(client):
    r = client.post("/api/transactions", json={})
    assert r.status_code == 422


def test_transaction_negative_amount(client):
    r = client.post("/api/transactions", json={"date": "2026-01-01", "description": "x", "amount": -5, "type": "income"})
    assert r.status_code == 422


def test_transaction_zero_amount(client):
    r = client.post("/api/transactions", json={"date": "2026-01-01", "description": "x", "amount": 0, "type": "income"})
    assert r.status_code == 422


def test_transaction_invalid_type(client):
    r = client.post("/api/transactions", json={"date": "2026-01-01", "description": "x", "amount": 10, "type": "bogus"})
    assert r.status_code == 422


def test_transaction_empty_description(client):
    r = client.post("/api/transactions", json={"date": "2026-01-01", "description": "", "amount": 10, "type": "income"})
    assert r.status_code == 422


def test_transaction_bad_date(client):
    r = client.post("/api/transactions", json={"date": "not-a-date", "description": "x", "amount": 10, "type": "income"})
    assert r.status_code == 422


def test_category_invalid_type(client):
    r = client.post("/api/categories", json={"name": "Test", "type": "bogus"})
    assert r.status_code == 422


def test_category_empty_name(client):
    r = client.post("/api/categories", json={"name": "", "type": "expense"})
    assert r.status_code == 422


def test_account_invalid_type(client):
    r = client.post("/api/accounts", json={"name": "Test", "type": "bogus"})
    assert r.status_code == 422


def test_expense_missing_description(client):
    r = client.post("/api/expenses", json={"date": "2026-01-01", "amount": 50})
    assert r.status_code == 422


def test_invoice_missing_customer(client):
    r = client.post("/api/invoices", json={"number": "X1", "date": "2026-01-01"})
    assert r.status_code == 422


def test_invoice_negative_tax_rate(client):
    r = client.post("/api/invoices", json={"number": "X2", "customer_name": "A", "date": "2026-01-01", "tax_rate": -5, "items": []})
    assert r.status_code == 422


def test_invoice_tax_rate_over_100(client):
    r = client.post("/api/invoices", json={"number": "X3", "customer_name": "A", "date": "2026-01-01", "tax_rate": 150, "items": []})
    assert r.status_code == 422


# === 404s ===

def test_transaction_not_found(client):
    assert client.get("/api/transactions").status_code == 200  # list works
    assert client.put("/api/transactions/99999", json={"date": "2026-01-01", "description": "x", "amount": 10, "type": "income"}).status_code == 404
    assert client.delete("/api/transactions/99999").status_code == 404


def test_category_not_found(client):
    assert client.put("/api/categories/99999", json={"name": "x", "type": "expense"}).status_code == 404
    assert client.delete("/api/categories/99999").status_code == 404


def test_account_not_found(client):
    assert client.get("/api/accounts/99999").status_code == 404
    assert client.delete("/api/accounts/99999").status_code == 404


def test_expense_not_found(client):
    assert client.delete("/api/expenses/99999").status_code == 404


def test_invoice_not_found(client):
    assert client.get("/api/invoices/99999").status_code == 404
    assert client.post("/api/invoices/99999/mark-paid").status_code == 404


def test_import_undo_not_found(client):
    assert client.post("/api/import/undo/99999").status_code == 404


# === Empty states ===

def test_empty_reports(client):
    """Reports should return valid structure even with no data for the date range"""
    p = {"start_date": "2099-01-01", "end_date": "2099-12-31"}
    pl = client.get("/api/reports/profit-loss", params=p).json()
    assert pl["total_income"] == 0 and pl["total_expenses"] == 0 and pl["net_profit"] == 0

    eb = client.get("/api/reports/expense-breakdown", params=p).json()
    assert eb == []

    cf = client.get("/api/reports/cash-flow", params=p).json()
    assert cf["net_cash_flow"] == 0


def test_empty_tax_year(client):
    """Tax for a year with no data should return zeros, not errors"""
    s = client.get("/api/tax/summary", params={"year": 2099}).json()
    assert s["gross_income"] == 0 and s["total_tax"] == 0


def test_empty_import_history(client):
    h = client.get("/api/import/history").json()
    assert isinstance(h, list)


# === Duplicate invoice number ===

def test_duplicate_invoice_number(client):
    client.post("/api/invoices", json={"number": "DUP-1", "customer_name": "A", "date": "2026-01-01", "tax_rate": 0, "items": [{"description": "x", "quantity": 1, "unit_price": 10}]})
    r = client.post("/api/invoices", json={"number": "DUP-1", "customer_name": "B", "date": "2026-01-01", "tax_rate": 0, "items": [{"description": "y", "quantity": 1, "unit_price": 20}]})
    assert r.status_code == 400


# === CSV upload with empty file ===

def test_csv_upload_empty(client):
    r = client.post("/api/import/upload", files={"file": ("empty.csv", io.BytesIO(b""), "text/csv")})
    assert r.status_code == 400
