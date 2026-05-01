from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
from app.database import get_db
from app.models import RecurringTransaction, Transaction

router = APIRouter(prefix="/api/recurring", tags=["recurring"])

FREQ_DELTA = {
    "weekly": lambda d: d + timedelta(weeks=1),
    "monthly": lambda d: d + relativedelta(months=1),
    "quarterly": lambda d: d + relativedelta(months=3),
    "yearly": lambda d: d + relativedelta(years=1),
}


class RecurringIn(BaseModel):
    description: str = Field(min_length=1, max_length=500)
    amount: float = Field(gt=0)
    type: str = Field(pattern="^(income|expense)$")
    category_id: Optional[int] = None
    frequency: str = Field(pattern="^(weekly|monthly|quarterly|yearly)$")
    start_date: date
    end_date: Optional[date] = None


@router.get("")
def list_recurring(db: Session = Depends(get_db)):
    rows = db.query(RecurringTransaction).filter(RecurringTransaction.is_active).all()
    return [{"id": r.id, "description": r.description, "amount": r.amount, "type": r.type,
             "category_id": r.category_id, "frequency": r.frequency,
             "start_date": r.start_date.date().isoformat() if isinstance(r.start_date, datetime) else str(r.start_date),
             "next_due": r.next_due.date().isoformat() if isinstance(r.next_due, datetime) else str(r.next_due),
             "is_active": r.is_active} for r in rows]


@router.post("", status_code=201)
def create_recurring(data: RecurringIn, db: Session = Depends(get_db)):
    rec = RecurringTransaction(
        description=data.description, amount=data.amount, type=data.type,
        category_id=data.category_id, frequency=data.frequency,
        start_date=datetime.combine(data.start_date, datetime.min.time()),
        end_date=datetime.combine(data.end_date, datetime.min.time()) if data.end_date else None,
        next_due=datetime.combine(data.start_date, datetime.min.time()),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "description": rec.description, "next_due": rec.next_due.date().isoformat()}


@router.delete("/{rec_id}", status_code=204)
def delete_recurring(rec_id: int, db: Session = Depends(get_db)):
    rec = db.get(RecurringTransaction, rec_id)
    if not rec:
        raise HTTPException(404, "Not found")
    rec.is_active = False
    db.commit()


@router.post("/generate")
def generate_due(db: Session = Depends(get_db)):
    """Generate transactions for all recurring items that are due up to today"""
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    recs = db.query(RecurringTransaction).filter(RecurringTransaction.is_active, RecurringTransaction.next_due <= today).all()
    created = 0
    for rec in recs:
        if rec.end_date and rec.next_due > rec.end_date:
            rec.is_active = False
            continue
        txn = Transaction(date=rec.next_due, description=rec.description, amount=rec.amount,
                          type=rec.type, category_id=rec.category_id)
        db.add(txn)
        advance = FREQ_DELTA.get(rec.frequency)
        if advance:
            rec.next_due = advance(rec.next_due)
        created += 1
    db.commit()
    return {"generated": created}
