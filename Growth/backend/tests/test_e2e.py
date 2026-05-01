"""Round 3: Simulate a full business month — income, expenses, invoices, CSV import, tax check"""
import io
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def categories(client):
    return {c["name"]: c["id"] for c in client.get("/api/categories").json()}


def test_full_business_month(client, categories):
    # === Week 1: Record income ===
    r = client.post("/api/transactions", json={"date": "2026-03-02", "description": "Client A - Web Design", "amount": 3500, "type": "income", "category_id": categories["Sales/Revenue"]})
    assert r.status_code == 201

    r = client.post("/api/transactions", json={"date": "2026-03-05", "description": "Client B - Consulting", "amount": 1200, "type": "income", "category_id": categories["Sales/Revenue"]})
    assert r.status_code == 201

    # === Week 2: Record expenses ===
    expenses_data = [
        {"date": "2026-03-08", "description": "Adobe Creative Suite", "amount": 54.99, "vendor": "Adobe", "category_id": categories["Supplies"]},
        {"date": "2026-03-09", "description": "Gas for client meeting", "amount": 45.00, "vendor": "Shell", "category_id": categories["Car & Truck"]},
        {"date": "2026-03-10", "description": "Business lunch with client", "amount": 67.50, "vendor": "Restaurant", "category_id": categories["Meals"]},
        {"date": "2026-03-12", "description": "Office supplies", "amount": 32.99, "vendor": "Staples", "category_id": categories["Office Expense"]},
        {"date": "2026-03-15", "description": "Internet bill", "amount": 89.99, "vendor": "Comcast", "category_id": categories["Utilities"]},
    ]
    for exp in expenses_data:
        r = client.post("/api/expenses", json=exp)
        assert r.status_code == 201

    # Also record as transactions
    for exp in expenses_data:
        r = client.post("/api/transactions", json={"date": exp["date"], "description": exp["description"], "amount": exp["amount"], "type": "expense", "category_id": exp["category_id"]})
        assert r.status_code == 201

    # === Week 3: Create and send invoice ===
    r = client.post("/api/invoices", json={
        "number": "INV-2026-003", "customer_name": "Client C - Acme Corp",
        "customer_email": "billing@acme.example.com", "date": "2026-03-15", "due_date": "2026-04-15",
        "tax_rate": 8.25,
        "items": [
            {"description": "Website redesign", "quantity": 1, "unit_price": 2500},
            {"description": "SEO optimization", "quantity": 5, "unit_price": 200},
            {"description": "Content writing (hours)", "quantity": 8, "unit_price": 75},
        ]
    })
    assert r.status_code == 201
    inv = r.json()
    assert inv["subtotal"] == 4100.0  # 2500 + 1000 + 600
    assert inv["tax_amount"] == 338.25  # 4100 * 0.0825
    assert inv["total"] == 4438.25
    assert len(inv["items"]) == 3

    # === Week 4: Import bank statement CSV ===
    bank_csv = """Date,Description,Amount
2026-03-20,VENMO PAYMENT FROM CLIENT D,800.00
2026-03-22,AMAZON WEB SERVICES,-29.99
2026-03-23,STARBUCKS COFFEE,-5.75
2026-03-25,UBER RIDE TO MEETING,-22.50
2026-03-28,DEPOSIT - CLIENT E,1500.00
"""
    r = client.post("/api/import/upload", files={"file": ("march_bank.csv", io.BytesIO(bank_csv.encode()), "text/csv")})
    assert r.status_code == 200
    upload = r.json()
    assert upload["row_count"] == 5
    assert upload["file_type"] == "bank_statement"

    # Check auto-categorization worked
    preview_cats = [p["suggested_category_name"] for p in upload["preview"]]
    assert any("Meals" in c for c in preview_cats if c)  # STARBUCKS should match Meals

    # Process the import
    r = client.post("/api/import/process", json={
        "filename": "march_bank.csv",
        "mapping": {"date_col": 0, "description_col": 1, "amount_col": 2, "type_default": "expense"},
        "rows": upload["rows"], "overrides": {}
    })
    assert r.status_code == 200
    result = r.json()
    assert result["imported"] == 5
    assert result["duplicates"] == 0

    # === End of month: Check reports ===
    params = {"start_date": "2026-03-01", "end_date": "2026-03-31"}

    # P&L
    pl = client.get("/api/reports/profit-loss", params=params).json()
    assert pl["total_income"] > 0
    assert pl["total_expenses"] > 0
    assert pl["net_profit"] == round(pl["total_income"] - pl["total_expenses"], 2)

    # Expense breakdown
    eb = client.get("/api/reports/expense-breakdown", params=params).json()
    assert len(eb) > 0
    cat_names = [e["category"] for e in eb]
    assert any("Meals" in c for c in cat_names)

    # Cash flow
    cf = client.get("/api/reports/cash-flow", params=params).json()
    assert cf["inflows"] > 0
    assert cf["outflows"] > 0

    # === Tax check ===
    tax = client.get("/api/tax/summary", params={"year": 2026}).json()
    assert tax["gross_income"] > 0
    assert tax["se_tax"] > 0
    assert tax["quarterly_payment"] > 0
    assert tax["effective_rate"] > 0

    # Schedule C should have line items
    sc = client.get("/api/tax/schedule-c", params={"year": 2026}).json()
    assert len(sc["income_lines"]) > 0
    assert len(sc["expense_lines"]) > 0

    # Deductions
    ded = client.get("/api/tax/deductions", params={"year": 2026}).json()
    found = [d["name"] for d in ded["deductions"] if d["found"]]
    assert "Vehicle/Mileage" in found  # We had Car & Truck expenses
    assert "Internet & Phone" in found  # We had Utilities

    # === Verify transaction filters work ===
    income_only = client.get("/api/transactions", params={"type": "income", "start_date": "2026-03-01", "end_date": "2026-03-31"}).json()
    assert all(t["type"] == "income" for t in income_only)

    expense_only = client.get("/api/transactions", params={"type": "expense", "start_date": "2026-03-01", "end_date": "2026-03-31"}).json()
    assert all(t["type"] == "expense" for t in expense_only)

    search = client.get("/api/transactions", params={"search": "Adobe"}).json()
    assert any("Adobe" in t["description"] for t in search)

    # === Mark invoice as paid ===
    r = client.post(f"/api/invoices/{inv['id']}/mark-paid")
    assert r.json()["status"] == "paid"

    # Verify paid filter
    paid = client.get("/api/invoices", params={"status": "paid"}).json()
    assert any(i["id"] == inv["id"] for i in paid)

    # === Monthly trend should show March ===
    trend = client.get("/api/transactions/monthly-trend", params={"months": 12}).json()
    march = [t for t in trend if t["month"] == "2026-03"]
    assert len(march) == 1
    assert march[0]["income"] > 0
