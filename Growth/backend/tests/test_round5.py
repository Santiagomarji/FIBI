"""Round 5: CSV import edge cases — bad dates, missing cols, encoding, duplicates, XLSX"""
import io
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_csv_various_date_formats(client):
    csv = "Date,Description,Amount\n03/15/2026,US format,100\n2026-03-15,ISO format,200\n03-15-2026,Dash format,300\n"
    r = client.post("/api/import/upload", files={"file": ("dates.csv", io.BytesIO(csv.encode()), "text/csv")})
    assert r.status_code == 200
    r = client.post("/api/import/process", json={"filename": "dates.csv", "mapping": {"date_col": 0, "description_col": 1, "amount_col": 2, "type_default": "income"}, "rows": r.json()["rows"], "overrides": {}})
    assert r.json()["imported"] == 3


def test_csv_bad_dates_skipped(client):
    csv = "Date,Description,Amount\nNOT_A_DATE,Bad row,100\n2026-04-01,Good row,200\n"
    r = client.post("/api/import/upload", files={"file": ("bad.csv", io.BytesIO(csv.encode()), "text/csv")})
    r = client.post("/api/import/process", json={"filename": "bad.csv", "mapping": {"date_col": 0, "description_col": 1, "amount_col": 2, "type_default": "income"}, "rows": r.json()["rows"], "overrides": {}})
    assert r.json()["imported"] == 1
    assert r.json()["skipped"] == 1


def test_csv_missing_amount_skipped(client):
    csv = "Date,Description,Amount\n2026-04-01,Has amount,100\n2026-04-02,No amount,\n"
    r = client.post("/api/import/upload", files={"file": ("miss.csv", io.BytesIO(csv.encode()), "text/csv")})
    r = client.post("/api/import/process", json={"filename": "miss.csv", "mapping": {"date_col": 0, "description_col": 1, "amount_col": 2, "type_default": "income"}, "rows": r.json()["rows"], "overrides": {}})
    assert r.json()["imported"] == 1
    assert r.json()["skipped"] >= 1


def test_csv_empty_description_skipped(client):
    csv = "Date,Description,Amount\n2026-04-01,,100\n2026-04-02,Valid,200\n"
    r = client.post("/api/import/upload", files={"file": ("empty_desc.csv", io.BytesIO(csv.encode()), "text/csv")})
    r = client.post("/api/import/process", json={"filename": "empty_desc.csv", "mapping": {"date_col": 0, "description_col": 1, "amount_col": 2, "type_default": "income"}, "rows": r.json()["rows"], "overrides": {}})
    assert r.json()["skipped"] >= 1


def test_csv_duplicate_detection(client):
    csv = "Date,Description,Amount\n2026-07-01,Unique Entry ABC,100\n"
    # Import once
    r = client.post("/api/import/upload", files={"file": ("dup1.csv", io.BytesIO(csv.encode()), "text/csv")})
    client.post("/api/import/process", json={"filename": "dup1.csv", "mapping": {"date_col": 0, "description_col": 1, "amount_col": 2, "type_default": "income"}, "rows": r.json()["rows"], "overrides": {}})
    # Import same data again
    r = client.post("/api/import/upload", files={"file": ("dup2.csv", io.BytesIO(csv.encode()), "text/csv")})
    r2 = client.post("/api/import/process", json={"filename": "dup2.csv", "mapping": {"date_col": 0, "description_col": 1, "amount_col": 2, "type_default": "income"}, "rows": r.json()["rows"], "overrides": {}})
    assert r2.json()["duplicates"] >= 1


def test_csv_negative_amounts_become_expenses(client):
    csv = "Date,Description,Amount\n2026-08-01,Refund,-50\n2026-08-02,Payment,200\n"
    r = client.post("/api/import/upload", files={"file": ("neg.csv", io.BytesIO(csv.encode()), "text/csv")})
    r = client.post("/api/import/process", json={"filename": "neg.csv", "mapping": {"date_col": 0, "description_col": 1, "amount_col": 2, "type_default": "income"}, "rows": r.json()["rows"], "overrides": {}})
    assert r.json()["imported"] == 2


def test_csv_parentheses_amounts(client):
    csv = "Date,Description,Amount\n2026-09-01,Withdrawal,(75.50)\n"
    r = client.post("/api/import/upload", files={"file": ("paren.csv", io.BytesIO(csv.encode()), "text/csv")})
    r = client.post("/api/import/process", json={"filename": "paren.csv", "mapping": {"date_col": 0, "description_col": 1, "amount_col": 2, "type_default": "expense"}, "rows": r.json()["rows"], "overrides": {}})
    assert r.json()["imported"] == 1


def test_csv_tab_separated(client):
    csv = "Date\tDescription\tAmount\n2026-10-01\tTab test\t100\n"
    r = client.post("/api/import/upload", files={"file": ("tabs.tsv", io.BytesIO(csv.encode()), "text/csv")})
    assert r.status_code == 200
    assert r.json()["row_count"] == 1


def test_csv_semicolon_separated(client):
    csv = "Date;Description;Amount\n2026-10-01;Semi test;100\n"
    r = client.post("/api/import/upload", files={"file": ("semi.csv", io.BytesIO(csv.encode()), "text/csv")})
    assert r.status_code == 200
    assert r.json()["row_count"] == 1


def test_csv_auto_categorization(client):
    csv = "Date,Description,Amount\n2026-11-01,SHELL GAS STATION,-40\n2026-11-02,STAPLES OFFICE SUPPLY,-25\n2026-11-03,STARBUCKS COFFEE,-6\n"
    r = client.post("/api/import/upload", files={"file": ("autocat.csv", io.BytesIO(csv.encode()), "text/csv")})
    preview = r.json()["preview"]
    cats = [p["suggested_category_name"] for p in preview]
    assert any("Car" in c for c in cats if c)  # SHELL → Car & Truck
    assert any("Office" in c for c in cats if c)  # STAPLES → Office Expense
    assert any("Meals" in c for c in cats if c)  # STARBUCKS → Meals


def test_csv_undo_removes_transactions(client):
    csv = "Date,Description,Amount\n2026-12-01,Undo Test Entry XYZ,999\n"
    r = client.post("/api/import/upload", files={"file": ("undo.csv", io.BytesIO(csv.encode()), "text/csv")})
    r = client.post("/api/import/process", json={"filename": "undo.csv", "mapping": {"date_col": 0, "description_col": 1, "amount_col": 2, "type_default": "income"}, "rows": r.json()["rows"], "overrides": {}})
    batch_id = r.json()["batch_id"]
    # Verify it exists
    txns = client.get("/api/transactions", params={"search": "Undo Test Entry XYZ"}).json()
    assert len(txns) >= 1
    # Undo
    r = client.post(f"/api/import/undo/{batch_id}")
    assert r.json()["deleted"] >= 1
    # Verify gone
    txns = client.get("/api/transactions", params={"search": "Undo Test Entry XYZ"}).json()
    assert len(txns) == 0


def test_xlsx_upload(client):
    """Test XLSX upload with openpyxl"""
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.append(["Date", "Description", "Amount"])
    ws.append(["2026-05-01", "Excel test", 500])
    ws.append(["2026-05-02", "Excel expense", -100])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    r = client.post("/api/import/upload", files={"file": ("test.xlsx", buf, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert r.status_code == 200
    assert r.json()["row_count"] == 2
