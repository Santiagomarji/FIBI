from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
from datetime import datetime, date
from app.database import get_db
from app.models import Transaction, Category

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _date_filter(q, start_date, end_date):
    if start_date:
        q = q.filter(Transaction.date >= datetime.combine(start_date, datetime.min.time()))
    if end_date:
        q = q.filter(Transaction.date <= datetime.combine(end_date, datetime.max.time()))
    return q


@router.get("/profit-loss")
def profit_loss(start_date: Optional[date] = None, end_date: Optional[date] = None, db: Session = Depends(get_db)):
    q = _date_filter(db.query(Transaction), start_date, end_date)
    income_rows = (
        q.filter(Transaction.type == "income")
        .join(Category, isouter=True)
        .with_entities(Category.name, Category.schedule_c_line, func.sum(Transaction.amount))
        .group_by(Category.name, Category.schedule_c_line)
        .all()
    )
    expense_q = _date_filter(db.query(Transaction), start_date, end_date)
    expense_rows = (
        expense_q.filter(Transaction.type == "expense")
        .join(Category, isouter=True)
        .with_entities(Category.name, Category.schedule_c_line, func.sum(Transaction.amount))
        .group_by(Category.name, Category.schedule_c_line)
        .all()
    )
    income_items = [{"category": n or "Uncategorized", "schedule_c_line": l, "amount": round(a, 2)} for n, l, a in income_rows]
    expense_items = [{"category": n or "Uncategorized", "schedule_c_line": l, "amount": round(a, 2)} for n, l, a in expense_rows]
    total_income = sum(i["amount"] for i in income_items)
    total_expenses = sum(i["amount"] for i in expense_items)
    return {
        "income": income_items, "total_income": round(total_income, 2),
        "expenses": expense_items, "total_expenses": round(total_expenses, 2),
        "net_profit": round(total_income - total_expenses, 2),
    }


@router.get("/expense-breakdown")
def expense_breakdown(start_date: Optional[date] = None, end_date: Optional[date] = None, db: Session = Depends(get_db)):
    q = _date_filter(db.query(Transaction), start_date, end_date)
    rows = (
        q.filter(Transaction.type == "expense")
        .join(Category, isouter=True)
        .with_entities(Category.name, func.sum(Transaction.amount), func.count(Transaction.id))
        .group_by(Category.name)
        .order_by(func.sum(Transaction.amount).desc())
        .all()
    )
    return [{"category": n or "Uncategorized", "amount": round(a, 2), "count": c} for n, a, c in rows]


@router.get("/income-trend")
def income_trend(months: int = Query(12, le=60), db: Session = Depends(get_db)):
    from sqlalchemy import extract
    rows = (
        db.query(
            extract("year", Transaction.date).label("year"),
            extract("month", Transaction.date).label("month"),
            Transaction.type,
            func.sum(Transaction.amount),
        )
        .group_by("year", "month", Transaction.type)
        .order_by("year", "month")
        .all()
    )
    data = {}
    for year, month, ttype, total in rows:
        key = f"{int(year)}-{int(month):02d}"
        if key not in data:
            data[key] = {"month": key, "income": 0, "expenses": 0}
        if ttype == "income":
            data[key]["income"] = round(total, 2)
        elif ttype == "expense":
            data[key]["expenses"] = round(total, 2)
    result = sorted(data.values(), key=lambda x: x["month"])
    return result[-months:]


@router.get("/cash-flow")
def cash_flow(start_date: Optional[date] = None, end_date: Optional[date] = None, db: Session = Depends(get_db)):
    q = _date_filter(db.query(Transaction), start_date, end_date)
    income = q.filter(Transaction.type == "income").with_entities(func.coalesce(func.sum(Transaction.amount), 0)).scalar()
    expenses = q.filter(Transaction.type == "expense").with_entities(func.coalesce(func.sum(Transaction.amount), 0)).scalar()
    return {"inflows": round(income, 2), "outflows": round(expenses, 2), "net_cash_flow": round(income - expenses, 2)}
