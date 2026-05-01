"""Round 8: Search, filter, and pagination tests"""
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module", autouse=True)
def seed_data(client):
    cats = {c["name"]: c["id"] for c in client.get("/api/categories").json()}
    data = [
        {"date": "2026-02-01", "description": "Freelance web design", "amount": 3000, "type": "income", "category_id": cats["Sales/Revenue"]},
        {"date": "2026-02-05", "description": "Freelance consulting", "amount": 1500, "type": "income", "category_id": cats["Sales/Revenue"]},
        {"date": "2026-02-10", "description": "SHELL gas station", "amount": 45, "type": "expense", "category_id": cats["Car & Truck"]},
        {"date": "2026-02-15", "description": "STAPLES office supplies", "amount": 120, "type": "expense", "category_id": cats["Office Expense"]},
        {"date": "2026-02-20", "description": "Adobe subscription", "amount": 55, "type": "expense", "category_id": cats["Supplies"]},
        {"date": "2026-03-01", "description": "March client payment", "amount": 5000, "type": "income", "category_id": cats["Sales/Revenue"]},
        {"date": "2026-03-15", "description": "Restaurant lunch", "amount": 35, "type": "expense", "category_id": cats["Meals"]},
    ]
    for d in data:
        client.post("/api/transactions", json=d)


def test_filter_by_type_income(client):
    r = client.get("/api/transactions", params={"type": "income", "start_date": "2026-02-01", "end_date": "2026-03-31"}).json()
    assert len(r) >= 3
    assert all(t["type"] == "income" for t in r)


def test_filter_by_type_expense(client):
    r = client.get("/api/transactions", params={"type": "expense", "start_date": "2026-02-01", "end_date": "2026-03-31"}).json()
    assert len(r) >= 4
    assert all(t["type"] == "expense" for t in r)


def test_filter_by_date_range(client):
    r = client.get("/api/transactions", params={"start_date": "2026-02-01", "end_date": "2026-02-28"}).json()
    for t in r:
        assert "2026-02" in t["date"]


def test_filter_by_category(client):
    cats = {c["name"]: c["id"] for c in client.get("/api/categories").json()}
    r = client.get("/api/transactions", params={"category_id": cats["Sales/Revenue"]}).json()
    assert all(t["category_name"] == "Sales/Revenue" for t in r)


def test_search_by_description(client):
    r = client.get("/api/transactions", params={"search": "Freelance"}).json()
    assert len(r) >= 2
    assert all("Freelance" in t["description"] or "freelance" in t["description"] for t in r)


def test_search_case_insensitive(client):
    r = client.get("/api/transactions", params={"search": "shell"}).json()
    assert len(r) >= 1
    assert any("SHELL" in t["description"] for t in r)


def test_search_partial_match(client):
    r = client.get("/api/transactions", params={"search": "Adobe"}).json()
    assert len(r) >= 1


def test_search_no_results(client):
    r = client.get("/api/transactions", params={"search": "ZZZZNONEXISTENT"}).json()
    assert len(r) == 0


def test_combined_filters(client):
    r = client.get("/api/transactions", params={"type": "expense", "search": "SHELL", "start_date": "2026-02-01", "end_date": "2026-02-28"}).json()
    assert len(r) >= 1
    assert all(t["type"] == "expense" for t in r)


def test_pagination_limit(client):
    r = client.get("/api/transactions", params={"limit": 2}).json()
    assert len(r) <= 2


def test_pagination_offset(client):
    all_txns = client.get("/api/transactions", params={"limit": 100}).json()
    if len(all_txns) > 2:
        page1 = client.get("/api/transactions", params={"limit": 2, "offset": 0}).json()
        page2 = client.get("/api/transactions", params={"limit": 2, "offset": 2}).json()
        assert page1[0]["id"] != page2[0]["id"]


def test_expense_filter_by_vendor(client):
    client.post("/api/expenses", json={"date": "2026-02-10", "description": "Gas", "amount": 45, "vendor": "Shell"})
    client.post("/api/expenses", json={"date": "2026-02-15", "description": "Supplies", "amount": 120, "vendor": "Staples"})
    r = client.get("/api/expenses", params={"vendor": "Shell"}).json()
    assert len(r) >= 1
    assert all("Shell" in (e.get("vendor") or "") or "shell" in (e.get("vendor") or "").lower() for e in r)


def test_expense_filter_by_date(client):
    r = client.get("/api/expenses", params={"start_date": "2026-02-01", "end_date": "2026-02-28"}).json()
    assert isinstance(r, list)


def test_invoice_filter_by_status(client):
    client.post("/api/invoices", json={"number": "FILT-1", "customer_name": "A", "date": "2026-02-01", "tax_rate": 0, "items": [{"description": "x", "quantity": 1, "unit_price": 100}]})
    r = client.get("/api/invoices", params={"status": "draft"}).json()
    assert all(i["status"] == "draft" for i in r)


def test_transaction_summary_with_filters(client):
    s = client.get("/api/transactions/summary", params={"start_date": "2026-02-01", "end_date": "2026-02-28"}).json()
    assert s["income"] >= 4500  # 3000 + 1500
    assert s["expenses"] >= 220  # 45 + 120 + 55
    assert s["net_profit"] == round(s["income"] - s["expenses"], 2)
