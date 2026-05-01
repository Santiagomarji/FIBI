import io
import os
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True, scope="module")
def cleanup():
    yield
    try:
        os.remove("data/finance.db")
    except OSError:
        pass


def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"


def test_categories_seeded(client):
    cats = client.get("/api/categories").json()
    assert len(cats) > 10
    assert "Advertising" in [c["name"] for c in cats]


def test_category_crud(client):
    r = client.post("/api/categories", json={"name": "Test Cat", "type": "expense"})
    assert r.status_code == 201
    cid = r.json()["id"]
    assert client.put(f"/api/categories/{cid}", json={"name": "Updated", "type": "expense"}).json()["name"] == "Updated"
    assert client.delete(f"/api/categories/{cid}").status_code == 204


def test_transaction_crud(client):
    r = client.post("/api/transactions", json={"date": "2026-03-15", "description": "Sale", "amount": 500, "type": "income"})
    assert r.status_code == 201
    tid = r.json()["id"]
    assert client.put(f"/api/transactions/{tid}", json={"date": "2026-03-15", "description": "Updated", "amount": 600, "type": "income"}).json()["amount"] == 600
    assert client.delete(f"/api/transactions/{tid}").status_code == 204


def test_transaction_summary(client):
    client.post("/api/transactions", json={"date": "2026-01-10", "description": "Inc", "amount": 1000, "type": "income"})
    client.post("/api/transactions", json={"date": "2026-01-15", "description": "Exp", "amount": 300, "type": "expense"})
    d = client.get("/api/transactions/summary", params={"start_date": "2026-01-01", "end_date": "2026-12-31"}).json()
    assert d["income"] >= 1000 and d["expenses"] >= 300


def test_expense_crud(client):
    r = client.post("/api/expenses", json={"date": "2026-02-01", "description": "Supplies", "amount": 50, "vendor": "Staples"})
    assert r.status_code == 201
    assert client.delete(f"/api/expenses/{r.json()['id']}").status_code == 204


def test_invoice_crud(client):
    r = client.post("/api/invoices", json={"number": "INV-T1", "customer_name": "Acme", "date": "2026-04-01", "tax_rate": 8.5, "items": [{"description": "Work", "quantity": 10, "unit_price": 150}]})
    assert r.status_code == 201
    inv = r.json()
    assert inv["subtotal"] == 1500 and inv["total"] > 1500
    assert client.post(f"/api/invoices/{inv['id']}/mark-paid").json()["status"] == "paid"
    assert client.delete(f"/api/invoices/{inv['id']}").status_code == 204


def test_reports(client):
    p = {"start_date": "2026-01-01", "end_date": "2026-12-31"}
    assert "net_profit" in client.get("/api/reports/profit-loss", params=p).json()
    assert client.get("/api/reports/expense-breakdown").status_code == 200
    assert client.get("/api/reports/income-trend", params={"months": 6}).status_code == 200
    assert "net_cash_flow" in client.get("/api/reports/cash-flow").json()


def test_tax(client):
    assert "net_profit" in client.get("/api/tax/schedule-c", params={"year": 2026}).json()
    assert "quarterly_payment" in client.get("/api/tax/quarterly-estimate", params={"year": 2026, "quarter": 1}).json()
    assert "deductions" in client.get("/api/tax/deductions", params={"year": 2026}).json()
    s = client.get("/api/tax/summary", params={"year": 2026}).json()
    assert "se_tax" in s and "schedule_c" in s


def test_csv_import(client):
    csv = "Date,Description,Amount\n2026-06-01,Test Income,500\n2026-06-02,SHELL GAS,-45.50\n"
    r = client.post("/api/import/upload", files={"file": ("t.csv", io.BytesIO(csv.encode()), "text/csv")})
    assert r.status_code == 200
    d = r.json()
    assert d["row_count"] == 2
    r = client.post("/api/import/process", json={"filename": "t.csv", "mapping": {"date_col": 0, "description_col": 1, "amount_col": 2, "type_default": "expense"}, "rows": d["rows"], "overrides": {}})
    assert r.json()["imported"] >= 1
    assert len(client.get("/api/import/history").json()) >= 1
    assert client.post(f"/api/import/undo/{r.json()['batch_id']}").status_code == 200


def test_drive_status(client):
    assert "connected" in client.get("/api/drive/status").json()


def test_accounts(client):
    r = client.post("/api/accounts", json={"name": "Checking", "type": "asset"})
    assert r.status_code == 201
    assert client.delete(f"/api/accounts/{r.json()['id']}").status_code == 204
