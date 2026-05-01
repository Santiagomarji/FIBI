from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from datetime import datetime
from app.database import get_db
from app.models import Transaction, Category, TaxRule, Expense

router = APIRouter(prefix="/api/tax", tags=["tax"])


def _get_year_range(year: int):
    return datetime(year, 1, 1), datetime(year, 12, 31, 23, 59, 59)


def _get_tax_rules(db: Session, year: int) -> dict:
    rules = db.query(TaxRule).filter(TaxRule.year == year).all()
    result = {}
    for r in rules:
        result[r.rule_type] = result.get(r.rule_type, {})
        result[r.rule_type][r.name] = r.value
    return result


def _calc_income_tax(taxable_income: float, brackets: list[dict]) -> float:
    tax = 0
    for b in brackets:
        if taxable_income <= 0:
            break
        span = min(taxable_income, b["max"] - b["min"])
        tax += span * b["rate"]
        taxable_income -= span
    return round(tax, 2)


@router.get("/schedule-c")
def schedule_c(year: int = Query(default=2026), db: Session = Depends(get_db)):
    start, end = _get_year_range(year)
    rows = (
        db.query(Category.schedule_c_line, Category.name, func.sum(Transaction.amount))
        .join(Category, Transaction.category_id == Category.id)
        .filter(Transaction.date >= start, Transaction.date <= end)
        .group_by(Category.schedule_c_line, Category.name)
        .all()
    )
    income_lines, expense_lines = [], []
    for line, name, amount in rows:
        entry = {"line": line or "Other", "category": name, "amount": round(amount, 2)}
        cat = db.query(Category).filter(Category.name == name).first()
        if cat and cat.type == "income":
            income_lines.append(entry)
        else:
            expense_lines.append(entry)
    total_income = sum(i["amount"] for i in income_lines)
    total_expenses = sum(e["amount"] for e in expense_lines)
    return {
        "year": year, "income_lines": income_lines, "expense_lines": expense_lines,
        "gross_income": round(total_income, 2), "total_expenses": round(total_expenses, 2),
        "net_profit": round(total_income - total_expenses, 2),
    }


@router.get("/quarterly-estimate")
def quarterly_estimate(year: int = Query(default=2026), quarter: int = Query(default=1, ge=1, le=4), db: Session = Depends(get_db)):
    start, end = _get_year_range(year)
    rules = _get_tax_rules(db, year)

    income = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
        Transaction.type == "income", Transaction.date >= start, Transaction.date <= end
    ).scalar()
    expenses = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
        Transaction.type == "expense", Transaction.date >= start, Transaction.date <= end
    ).scalar()
    net_profit = income - expenses

    # SE tax
    se_rules = rules.get("se_tax", {})
    multiplier = 0.9235
    se_rate = 0.153
    for v in se_rules.values():
        if "multiplier" in v:
            multiplier = v["multiplier"]
        if "rate" in v:
            se_rate = v["rate"]
    se_base = max(0, net_profit * multiplier)
    se_tax = se_base * se_rate

    # Income tax
    bracket_rules = rules.get("brackets", {})
    brackets_data = {}
    for v in bracket_rules.values():
        if "brackets" in v:
            brackets_data = v
            break
    std_deduction = brackets_data.get("standard_deduction", 15000)
    se_deduction = se_tax / 2
    taxable = max(0, net_profit - std_deduction - se_deduction)
    income_tax = _calc_income_tax(taxable, brackets_data.get("brackets", []))

    # QBI
    qbi_rules = rules.get("qbi", {})
    qbi_rate = 0.20
    for v in qbi_rules.values():
        if "rate" in v:
            qbi_rate = v["rate"]
    qbi_deduction = net_profit * qbi_rate

    total_annual = se_tax + income_tax
    quarterly = total_annual / 4
    due_dates = {1: f"{year}-04-15", 2: f"{year}-06-15", 3: f"{year}-09-15", 4: f"{year+1}-01-15"}

    return {
        "year": year, "quarter": quarter,
        "ytd_income": round(income, 2), "ytd_expenses": round(expenses, 2),
        "net_profit": round(net_profit, 2), "se_tax_annual": round(se_tax, 2),
        "income_tax_annual": round(income_tax, 2), "qbi_deduction": round(qbi_deduction, 2),
        "total_annual_tax": round(total_annual, 2), "quarterly_payment": round(quarterly, 2),
        "due_date": due_dates.get(quarter, ""),
    }


@router.get("/deductions")
def deductions(year: int = Query(default=2026), db: Session = Depends(get_db)):
    start, end = _get_year_range(year)
    rules = _get_tax_rules(db, year)

    # Check which deduction categories have entries
    expense_cats = (
        db.query(Category.name, func.sum(Transaction.amount))
        .join(Transaction, Transaction.category_id == Category.id)
        .filter(Transaction.date >= start, Transaction.date <= end, Transaction.type == "expense")
        .group_by(Category.name).all()
    )
    found = {name: round(amt, 2) for name, amt in expense_cats}

    common_deductions = [
        {"name": "Home Office", "found": "Home Office" in found, "amount": found.get("Home Office", 0),
         "tip": "Simplified method: $5/sqft up to 300 sqft = $1,500 max"},
        {"name": "Vehicle/Mileage", "found": "Car & Truck" in found, "amount": found.get("Car & Truck", 0),
         "tip": f"Standard mileage rate: ${rules.get('mileage', {}).get('Standard Mileage Rate', {}).get('rate', 0.70)}/mile"},
        {"name": "Health Insurance", "found": "Health Insurance" in found, "amount": found.get("Health Insurance", 0),
         "tip": "Self-employed can deduct 100% of health insurance premiums"},
        {"name": "Retirement (SEP-IRA/Solo 401k)", "found": "Pension/Profit-Sharing" in found, "amount": found.get("Pension/Profit-Sharing", 0),
         "tip": "SEP-IRA: up to 25% of net self-employment income"},
        {"name": "Internet & Phone", "found": "Utilities" in found, "amount": found.get("Utilities", 0),
         "tip": "Deduct business-use percentage of internet and phone bills"},
        {"name": "Professional Services", "found": "Legal & Professional" in found, "amount": found.get("Legal & Professional", 0),
         "tip": "Accountant, lawyer, and consultant fees are deductible"},
        {"name": "Education & Training", "found": False, "amount": 0,
         "tip": "Courses, books, and conferences related to your business"},
        {"name": "Business Insurance", "found": "Insurance" in found, "amount": found.get("Insurance", 0),
         "tip": "Liability, E&O, and business property insurance"},
    ]
    return {"year": year, "deductions": common_deductions, "total_found": sum(d["amount"] for d in common_deductions)}


@router.get("/summary")
def tax_summary(year: int = Query(default=2026), db: Session = Depends(get_db)):
    sc = schedule_c(year, db)
    qe = quarterly_estimate(year, 1, db)
    ded = deductions(year, db)
    return {
        "year": year,
        "gross_income": sc["gross_income"],
        "total_expenses": sc["total_expenses"],
        "net_profit": sc["net_profit"],
        "se_tax": qe["se_tax_annual"],
        "income_tax": qe["income_tax_annual"],
        "qbi_deduction": qe["qbi_deduction"],
        "total_tax": qe["total_annual_tax"],
        "effective_rate": round(qe["total_annual_tax"] / sc["gross_income"] * 100, 1) if sc["gross_income"] > 0 else 0,
        "quarterly_payment": qe["quarterly_payment"],
        "deductions_found": len([d for d in ded["deductions"] if d["found"]]),
        "deductions_missing": len([d for d in ded["deductions"] if not d["found"]]),
        "schedule_c": sc,
        "deductions": ded,
    }
