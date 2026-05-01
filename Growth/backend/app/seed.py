from sqlalchemy.orm import Session
from app.models import Category, TaxRule, CategorizationRule

SEED_CATEGORIES = [
    # Income
    {"name": "Sales/Revenue", "type": "income", "schedule_c_line": "1", "keywords": ["DEPOSIT", "PAYMENT RECEIVED", "SALE", "REVENUE"]},
    {"name": "Returns/Allowances", "type": "income", "schedule_c_line": "2", "keywords": ["RETURN", "REFUND", "ALLOWANCE"]},
    {"name": "Other Income", "type": "income", "schedule_c_line": "6", "keywords": ["INTEREST", "DIVIDEND"]},
    # Expenses
    {"name": "Advertising", "type": "expense", "schedule_c_line": "8", "keywords": ["FACEBOOK ADS", "GOOGLE ADS", "MARKETING", "ADVERT"]},
    {"name": "Car & Truck", "type": "expense", "schedule_c_line": "9", "keywords": ["SHELL", "CHEVRON", "BP", "EXXON", "GAS", "FUEL", "PARKING"]},
    {"name": "Commissions", "type": "expense", "schedule_c_line": "10", "keywords": ["COMMISSION"]},
    {"name": "Contract Labor", "type": "expense", "schedule_c_line": "11", "keywords": ["CONTRACTOR", "FREELANCE", "FIVERR", "UPWORK"]},
    {"name": "Depreciation", "type": "expense", "schedule_c_line": "13", "keywords": []},
    {"name": "Insurance", "type": "expense", "schedule_c_line": "15", "keywords": ["INSURANCE", "GEICO", "STATE FARM", "ALLSTATE"]},
    {"name": "Interest - Mortgage", "type": "expense", "schedule_c_line": "16a", "keywords": ["MORTGAGE"]},
    {"name": "Interest - Other", "type": "expense", "schedule_c_line": "16b", "keywords": ["INTEREST CHARGE", "FINANCE CHARGE"]},
    {"name": "Legal & Professional", "type": "expense", "schedule_c_line": "17", "keywords": ["ATTORNEY", "LAWYER", "ACCOUNTANT", "CPA", "LEGAL"]},
    {"name": "Office Expense", "type": "expense", "schedule_c_line": "18", "keywords": ["STAPLES", "OFFICE DEPOT", "OFFICE MAX", "PAPER", "INK", "TONER"]},
    {"name": "Pension/Profit-Sharing", "type": "expense", "schedule_c_line": "19", "keywords": ["401K", "SEP IRA", "RETIREMENT"]},
    {"name": "Rent - Vehicles", "type": "expense", "schedule_c_line": "20a", "keywords": ["CAR LEASE", "VEHICLE LEASE"]},
    {"name": "Rent - Other", "type": "expense", "schedule_c_line": "20b", "keywords": ["RENT", "LEASE PAYMENT"]},
    {"name": "Repairs & Maintenance", "type": "expense", "schedule_c_line": "21", "keywords": ["REPAIR", "MAINTENANCE", "FIX"]},
    {"name": "Supplies", "type": "expense", "schedule_c_line": "22", "keywords": ["SUPPLY", "SUPPLIES", "AMAZON", "WALMART"]},
    {"name": "Taxes & Licenses", "type": "expense", "schedule_c_line": "23", "keywords": ["LICENSE", "PERMIT", "TAX PAYMENT", "REGISTRATION"]},
    {"name": "Travel", "type": "expense", "schedule_c_line": "24a", "keywords": ["AIRLINE", "HOTEL", "AIRBNB", "FLIGHT", "TRAVEL"]},
    {"name": "Meals", "type": "expense", "schedule_c_line": "24b", "keywords": ["RESTAURANT", "MCDONALD", "STARBUCKS", "UBER EATS", "DOORDASH", "GRUBHUB"]},
    {"name": "Utilities", "type": "expense", "schedule_c_line": "25", "keywords": ["ELECTRIC", "WATER", "GAS BILL", "INTERNET", "PHONE", "COMCAST", "ATT", "VERIZON"]},
    {"name": "Wages", "type": "expense", "schedule_c_line": "26", "keywords": ["PAYROLL", "SALARY", "WAGES"]},
    {"name": "Other Expenses", "type": "expense", "schedule_c_line": "27", "keywords": []},
    {"name": "Home Office", "type": "expense", "schedule_c_line": "30", "keywords": ["HOME OFFICE"]},
    {"name": "Health Insurance", "type": "expense", "schedule_c_line": "SE", "keywords": ["HEALTH INSURANCE", "MEDICAL PREMIUM", "DENTAL PREMIUM"]},
]

SEED_TAX_RULES = [
    {"year": 2025, "rule_type": "se_tax", "name": "Self-Employment Tax Rate", "value": {"rate": 0.153, "ss_rate": 0.124, "medicare_rate": 0.029, "ss_wage_base": 168600}, "description": "SE tax: 12.4% SS (up to wage base) + 2.9% Medicare"},
    {"year": 2025, "rule_type": "se_tax", "name": "SE Tax Multiplier", "value": {"multiplier": 0.9235}, "description": "92.35% of net profit subject to SE tax"},
    {"year": 2025, "rule_type": "qbi", "name": "QBI Deduction", "value": {"rate": 0.20}, "description": "20% Qualified Business Income deduction"},
    {"year": 2025, "rule_type": "mileage", "name": "Standard Mileage Rate", "value": {"rate": 0.70}, "description": "$0.70 per mile for 2025"},
    {"year": 2025, "rule_type": "home_office", "name": "Simplified Home Office", "value": {"rate_per_sqft": 5, "max_sqft": 300}, "description": "$5/sqft, max 300 sqft = $1,500"},
    {"year": 2025, "rule_type": "brackets", "name": "Federal Tax Brackets (Single)", "value": {"brackets": [
        {"min": 0, "max": 11925, "rate": 0.10},
        {"min": 11925, "max": 48475, "rate": 0.12},
        {"min": 48475, "max": 103350, "rate": 0.22},
        {"min": 103350, "max": 197300, "rate": 0.24},
        {"min": 197300, "max": 250525, "rate": 0.32},
        {"min": 250525, "max": 626350, "rate": 0.35},
        {"min": 626350, "max": 999999999, "rate": 0.37}
    ], "standard_deduction": 15000}, "description": "2025 federal tax brackets for single filers"},
    {"year": 2026, "rule_type": "se_tax", "name": "Self-Employment Tax Rate", "value": {"rate": 0.153, "ss_rate": 0.124, "medicare_rate": 0.029, "ss_wage_base": 176100}, "description": "SE tax for 2026"},
    {"year": 2026, "rule_type": "se_tax", "name": "SE Tax Multiplier", "value": {"multiplier": 0.9235}, "description": "92.35% of net profit subject to SE tax"},
    {"year": 2026, "rule_type": "qbi", "name": "QBI Deduction", "value": {"rate": 0.20}, "description": "20% QBI deduction"},
    {"year": 2026, "rule_type": "mileage", "name": "Standard Mileage Rate", "value": {"rate": 0.70}, "description": "$0.70 per mile for 2026"},
    {"year": 2026, "rule_type": "home_office", "name": "Simplified Home Office", "value": {"rate_per_sqft": 5, "max_sqft": 300}, "description": "$5/sqft, max 300 sqft"},
    {"year": 2026, "rule_type": "brackets", "name": "Federal Tax Brackets (Single)", "value": {"brackets": [
        {"min": 0, "max": 12150, "rate": 0.10},
        {"min": 12150, "max": 49475, "rate": 0.12},
        {"min": 49475, "max": 105525, "rate": 0.22},
        {"min": 105525, "max": 201050, "rate": 0.24},
        {"min": 201050, "max": 255700, "rate": 0.32},
        {"min": 255700, "max": 639750, "rate": 0.35},
        {"min": 639750, "max": 999999999, "rate": 0.37}
    ], "standard_deduction": 15350}, "description": "2026 federal tax brackets for single filers"},
]


def seed_database(db: Session):
    if db.query(Category).count() > 0:
        return
    for cat_data in SEED_CATEGORIES:
        cat = Category(**cat_data)
        db.add(cat)
    db.flush()

    categories = {c.name: c.id for c in db.query(Category).all()}
    keyword_rules = [
        ("SHELL|CHEVRON|BP|EXXON|GAS STATION", "Car & Truck"),
        ("STAPLES|OFFICE DEPOT", "Office Expense"),
        ("STARBUCKS|MCDONALD|RESTAURANT|DOORDASH", "Meals"),
        ("HOTEL|AIRBNB|AIRLINE|FLIGHT", "Travel"),
        ("COMCAST|ATT|VERIZON|ELECTRIC|WATER", "Utilities"),
        ("FACEBOOK ADS|GOOGLE ADS", "Advertising"),
        ("UPWORK|FIVERR|FREELANCE", "Contract Labor"),
    ]
    for pattern, cat_name in keyword_rules:
        if cat_name in categories:
            db.add(CategorizationRule(pattern=pattern, category_id=categories[cat_name], priority=10, is_active=True))

    for rule_data in SEED_TAX_RULES:
        db.add(TaxRule(**rule_data))
    db.commit()
