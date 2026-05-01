from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date
from app.database import get_db
from app.models import Transaction, Category

router = APIRouter(prefix="/api/transactions", tags=["transactions"])


class TransactionIn(BaseModel):
    date: date
    description: str = Field(min_length=1, max_length=500)
    amount: float = Field(gt=0)
    type: str = Field(pattern="^(income|expense|transfer)$")
    account_id: Optional[int] = None
    category_id: Optional[int] = None
    is_reconciled: bool = False


class TransactionOut(BaseModel):
    id: int
    date: date
    description: str
    amount: float
    type: str
    account_id: Optional[int]
    category_id: Optional[int]
    category_name: Optional[str] = None
    is_reconciled: bool
    import_batch_id: Optional[int]
    model_config = {"from_attributes": True}


@router.get("", response_model=list[TransactionOut])
def list_transactions(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    category_id: Optional[int] = None,
    type: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = Query(100, le=1000),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    q = db.query(Transaction)
    if start_date:
        q = q.filter(Transaction.date >= datetime.combine(start_date, datetime.min.time()))
    if end_date:
        q = q.filter(Transaction.date <= datetime.combine(end_date, datetime.max.time()))
    if category_id:
        q = q.filter(Transaction.category_id == category_id)
    if type:
        q = q.filter(Transaction.type == type)
    if search:
        q = q.filter(Transaction.description.ilike(f"%{search}%"))
    rows = q.order_by(Transaction.date.desc()).offset(offset).limit(limit).all()
    result = []
    for t in rows:
        out = TransactionOut.model_validate(t)
        if t.category:
            out.category_name = t.category.name
        result.append(out)
    return result


@router.post("", response_model=TransactionOut, status_code=201)
def create_transaction(data: TransactionIn, db: Session = Depends(get_db)):
    d = data.model_dump()
    d["date"] = datetime.combine(d["date"], datetime.min.time())
    txn = Transaction(**d)
    db.add(txn)
    db.commit()
    db.refresh(txn)
    out = TransactionOut.model_validate(txn)
    if txn.category:
        out.category_name = txn.category.name
    return out


@router.put("/{txn_id}", response_model=TransactionOut)
def update_transaction(txn_id: int, data: TransactionIn, db: Session = Depends(get_db)):
    txn = db.get(Transaction, txn_id)
    if not txn:
        raise HTTPException(404, "Transaction not found")
    for k, v in data.model_dump().items():
        if k == "date":
            v = datetime.combine(v, datetime.min.time())
        setattr(txn, k, v)
    db.commit()
    db.refresh(txn)
    out = TransactionOut.model_validate(txn)
    if txn.category:
        out.category_name = txn.category.name
    return out


@router.delete("/{txn_id}", status_code=204)
def delete_transaction(txn_id: int, db: Session = Depends(get_db)):
    txn = db.get(Transaction, txn_id)
    if not txn:
        raise HTTPException(404, "Transaction not found")
    db.delete(txn)
    db.commit()


@router.get("/summary")
def transaction_summary(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Transaction)
    if start_date:
        q = q.filter(Transaction.date >= datetime.combine(start_date, datetime.min.time()))
    if end_date:
        q = q.filter(Transaction.date <= datetime.combine(end_date, datetime.max.time()))
    income = q.filter(Transaction.type == "income").with_entities(func.coalesce(func.sum(Transaction.amount), 0)).scalar()
    expenses = q.filter(Transaction.type == "expense").with_entities(func.coalesce(func.sum(Transaction.amount), 0)).scalar()
    return {"income": round(income, 2), "expenses": round(expenses, 2), "net_profit": round(income - expenses, 2)}


@router.get("/monthly-trend")
def monthly_trend(months: int = 12, db: Session = Depends(get_db)):
    rows = (
        db.query(
            extract("year", Transaction.date).label("year"),
            extract("month", Transaction.date).label("month"),
            Transaction.type,
            func.sum(Transaction.amount).label("total"),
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
