from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from datetime import datetime
from app.database import get_db
from app.models import Transaction

router = APIRouter(prefix="/api/growth", tags=["growth"])


def _monthly_totals(db: Session, year: int):
    rows = (
        db.query(extract("month", Transaction.date).label("month"), Transaction.type, func.sum(Transaction.amount))
        .filter(extract("year", Transaction.date) == year)
        .group_by("month", Transaction.type).all()
    )
    months = {}
    for m, t, amt in rows:
        m = int(m)
        if m not in months:
            months[m] = {"month": m, "income": 0, "expenses": 0}
        if t == "income":
            months[m]["income"] = round(amt, 2)
        elif t == "expense":
            months[m]["expenses"] = round(amt, 2)
    for m in months.values():
        m["profit"] = round(m["income"] - m["expenses"], 2)
        m["margin"] = round(m["profit"] / m["income"] * 100, 1) if m["income"] > 0 else 0
    return months


@router.get("/revenue-growth")
def revenue_growth(year: int = Query(default=2026), db: Session = Depends(get_db)):
    months = _monthly_totals(db, year)
    sorted_m = sorted(months.values(), key=lambda x: x["month"])
    result = []
    for i, m in enumerate(sorted_m):
        prev = sorted_m[i - 1]["income"] if i > 0 else 0
        growth = round((m["income"] - prev) / prev * 100, 1) if prev > 0 else 0
        result.append({**m, "growth_rate": growth})
    total_income = sum(m["income"] for m in sorted_m)
    total_expenses = sum(m["expenses"] for m in sorted_m)
    return {
        "year": year, "months": result,
        "ytd_income": round(total_income, 2), "ytd_expenses": round(total_expenses, 2),
        "ytd_profit": round(total_income - total_expenses, 2),
        "avg_monthly_income": round(total_income / len(sorted_m), 2) if sorted_m else 0,
    }


@router.get("/margins")
def margins(year: int = Query(default=2026), db: Session = Depends(get_db)):
    months = _monthly_totals(db, year)
    sorted_m = sorted(months.values(), key=lambda x: x["month"])
    total_income = sum(m["income"] for m in sorted_m)
    total_expenses = sum(m["expenses"] for m in sorted_m)
    return {
        "year": year, "gross_margin": round((total_income - total_expenses) / total_income * 100, 1) if total_income > 0 else 0,
        "months": [{"month": m["month"], "margin": m["margin"]} for m in sorted_m],
    }


@router.get("/break-even")
def break_even(year: int = Query(default=2026), db: Session = Depends(get_db)):
    months = _monthly_totals(db, year)
    sorted_m = sorted(months.values(), key=lambda x: x["month"])
    cumulative, running, be_month = [], 0, None
    for m in sorted_m:
        running += m["profit"]
        cumulative.append({"month": m["month"], "cumulative_profit": round(running, 2)})
        if running > 0 and be_month is None:
            be_month = m["month"]
    return {"year": year, "break_even_month": be_month, "cumulative": cumulative}


@router.get("/runway")
def runway(db: Session = Depends(get_db)):
    months = _monthly_totals(db, datetime.now().year)
    sorted_m = sorted(months.values(), key=lambda x: x["month"])
    if not sorted_m:
        return {"avg_monthly_burn": 0, "runway_months": None, "cash_balance": 0}
    n = len(sorted_m)
    avg_exp = round(sum(m["expenses"] for m in sorted_m) / n, 2)
    all_inc = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(Transaction.type == "income").scalar()
    all_exp = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(Transaction.type == "expense").scalar()
    cash = round(all_inc - all_exp, 2)
    return {"avg_monthly_burn": avg_exp, "runway_months": round(cash / avg_exp, 1) if avg_exp > 0 and cash > 0 else None, "cash_balance": cash}


@router.get("/yoy")
def year_over_year(year1: int = Query(default=2025), year2: int = Query(default=2026), db: Session = Depends(get_db)):
    m1, m2 = _monthly_totals(db, year1), _monthly_totals(db, year2)
    comparison = []
    for month in range(1, 13):
        d1 = m1.get(month, {"income": 0, "expenses": 0})
        d2 = m2.get(month, {"income": 0, "expenses": 0})
        comparison.append({"month": month, f"{year1}_income": d1["income"], f"{year2}_income": d2["income"],
                           f"{year1}_expenses": d1.get("expenses", 0), f"{year2}_expenses": d2.get("expenses", 0)})
    t1 = sum(m1.get(m, {}).get("income", 0) for m in range(1, 13))
    t2 = sum(m2.get(m, {}).get("income", 0) for m in range(1, 13))
    return {"year1": year1, "year2": year2, "months": comparison,
            "income_growth_pct": round((t2 - t1) / t1 * 100, 1) if t1 > 0 else 0}
