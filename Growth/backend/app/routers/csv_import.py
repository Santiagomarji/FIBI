import csv
import io
import re
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
import chardet
from app.database import get_db
from app.models import Transaction, ImportBatch, CategorizationRule, Category

router = APIRouter(prefix="/api/import", tags=["import"])

DATE_FORMATS = ["%m/%d/%Y", "%Y-%m-%d", "%m-%d-%Y", "%d/%m/%Y", "%m/%d/%y", "%Y/%m/%d", "%d-%m-%Y"]

BANK_HEADERS = {"date", "description", "amount", "debit", "credit", "balance", "memo", "check"}
POS_HEADERS = {"item", "qty", "quantity", "price", "total", "tax", "sku", "product"}
EXPENSE_HEADERS = {"vendor", "category", "expense", "receipt"}


def _detect_type(headers: list[str]) -> str:
    lower = {h.lower().strip() for h in headers}
    if lower & POS_HEADERS:
        return "pos_sales"
    if lower & EXPENSE_HEADERS:
        return "expense_report"
    return "bank_statement"


def _parse_date(val: str) -> Optional[datetime]:
    val = val.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(val, fmt)
        except ValueError:
            continue
    return None


def _parse_amount(val: str) -> Optional[float]:
    if not val or not val.strip():
        return None
    val = val.strip().replace("$", "").replace(",", "")
    if val.startswith("(") and val.endswith(")"):
        val = "-" + val[1:-1]
    try:
        return float(val)
    except ValueError:
        return None


def _auto_categorize(description: str, rules: list) -> Optional[int]:
    desc_upper = description.upper()
    for rule in sorted(rules, key=lambda r: r.priority, reverse=True):
        patterns = rule.pattern.split("|")
        if any(p.strip() in desc_upper for p in patterns):
            return rule.category_id
    return None


def _read_file(file: UploadFile) -> tuple[list[str], list[list[str]]]:
    raw = file.file.read()
    if file.filename and file.filename.endswith((".xlsx", ".xls")):
        from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(raw), read_only=True)
        ws = wb.active
        rows = [[str(c.value) if c.value is not None else "" for c in row] for row in ws.iter_rows()]
        wb.close()
        if not rows:
            return [], []
        return rows[0], rows[1:]
    detected = chardet.detect(raw)
    encoding = detected.get("encoding", "utf-8") or "utf-8"
    text = raw.decode(encoding, errors="replace").strip()
    if not text:
        return [], []
    try:
        dialect = csv.Sniffer().sniff(text[:2048], delimiters=",\t;|")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(io.StringIO(text), dialect)
    all_rows = list(reader)
    if not all_rows:
        return [], []
    return all_rows[0], all_rows[1:]


class ColumnMapping(BaseModel):
    date_col: int
    description_col: int
    amount_col: Optional[int] = None
    debit_col: Optional[int] = None
    credit_col: Optional[int] = None
    category_col: Optional[int] = None
    type_default: str = "expense"


class ProcessRequest(BaseModel):
    filename: str
    mapping: ColumnMapping
    rows: list[list[str]]
    overrides: dict[int, dict] = {}  # row_index -> {category_id, type, skip}


@router.post("/upload")
async def upload_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename:
        raise HTTPException(400, "No filename")
    headers, rows = _read_file(file)
    if not headers:
        raise HTTPException(400, "Empty file")
    if len(rows) > 50000:
        raise HTTPException(400, "File too large — max 50,000 rows")
    file_type = _detect_type(headers)
    lower_headers = [h.lower().strip() for h in headers]

    # Auto-map columns
    mapping = {"date_col": 0, "description_col": 1, "amount_col": None, "debit_col": None, "credit_col": None}
    for i, h in enumerate(lower_headers):
        if h in ("date", "trans date", "transaction date", "posted date"):
            mapping["date_col"] = i
        elif h in ("description", "memo", "name", "payee", "transaction"):
            mapping["description_col"] = i
        elif h in ("amount", "total"):
            mapping["amount_col"] = i
        elif h in ("debit", "withdrawal", "debit amount"):
            mapping["debit_col"] = i
        elif h in ("credit", "deposit", "credit amount"):
            mapping["credit_col"] = i

    # Auto-categorize preview rows
    rules = db.query(CategorizationRule).filter(CategorizationRule.is_active).all()
    categories = {c.id: c.name for c in db.query(Category).all()}
    preview = []
    for i, row in enumerate(rows[:50]):
        desc = row[mapping["description_col"]] if mapping["description_col"] < len(row) else ""
        cat_id = _auto_categorize(desc, rules)
        preview.append({
            "index": i, "row": row,
            "suggested_category_id": cat_id,
            "suggested_category_name": categories.get(cat_id, ""),
        })

    return {
        "filename": file.filename, "file_type": file_type,
        "headers": headers, "row_count": len(rows),
        "suggested_mapping": mapping, "preview": preview,
        "rows": rows,
    }


@router.post("/process")
def process_import(req: ProcessRequest, db: Session = Depends(get_db)):
    rules = db.query(CategorizationRule).filter(CategorizationRule.is_active).all()
    batch = ImportBatch(filename=req.filename, file_type="csv", row_count=0, status="processing")
    db.add(batch)
    db.flush()

    existing = db.query(Transaction.date, Transaction.amount, Transaction.description).all()
    existing_keys = set()
    for t in existing:
        existing_keys.add((t.date.strftime("%Y-%m-%d") if t.date else "", round(t.amount, 2), t.description.strip().lower()))

    imported, skipped, duplicates = 0, 0, 0
    m = req.mapping
    for i, row in enumerate(req.rows):
        override = req.overrides.get(i, {})
        if override.get("skip"):
            skipped += 1
            continue
        if m.date_col >= len(row) or m.description_col >= len(row):
            skipped += 1
            continue
        dt = _parse_date(row[m.date_col])
        if not dt:
            skipped += 1
            continue
        desc = row[m.description_col].strip()
        if not desc:
            skipped += 1
            continue

        # Parse amount
        amount = None
        txn_type = m.type_default
        if m.amount_col is not None and m.amount_col < len(row):
            amount = _parse_amount(row[m.amount_col])
            if amount and amount < 0:
                amount = abs(amount)
                txn_type = "expense"
            elif amount and amount > 0:
                txn_type = "income"
        elif m.debit_col is not None and m.credit_col is not None:
            debit = _parse_amount(row[m.debit_col]) if m.debit_col < len(row) else None
            credit = _parse_amount(row[m.credit_col]) if m.credit_col < len(row) else None
            if debit and debit > 0:
                amount = debit
                txn_type = "expense"
            elif credit and credit > 0:
                amount = credit
                txn_type = "income"
        if not amount:
            skipped += 1
            continue

        # Duplicate check
        key = (dt.strftime("%Y-%m-%d"), round(amount, 2), desc.strip().lower())
        if key in existing_keys:
            duplicates += 1
            continue
        existing_keys.add(key)

        cat_id = override.get("category_id") or _auto_categorize(desc, rules)
        txn_type = override.get("type", txn_type)

        txn = Transaction(
            date=dt, description=desc, amount=round(amount, 2),
            type=txn_type, category_id=cat_id, import_batch_id=batch.id,
        )
        db.add(txn)
        imported += 1

    batch.row_count = imported
    batch.status = "completed"
    db.commit()
    return {"batch_id": batch.id, "imported": imported, "skipped": skipped, "duplicates": duplicates}


@router.get("/history")
def import_history(db: Session = Depends(get_db)):
    batches = db.query(ImportBatch).order_by(ImportBatch.imported_at.desc()).all()
    return [{"id": b.id, "filename": b.filename, "file_type": b.file_type, "row_count": b.row_count, "imported_at": b.imported_at.isoformat() if b.imported_at else None, "status": b.status} for b in batches]


@router.post("/undo/{batch_id}")
def undo_import(batch_id: int, db: Session = Depends(get_db)):
    batch = db.get(ImportBatch, batch_id)
    if not batch:
        raise HTTPException(404, "Batch not found")
    count = db.query(Transaction).filter(Transaction.import_batch_id == batch_id).delete()
    batch.status = "undone"
    db.commit()
    return {"deleted": count}
