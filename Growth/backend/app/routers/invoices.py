from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date
from app.database import get_db
from app.models import Invoice, InvoiceItem

router = APIRouter(prefix="/api/invoices", tags=["invoices"])


class ItemIn(BaseModel):
    description: str = Field(min_length=1, max_length=500)
    quantity: float = Field(gt=0)
    unit_price: float = Field(ge=0)


class InvoiceIn(BaseModel):
    number: str = Field(min_length=1, max_length=50)
    customer_name: str = Field(min_length=1, max_length=200)
    customer_email: Optional[str] = None
    date: date
    due_date: Optional[date] = None
    tax_rate: float = Field(ge=0, le=100, default=0)
    notes: Optional[str] = None
    items: list[ItemIn] = []


class InvoiceOut(BaseModel):
    id: int
    number: str
    customer_name: str
    customer_email: Optional[str]
    date: date
    due_date: Optional[date]
    status: str
    subtotal: float
    tax_rate: float
    tax_amount: float
    total: float
    notes: Optional[str]
    items: list[dict] = []
    model_config = {"from_attributes": True}


def _calc(items: list[ItemIn], tax_rate: float):
    subtotal = sum(i.quantity * i.unit_price for i in items)
    tax_amount = subtotal * (tax_rate / 100)
    return round(subtotal, 2), round(tax_amount, 2), round(subtotal + tax_amount, 2)


def _to_out(inv: Invoice) -> InvoiceOut:
    return InvoiceOut(
        id=inv.id, number=inv.number, customer_name=inv.customer_name,
        customer_email=inv.customer_email, date=inv.date.date() if isinstance(inv.date, datetime) else inv.date,
        due_date=inv.due_date.date() if isinstance(inv.due_date, datetime) and inv.due_date else inv.due_date,
        status=inv.status, subtotal=inv.subtotal, tax_rate=inv.tax_rate,
        tax_amount=inv.tax_amount, total=inv.total, notes=inv.notes,
        items=[{"id": it.id, "description": it.description, "quantity": it.quantity, "unit_price": it.unit_price, "amount": it.amount} for it in inv.items],
    )


@router.get("")
def list_invoices(status: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Invoice)
    if status:
        q = q.filter(Invoice.status == status)
    return [_to_out(i) for i in q.order_by(Invoice.date.desc()).all()]


@router.post("", status_code=201)
def create_invoice(data: InvoiceIn, db: Session = Depends(get_db)):
    if db.query(Invoice).filter(Invoice.number == data.number).first():
        raise HTTPException(400, "Invoice number already exists")
    subtotal, tax_amount, total = _calc(data.items, data.tax_rate)
    inv = Invoice(
        number=data.number, customer_name=data.customer_name, customer_email=data.customer_email,
        date=datetime.combine(data.date, datetime.min.time()),
        due_date=datetime.combine(data.due_date, datetime.min.time()) if data.due_date else None,
        tax_rate=data.tax_rate, subtotal=subtotal, tax_amount=tax_amount, total=total, notes=data.notes,
    )
    for item in data.items:
        inv.items.append(InvoiceItem(description=item.description, quantity=item.quantity, unit_price=item.unit_price, amount=round(item.quantity * item.unit_price, 2)))
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return _to_out(inv)


@router.get("/{inv_id}")
def get_invoice(inv_id: int, db: Session = Depends(get_db)):
    inv = db.get(Invoice, inv_id)
    if not inv:
        raise HTTPException(404, "Invoice not found")
    return _to_out(inv)


@router.put("/{inv_id}")
def update_invoice(inv_id: int, data: InvoiceIn, db: Session = Depends(get_db)):
    inv = db.get(Invoice, inv_id)
    if not inv:
        raise HTTPException(404, "Invoice not found")
    subtotal, tax_amount, total = _calc(data.items, data.tax_rate)
    inv.number = data.number
    inv.customer_name = data.customer_name
    inv.customer_email = data.customer_email
    inv.date = datetime.combine(data.date, datetime.min.time())
    inv.due_date = datetime.combine(data.due_date, datetime.min.time()) if data.due_date else None
    inv.tax_rate = data.tax_rate
    inv.subtotal = subtotal
    inv.tax_amount = tax_amount
    inv.total = total
    inv.notes = data.notes
    inv.items.clear()
    for item in data.items:
        inv.items.append(InvoiceItem(description=item.description, quantity=item.quantity, unit_price=item.unit_price, amount=round(item.quantity * item.unit_price, 2)))
    db.commit()
    db.refresh(inv)
    return _to_out(inv)


@router.delete("/{inv_id}", status_code=204)
def delete_invoice(inv_id: int, db: Session = Depends(get_db)):
    inv = db.get(Invoice, inv_id)
    if not inv:
        raise HTTPException(404, "Invoice not found")
    db.delete(inv)
    db.commit()


@router.post("/{inv_id}/mark-paid")
def mark_paid(inv_id: int, db: Session = Depends(get_db)):
    inv = db.get(Invoice, inv_id)
    if not inv:
        raise HTTPException(404, "Invoice not found")
    inv.status = "paid"
    db.commit()
    return _to_out(inv)
