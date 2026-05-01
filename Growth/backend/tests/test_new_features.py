"""Tests for growth analytics, recurring transactions, and drive feed config"""
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module", autouse=True)
def seed(client):
    cats = {c["name"]: c["id"] for c in client.get("/api/categories").json()}
    for m in range(1, 7):
        client.post("/api/transactions", json={"date": f"2026-{m:02d}-15", "description": f"Month {m} income", "amount": 5000 + m * 500, "type": "income", "category_id": cats["Sales/Revenue"]})
        client.post("/api/transactions", json={"date": f"2026-{m:02d}-20", "description": f"Month {m} rent", "amount": 2000, "type": "expense", "category_id": cats["Rent - Other"]})


# === Growth Analytics ===

def test_revenue_growth(client):
    r = client.get("/api/growth/revenue-growth", params={"year": 2026}).json()
    assert r["ytd_income"] > 0
    assert r["ytd_profit"] > 0
    assert len(r["months"]) == 6


def test_margins(client):
    r = client.get("/api/growth/margins", params={"year": 2026}).json()
    assert r["gross_margin"] > 0
    assert len(r["months"]) == 6


def test_break_even(client):
    r = client.get("/api/growth/break-even", params={"year": 2026}).json()
    assert r["break_even_month"] is not None
    assert len(r["cumulative"]) == 6


def test_runway(client):
    r = client.get("/api/growth/runway").json()
    assert r["cash_balance"] > 0
    assert r["avg_monthly_burn"] > 0


def test_yoy(client):
    r = client.get("/api/growth/yoy", params={"year1": 2025, "year2": 2026}).json()
    assert len(r["months"]) == 12


def test_growth_empty_year(client):
    r = client.get("/api/growth/revenue-growth", params={"year": 2099}).json()
    assert r["ytd_income"] == 0
    assert r["months"] == []


# === Recurring Transactions ===

def test_recurring_crud(client):
    r = client.post("/api/recurring", json={"description": "Monthly rent", "amount": 2000, "type": "expense", "frequency": "monthly", "start_date": "2026-01-01"})
    assert r.status_code == 201
    rec_id = r.json()["id"]
    recs = client.get("/api/recurring").json()
    assert any(r["id"] == rec_id for r in recs)
    assert client.delete(f"/api/recurring/{rec_id}").status_code == 204


def test_recurring_generate(client):
    r = client.post("/api/recurring", json={"description": "Weekly coffee", "amount": 25, "type": "expense", "frequency": "weekly", "start_date": "2025-01-01"})
    rec_id = r.json()["id"]
    gen = client.post("/api/recurring/generate").json()
    assert gen["generated"] >= 1
    client.delete(f"/api/recurring/{rec_id}")


def test_recurring_validation(client):
    assert client.post("/api/recurring", json={"description": "", "amount": 10, "type": "expense", "frequency": "monthly", "start_date": "2026-01-01"}).status_code == 422
    assert client.post("/api/recurring", json={"description": "x", "amount": -5, "type": "expense", "frequency": "monthly", "start_date": "2026-01-01"}).status_code == 422
    assert client.post("/api/recurring", json={"description": "x", "amount": 10, "type": "bogus", "frequency": "monthly", "start_date": "2026-01-01"}).status_code == 422


# === Drive Feed Config (no network calls) ===

def test_drive_feed_crud(client):
    r = client.get("/api/drive/feed/list").json()
    assert isinstance(r, list)


def test_drive_status(client):
    r = client.get("/api/drive/status").json()
    assert "connected" in r
