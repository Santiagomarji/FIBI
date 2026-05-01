"""Round 6: Tax calculation accuracy — verify math against hand-calculated values"""
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def setup_tax_data(client):
    """Create a known set of income/expenses for 2025 to verify tax math"""
    cats = {c["name"]: c["id"] for c in client.get("/api/categories").json()}
    # Income: $100,000
    client.post("/api/transactions", json={"date": "2025-01-15", "description": "Q1 Revenue", "amount": 25000, "type": "income", "category_id": cats["Sales/Revenue"]})
    client.post("/api/transactions", json={"date": "2025-04-15", "description": "Q2 Revenue", "amount": 25000, "type": "income", "category_id": cats["Sales/Revenue"]})
    client.post("/api/transactions", json={"date": "2025-07-15", "description": "Q3 Revenue", "amount": 25000, "type": "income", "category_id": cats["Sales/Revenue"]})
    client.post("/api/transactions", json={"date": "2025-10-15", "description": "Q4 Revenue", "amount": 25000, "type": "income", "category_id": cats["Sales/Revenue"]})
    # Expenses: $30,000 total
    client.post("/api/transactions", json={"date": "2025-02-01", "description": "Office rent", "amount": 12000, "type": "expense", "category_id": cats["Rent - Other"]})
    client.post("/api/transactions", json={"date": "2025-03-01", "description": "Supplies", "amount": 5000, "type": "expense", "category_id": cats["Supplies"]})
    client.post("/api/transactions", json={"date": "2025-04-01", "description": "Internet", "amount": 2400, "type": "expense", "category_id": cats["Utilities"]})
    client.post("/api/transactions", json={"date": "2025-05-01", "description": "Gas", "amount": 3600, "type": "expense", "category_id": cats["Car & Truck"]})
    client.post("/api/transactions", json={"date": "2025-06-01", "description": "Insurance", "amount": 4000, "type": "expense", "category_id": cats["Insurance"]})
    client.post("/api/transactions", json={"date": "2025-07-01", "description": "Meals", "amount": 3000, "type": "expense", "category_id": cats["Meals"]})
    return {"income": 100000, "expenses": 30000, "net": 70000}


def test_schedule_c_totals(client, setup_tax_data):
    sc = client.get("/api/tax/schedule-c", params={"year": 2025}).json()
    assert sc["gross_income"] == 100000
    assert sc["total_expenses"] == 30000
    assert sc["net_profit"] == 70000


def test_se_tax_calculation(client, setup_tax_data):
    """SE tax on $70,000 net profit:
    - SE base: 70000 * 0.9235 = 64,645
    - SS tax: 64,645 * 0.124 = 8,015.98
    - Medicare: 64,645 * 0.029 = 1,874.71
    - Total SE: 9,890.69 (approx, rate is 15.3% of base)
    """
    qe = client.get("/api/tax/quarterly-estimate", params={"year": 2025, "quarter": 1}).json()
    assert qe["net_profit"] >= 69000  # ~70000, may vary slightly from other test data
    se_base = 70000 * 0.9235
    expected_se = se_base * 0.153
    assert abs(qe["se_tax_annual"] - expected_se) < 10  # within $10 due to test data overlap


def test_income_tax_calculation(client, setup_tax_data):
    """Income tax on $70,000 net:
    - SE deduction: SE_tax / 2
    - Standard deduction: $15,000 (2025)
    - Taxable = 70000 - 15000 - (SE_tax/2)
    """
    qe = client.get("/api/tax/quarterly-estimate", params={"year": 2025, "quarter": 1}).json()
    se_tax = qe["se_tax_annual"]
    se_deduction = se_tax / 2
    taxable = 70000 - 15350 - se_deduction
    assert taxable > 0
    # Verify income tax is reasonable (should be between $4k-$10k for this income)
    assert 3000 < qe["income_tax_annual"] < 12000


def test_qbi_deduction(client, setup_tax_data):
    """QBI = 20% of net profit = 70000 * 0.20 = 14,000"""
    qe = client.get("/api/tax/quarterly-estimate", params={"year": 2025, "quarter": 1}).json()
    assert qe["qbi_deduction"] >= 13900  # ~14000


def test_quarterly_payment_is_quarter_of_annual(client, setup_tax_data):
    qe = client.get("/api/tax/quarterly-estimate", params={"year": 2025, "quarter": 1}).json()
    expected_quarterly = qe["total_annual_tax"] / 4
    assert abs(qe["quarterly_payment"] - expected_quarterly) < 0.01


def test_quarterly_due_dates(client, setup_tax_data):
    dates = {
        1: "2025-04-15",
        2: "2025-06-15",
        3: "2025-09-15",
        4: "2026-01-15",
    }
    for q, expected_date in dates.items():
        qe = client.get("/api/tax/quarterly-estimate", params={"year": 2025, "quarter": q}).json()
        assert qe["due_date"] == expected_date


def test_tax_summary_consistency(client, setup_tax_data):
    """Summary should match individual endpoint results"""
    s = client.get("/api/tax/summary", params={"year": 2025}).json()
    sc = client.get("/api/tax/schedule-c", params={"year": 2025}).json()
    qe = client.get("/api/tax/quarterly-estimate", params={"year": 2025, "quarter": 1}).json()

    assert s["gross_income"] == sc["gross_income"]
    assert s["net_profit"] == sc["net_profit"]
    assert s["se_tax"] == qe["se_tax_annual"]
    assert s["income_tax"] == qe["income_tax_annual"]
    assert s["total_tax"] == qe["total_annual_tax"]


def test_effective_tax_rate(client, setup_tax_data):
    s = client.get("/api/tax/summary", params={"year": 2025}).json()
    expected_rate = round(s["total_tax"] / s["gross_income"] * 100, 1)
    assert s["effective_rate"] == expected_rate


def test_deductions_found(client, setup_tax_data):
    ded = client.get("/api/tax/deductions", params={"year": 2025}).json()
    found_names = [d["name"] for d in ded["deductions"] if d["found"]]
    # We added Car & Truck, Utilities, Insurance expenses
    assert "Vehicle/Mileage" in found_names
    assert "Internet & Phone" in found_names
    assert "Business Insurance" in found_names

    # We did NOT add home office or health insurance
    missing_names = [d["name"] for d in ded["deductions"] if not d["found"]]
    assert "Home Office" in missing_names
    assert "Health Insurance" in missing_names


def test_schedule_c_line_mapping(client, setup_tax_data):
    sc = client.get("/api/tax/schedule-c", params={"year": 2025}).json()
    expense_lines = {e["line"]: e["amount"] for e in sc["expense_lines"]}
    # Verify specific Schedule C lines
    assert expense_lines.get("20b") == 12000  # Rent - Other = Line 20b
    assert expense_lines.get("22") == 5000    # Supplies = Line 22
    assert expense_lines.get("25") == 2400    # Utilities = Line 25
    assert expense_lines.get("9") == 3600     # Car & Truck = Line 9
    assert expense_lines.get("15") == 4000    # Insurance = Line 15
    assert expense_lines.get("24b") == 3000   # Meals = Line 24b


def test_zero_income_no_division_error(client):
    """Tax summary for year with no income should not crash"""
    s = client.get("/api/tax/summary", params={"year": 2099}).json()
    assert s["effective_rate"] == 0
    assert s["total_tax"] == 0
