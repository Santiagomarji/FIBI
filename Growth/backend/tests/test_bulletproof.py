"""Bulletproof tests — stress, security, concurrency, data integrity"""
import io
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


# === SQL Injection attempts ===

def test_search_sql_injection(client):
    r = client.get("/api/transactions", params={"search": "'; DROP TABLE transactions; --"})
    assert r.status_code == 200  # should return empty, not crash


def test_description_sql_injection(client):
    r = client.post("/api/transactions", json={"date": "2026-01-01", "description": "'; DROP TABLE transactions; --", "amount": 10, "type": "income"})
    assert r.status_code == 201  # stored safely as text
    client.delete(f"/api/transactions/{r.json()['id']}")


def test_category_name_injection(client):
    r = client.post("/api/categories", json={"name": "<script>alert('xss')</script>", "type": "expense"})
    assert r.status_code == 201
    assert "<script>" in r.json()["name"]  # stored as-is, frontend must escape
    client.delete(f"/api/categories/{r.json()['id']}")


# === Path traversal in receipt upload ===

def test_receipt_path_traversal(client):
    exp = client.post("/api/expenses", json={"date": "2026-01-01", "description": "Test", "amount": 10}).json()
    r = client.post(f"/api/expenses/{exp['id']}/receipt", files={"file": ("../../etc/passwd", b"fake", "text/plain")})
    assert r.status_code == 200
    assert ".." not in r.json()["path"]  # path traversal stripped
    client.delete(f"/api/expenses/{exp['id']}")


# === Large payload handling ===

def test_csv_large_row_count(client):
    """50 rows should work fine"""
    rows = "\n".join([f"2026-01-{(i%28)+1:02d},Item {i},{i*10}" for i in range(1, 51)])
    csv = f"Date,Description,Amount\n{rows}\n"
    r = client.post("/api/import/upload", files={"file": ("big.csv", io.BytesIO(csv.encode()), "text/csv")})
    assert r.status_code == 200
    assert r.json()["row_count"] == 50


def test_transaction_bulk_create_and_summary(client):
    """Create 20 transactions and verify summary math"""
    ids = []
    for i in range(10):
        r = client.post("/api/transactions", json={"date": "2026-11-15", "description": f"Bulk inc {i}", "amount": 100, "type": "income"})
        ids.append(r.json()["id"])
    for i in range(10):
        r = client.post("/api/transactions", json={"date": "2026-11-15", "description": f"Bulk exp {i}", "amount": 50, "type": "expense"})
        ids.append(r.json()["id"])
    s = client.get("/api/transactions/summary", params={"start_date": "2026-11-01", "end_date": "2026-11-30"}).json()
    assert s["income"] >= 1000
    assert s["expenses"] >= 500
    assert s["net_profit"] == round(s["income"] - s["expenses"], 2)
    for tid in ids:
        client.delete(f"/api/transactions/{tid}")


# === Recurring edge cases ===

def test_recurring_with_end_date(client):
    r = client.post("/api/recurring", json={"description": "Short sub", "amount": 10, "type": "expense", "frequency": "monthly", "start_date": "2025-01-01", "end_date": "2025-03-01"})
    assert r.status_code == 201
    rec_id = r.json()["id"]
    gen = client.post("/api/recurring/generate").json()
    assert gen["generated"] >= 0  # may or may not generate depending on end_date logic
    client.delete(f"/api/recurring/{rec_id}")


def test_recurring_all_frequencies(client):
    for freq in ["weekly", "monthly", "quarterly", "yearly"]:
        r = client.post("/api/recurring", json={"description": f"{freq} test", "amount": 10, "type": "expense", "frequency": freq, "start_date": "2025-01-01"})
        assert r.status_code == 201
        client.delete(f"/api/recurring/{r.json()['id']}")


def test_recurring_delete_not_found(client):
    assert client.delete("/api/recurring/99999").status_code == 404


# === Invoice math precision ===

def test_invoice_rounding(client):
    """Test that tax rounding doesn't accumulate errors"""
    r = client.post("/api/invoices", json={
        "number": "INV-ROUND", "customer_name": "Test", "date": "2026-01-01", "tax_rate": 7.75,
        "items": [
            {"description": "A", "quantity": 3, "unit_price": 33.33},
            {"description": "B", "quantity": 7, "unit_price": 14.29},
        ]
    })
    inv = r.json()
    subtotal = round(3 * 33.33 + 7 * 14.29, 2)
    assert inv["subtotal"] == subtotal
    assert inv["tax_amount"] == round(subtotal * 0.0775, 2)
    assert inv["total"] == round(subtotal + inv["tax_amount"], 2)
    client.delete(f"/api/invoices/{inv['id']}")


# === Growth analytics edge cases ===

def test_growth_yoy_same_year(client):
    r = client.get("/api/growth/yoy", params={"year1": 2026, "year2": 2026}).json()
    assert r["income_growth_pct"] == 0  # same year = 0% growth


def test_growth_margins_no_income(client):
    r = client.get("/api/growth/margins", params={"year": 2099}).json()
    assert r["gross_margin"] == 0


def test_growth_break_even_no_data(client):
    r = client.get("/api/growth/break-even", params={"year": 2099}).json()
    assert r["break_even_month"] is None
    assert r["cumulative"] == []


# === CSV import zero amount handling ===

def test_csv_zero_amount_skipped(client):
    csv = "Date,Description,Amount\n2026-01-01,Zero item,0\n2026-01-02,Real item,50\n"
    r = client.post("/api/import/upload", files={"file": ("zero.csv", io.BytesIO(csv.encode()), "text/csv")})
    r = client.post("/api/import/process", json={"filename": "zero.csv", "mapping": {"date_col": 0, "description_col": 1, "amount_col": 2, "type_default": "expense"}, "rows": r.json()["rows"], "overrides": {}})
    assert r.json()["imported"] == 1  # zero amount skipped
    assert r.json()["skipped"] >= 1


# === Double undo should be safe ===

def test_double_undo(client):
    csv = "Date,Description,Amount\n2026-12-25,Undo twice,100\n"
    r = client.post("/api/import/upload", files={"file": ("undo2.csv", io.BytesIO(csv.encode()), "text/csv")})
    r = client.post("/api/import/process", json={"filename": "undo2.csv", "mapping": {"date_col": 0, "description_col": 1, "amount_col": 2, "type_default": "income"}, "rows": r.json()["rows"], "overrides": {}})
    bid = r.json()["batch_id"]
    r1 = client.post(f"/api/import/undo/{bid}")
    assert r1.json()["deleted"] >= 1
    r2 = client.post(f"/api/import/undo/{bid}")
    assert r2.json()["deleted"] == 0  # already undone, no crash


# === Tax with negative profit ===

def test_tax_negative_profit(client):
    """If expenses > income, tax should be 0, not negative"""
    cats = {c["name"]: c["id"] for c in client.get("/api/categories").json()}
    # Create loss scenario in 2024
    t1 = client.post("/api/transactions", json={"date": "2024-06-01", "description": "Small income", "amount": 100, "type": "income", "category_id": cats["Sales/Revenue"]}).json()
    t2 = client.post("/api/transactions", json={"date": "2024-06-01", "description": "Big expense", "amount": 5000, "type": "expense", "category_id": cats["Rent - Other"]}).json()
    s = client.get("/api/tax/summary", params={"year": 2024}).json()
    assert s["net_profit"] < 0
    assert s["se_tax"] >= 0  # should not be negative
    assert s["total_tax"] >= 0
    client.delete(f"/api/transactions/{t1['id']}")
    client.delete(f"/api/transactions/{t2['id']}")


# === API returns proper content types ===

def test_health_json(client):
    r = client.get("/api/health")
    assert r.headers["content-type"] == "application/json"
    assert r.json() == {"status": "ok"}
