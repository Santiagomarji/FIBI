from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date
import os
from app.database import get_db
from app.models import Expense

router = APIRouter(prefix="/api/expenses", tags=["expenses"])
RECEIPT_DIR = "data/receipts"
os.makedirs(RECEIPT_DIR, exist_ok=True)


class ExpenseIn(BaseModel):
    date: date
    vendor: Optional[str] = Field(None, max_length=200)
    description: str = Field(min_length=1, max_length=500)
    amount: float = Field(gt=0)
    category_id: Optional[int] = None
    is_deductible: bool = True


class ExpenseOut(BaseModel):
    id: int
    date: date
    vendor: Optional[str]
    description: str
    amount: float
    category_id: Optional[int]
    category_name: Optional[str] = None
    receipt_path: Optional[str]
    is_deductible: bool
    model_config = {"from_attributes": True}


@router.get("", response_model=list[ExpenseOut])
def list_expenses(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    category_id: Optional[int] = None,
    vendor: Optional[str] = None,
    limit: int = Query(100, le=1000),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    q = db.query(Expense)
    if start_date:
        q = q.filter(Expense.date >= datetime.combine(start_date, datetime.min.time()))
    if end_date:
        q = q.filter(Expense.date <= datetime.combine(end_date, datetime.max.time()))
    if category_id:
        q = q.filter(Expense.category_id == category_id)
    if vendor:
        q = q.filter(Expense.vendor.ilike(f"%{vendor}%"))
    rows = q.order_by(Expense.date.desc()).offset(offset).limit(limit).all()
    result = []
    for e in rows:
        out = ExpenseOut.model_validate(e)
        if e.category:
            out.category_name = e.category.name
        result.append(out)
    return result


@router.post("", response_model=ExpenseOut, status_code=201)
def create_expense(data: ExpenseIn, db: Session = Depends(get_db)):
    d = data.model_dump()
    d["date"] = datetime.combine(d["date"], datetime.min.time())
    exp = Expense(**d)
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return ExpenseOut.model_validate(exp)


@router.put("/{exp_id}", response_model=ExpenseOut)
def update_expense(exp_id: int, data: ExpenseIn, db: Session = Depends(get_db)):
    exp = db.get(Expense, exp_id)
    if not exp:
        raise HTTPException(404, "Expense not found")
    for k, v in data.model_dump().items():
        if k == "date":
            v = datetime.combine(v, datetime.min.time())
        setattr(exp, k, v)
    db.commit()
    db.refresh(exp)
    return ExpenseOut.model_validate(exp)


@router.delete("/{exp_id}", status_code=204)
def delete_expense(exp_id: int, db: Session = Depends(get_db)):
    exp = db.get(Expense, exp_id)
    if not exp:
        raise HTTPException(404, "Expense not found")
    db.delete(exp)
    db.commit()


@router.post("/{exp_id}/receipt")
def upload_receipt(exp_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    exp = db.get(Expense, exp_id)
    if not exp:
        raise HTTPException(404, "Expense not found")
    safe_name = f"{exp_id}_{file.filename.replace('..', '').replace('/', '_').replace(chr(92), '_')}"
    path = os.path.join(RECEIPT_DIR, safe_name)
    with open(path, "wb") as f:
        f.write(file.file.read())
    exp.receipt_path = path
    db.commit()
    return {"path": path}
