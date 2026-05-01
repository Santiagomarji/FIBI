from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.database import Base


class Account(Base):
    __tablename__ = "accounts"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    type = Column(String(20), nullable=False)  # asset/liability/equity/revenue/expense
    parent_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    schedule_c_line = Column(String(10), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    type = Column(String(20), nullable=False)  # income/expense
    schedule_c_line = Column(String(10), nullable=True)
    keywords = Column(JSON, default=list)
    is_active = Column(Boolean, default=True)
    transactions = relationship("Transaction", back_populates="category")
    expenses = relationship("Expense", back_populates="category")


class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True)
    date = Column(DateTime, nullable=False)
    description = Column(String(500), nullable=False)
    amount = Column(Float, nullable=False)
    type = Column(String(20), nullable=False)  # income/expense/transfer
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    is_reconciled = Column(Boolean, default=False)
    import_batch_id = Column(Integer, ForeignKey("import_batches.id"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    category = relationship("Category", back_populates="transactions")


class Invoice(Base):
    __tablename__ = "invoices"
    id = Column(Integer, primary_key=True)
    number = Column(String(50), unique=True, nullable=False)
    customer_name = Column(String(200), nullable=False)
    customer_email = Column(String(200), nullable=True)
    date = Column(DateTime, nullable=False)
    due_date = Column(DateTime, nullable=True)
    status = Column(String(20), default="draft")  # draft/sent/paid/overdue
    subtotal = Column(Float, default=0)
    tax_rate = Column(Float, default=0)
    tax_amount = Column(Float, default=0)
    total = Column(Float, default=0)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    items = relationship("InvoiceItem", back_populates="invoice", cascade="all, delete-orphan")


class InvoiceItem(Base):
    __tablename__ = "invoice_items"
    id = Column(Integer, primary_key=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    description = Column(String(500), nullable=False)
    quantity = Column(Float, default=1)
    unit_price = Column(Float, nullable=False)
    amount = Column(Float, nullable=False)
    invoice = relationship("Invoice", back_populates="items")


class Expense(Base):
    __tablename__ = "expenses"
    id = Column(Integer, primary_key=True)
    date = Column(DateTime, nullable=False)
    vendor = Column(String(200), nullable=True)
    description = Column(String(500), nullable=False)
    amount = Column(Float, nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    receipt_path = Column(String(500), nullable=True)
    is_deductible = Column(Boolean, default=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    category = relationship("Category", back_populates="expenses")


class ImportBatch(Base):
    __tablename__ = "import_batches"
    id = Column(Integer, primary_key=True)
    filename = Column(String(500), nullable=False)
    file_type = Column(String(50), nullable=True)
    row_count = Column(Integer, default=0)
    imported_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    status = Column(String(20), default="completed")


class TaxRule(Base):
    __tablename__ = "tax_rules"
    id = Column(Integer, primary_key=True)
    year = Column(Integer, nullable=False)
    rule_type = Column(String(50), nullable=False)
    name = Column(String(100), nullable=False)
    value = Column(JSON, nullable=False)
    description = Column(String(500), nullable=True)


class CategorizationRule(Base):
    __tablename__ = "categorization_rules"
    id = Column(Integer, primary_key=True)
    pattern = Column(String(200), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    priority = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)



class RecurringTransaction(Base):
    __tablename__ = "recurring_transactions"
    id = Column(Integer, primary_key=True)
    description = Column(String(500), nullable=False)
    amount = Column(Float, nullable=False)
    type = Column(String(20), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    frequency = Column(String(20), nullable=False)  # monthly/weekly/quarterly/yearly
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=True)
    next_due = Column(DateTime, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class DriveFeedConfig(Base):
    __tablename__ = "drive_feed_config"
    id = Column(Integer, primary_key=True)
    folder_id = Column(String(200), nullable=False)
    folder_name = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)
    auto_import = Column(Boolean, default=False)
    default_type = Column(String(20), default="expense")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class DriveFeedLog(Base):
    __tablename__ = "drive_feed_log"
    id = Column(Integer, primary_key=True)
    feed_id = Column(Integer, ForeignKey("drive_feed_config.id"), nullable=False)
    file_id = Column(String(200), nullable=False)
    file_name = Column(String(500), nullable=False)
    status = Column(String(20), default="pending")  # pending/imported/skipped/error
    import_batch_id = Column(Integer, ForeignKey("import_batches.id"), nullable=True)
    error_message = Column(String(500), nullable=True)
    processed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
