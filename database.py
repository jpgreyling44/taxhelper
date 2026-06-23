"""Database models for Full Accounting System (Business & Personal)."""
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Text, Date
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime, date

DATABASE_URL = "sqlite:///./tax_helper.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ─── Settings / Profile ──────────────────────────────────

class Setting(Base):
    __tablename__ = "settings"
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True)
    value = Column(String(500))
    updated_at = Column(DateTime, default=datetime.utcnow)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, index=True)
    email = Column(String(300), unique=True, nullable=True)
    password_hash = Column(String(500))
    is_admin = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)


class Profile(Base):
    __tablename__ = "profile"
    id = Column(Integer, primary_key=True, index=True)
    mode = Column(String(20), default="business")  # business or personal

    # Business fields
    business_name = Column(String(300), nullable=True)
    business_type = Column(String(100), nullable=True)  # sole_proprietor, llc, corporation, partnership
    tax_id = Column(String(100), nullable=True)  # EIN or SSN
    industry = Column(String(200), nullable=True)
    website = Column(String(300), nullable=True)

    # Personal fields
    full_name = Column(String(300), nullable=True)
    occupation = Column(String(200), nullable=True)

    # Shared fields
    email = Column(String(300), nullable=True)
    phone = Column(String(100), nullable=True)
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    zip_code = Column(String(20), nullable=True)
    country = Column(String(100), nullable=True)

    logo_path = Column(String(500), nullable=True)
    is_setup_complete = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


# ─── Chart of Accounts ───────────────────────────────────

ACCOUNT_TYPES = {
    "asset": "Asset",
    "liability": "Liability",
    "equity": "Equity",
    "income": "Income",
    "expense": "Expense",
}

class Account(Base):
    __tablename__ = "accounts"
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True)  # e.g. 1000, 2000
    name = Column(String(200))
    account_type = Column(String(50))  # asset, liability, equity, income, expense
    subtype = Column(String(100), nullable=True)  # current_asset, fixed_asset, etc.
    mode = Column(String(20), default="business")  # business or personal
    is_active = Column(Boolean, default=True)
    parent_id = Column(Integer, nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# ─── Journal / General Ledger ────────────────────────────

class JournalEntry(Base):
    """Double-entry journal entry header."""
    __tablename__ = "journal_entries"
    id = Column(Integer, primary_key=True, index=True)
    entry_number = Column(String(50), unique=True)
    date = Column(Date)
    description = Column(String(500))
    entry_type = Column(String(50))  # invoice, payment, receipt, transfer, adjustment
    mode = Column(String(20), default="business")
    reference = Column(String(200), nullable=True)  # link to invoice, document, etc.
    period_month = Column(Integer)
    period_year = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)


class JournalLine(Base):
    """Individual line in a journal entry (debit/credit)."""
    __tablename__ = "journal_lines"
    id = Column(Integer, primary_key=True, index=True)
    entry_id = Column(Integer, index=True)
    account_id = Column(Integer, index=True)
    description = Column(String(500), nullable=True)
    debit = Column(Float, default=0.0)
    credit = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)


# ─── Budgets ─────────────────────────────────────────────

class Budget(Base):
    __tablename__ = "budgets"
    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, index=True)
    mode = Column(String(20), default="business")
    period_year = Column(Integer)
    period_month = Column(Integer, nullable=True)  # null = yearly budget
    amount = Column(Float)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# ─── Savings Goals (Personal) ────────────────────────────

class SavingsGoal(Base):
    __tablename__ = "savings_goals"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200))
    target_amount = Column(Float)
    current_amount = Column(Float, default=0.0)
    target_date = Column(Date, nullable=True)
    account_id = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# ─── Net Worth Snapshot (Personal) ───────────────────────

class NetWorth(Base):
    __tablename__ = "net_worth"
    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date)
    total_assets = Column(Float, default=0.0)
    total_liabilities = Column(Float, default=0.0)
    net_worth = Column(Float, default=0.0)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# ─── Old Models (keeping for backward compat) ────────────

class Expense(Base):
    __tablename__ = "expenses"
    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, default=date.today)
    category = Column(String(100))
    description = Column(String(500))
    amount = Column(Float)
    is_deductible = Column(Boolean, default=True)
    receipt_path = Column(String(500), nullable=True)
    notes = Column(Text, nullable=True)
    document_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Invoice(Base):
    __tablename__ = "invoices"
    id = Column(Integer, primary_key=True, index=True)
    invoice_number = Column(String(50), unique=True)
    client_name = Column(String(200))
    client_email = Column(String(200), nullable=True)
    client_address = Column(Text, nullable=True)
    issue_date = Column(Date, default=date.today)
    due_date = Column(Date)
    items = Column(Text)
    subtotal = Column(Float)
    tax_rate = Column(Float, default=0.0)
    tax_amount = Column(Float, default=0.0)
    total = Column(Float)
    currency = Column(String(10), default="USD")
    status = Column(String(20), default="draft")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class TaxRecord(Base):
    __tablename__ = "tax_records"
    id = Column(Integer, primary_key=True, index=True)
    year = Column(Integer)
    total_revenue = Column(Float, default=0.0)
    total_expenses = Column(Float, default=0.0)
    taxable_income = Column(Float, default=0.0)
    estimated_tax = Column(Float, default=0.0)
    tax_paid = Column(Float, default=0.0)
    tax_due = Column(Float, default=0.0)
    filing_status = Column(String(20), default="not_started")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Deadline(Base):
    __tablename__ = "deadlines"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200))
    due_date = Column(Date)
    description = Column(Text, nullable=True)
    completed = Column(Boolean, default=False)
    year = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)


class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(300))
    original_name = Column(String(300))
    file_type = Column(String(50))
    doc_category = Column(String(50))
    file_size = Column(Integer)
    status = Column(String(20), default="uploaded")
    date_from = Column(Date, nullable=True)
    date_to = Column(Date, nullable=True)
    total_credits = Column(Float, default=0.0)
    total_debits = Column(Float, default=0.0)
    transaction_count = Column(Integer, default=0)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, index=True)
    date = Column(Date)
    description = Column(String(500))
    amount = Column(Float)
    category = Column(String(100), default="Uncategorized")
    suggested_category = Column(String(100), nullable=True)
    is_deductible = Column(Boolean, default=False)
    is_revenue = Column(Boolean, default=False)
    payee = Column(String(200), nullable=True)
    reference = Column(String(200), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# ─── Helpers ─────────────────────────────────────────────

def init_db():
    """Create all tables and seed default accounts."""
    Base.metadata.create_all(bind=engine)
    seed_accounts()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_mode(db):
    """Get the current mode (business or personal)."""
    s = db.query(Setting).filter(Setting.key == "mode").first()
    return s.value if s else "business"


def set_mode(db, mode):
    s = db.query(Setting).filter(Setting.key == "mode").first()
    if s:
        s.value = mode
    else:
        db.add(Setting(key="mode", value=mode))
    db.commit()


def seed_accounts():
    """Create default Chart of Accounts if none exist."""
    db = SessionLocal()
    if db.query(Account).count() > 0:
        db.close()
        return

    accounts = [
        # Assets (1000-1999)
        ("1010", "Cash & Bank", "asset", "current_asset", "business"),
        ("1020", "Checking Account", "asset", "current_asset", "personal"),
        ("1025", "Savings Account", "asset", "current_asset", "personal"),
        ("1030", "Accounts Receivable", "asset", "current_asset", "business"),
        ("1040", "Inventory", "asset", "current_asset", "business"),
        ("1100", "Equipment & Computers", "asset", "fixed_asset", "business"),
        ("1110", "Furniture & Fixtures", "asset", "fixed_asset", "business"),
        ("1200", "Vehicles", "asset", "fixed_asset", "both"),
        ("1300", "Property / Real Estate", "asset", "fixed_asset", "personal"),
        ("1400", "Investments", "asset", "investment", "personal"),
        # Liabilities (2000-2999)
        ("2010", "Accounts Payable", "liability", "current_liability", "business"),
        ("2020", "Credit Cards", "liability", "current_liability", "both"),
        ("2030", "Loans Payable", "liability", "long_term_liability", "both"),
        ("2040", "Mortgage", "liability", "long_term_liability", "personal"),
        ("2050", "Taxes Payable", "liability", "current_liability", "business"),
        # Equity (3000-3999)
        ("3010", "Owner's Equity", "equity", "equity", "business"),
        ("3020", "Retained Earnings", "equity", "equity", "business"),
        ("3030", "Personal Net Worth", "equity", "equity", "personal"),
        # Income (4000-4999)
        ("4010", "Sales Revenue", "income", "operating_income", "business"),
        ("4020", "Service Income", "income", "operating_income", "business"),
        ("4030", "Salary / Wages", "income", "income", "personal"),
        ("4040", "Freelance / Side Income", "income", "income", "personal"),
        ("4050", "Investment Income", "income", "other_income", "both"),
        ("4100", "Interest Income", "income", "other_income", "both"),
        # Expenses (5000-5999)
        ("5010", "Office Supplies", "expense", "operating_expense", "business"),
        ("5020", "Software & Subscriptions", "expense", "operating_expense", "both"),
        ("5030", "Travel", "expense", "operating_expense", "business"),
        ("5040", "Meals & Entertainment", "expense", "operating_expense", "both"),
        ("5050", "Rent & Utilities", "expense", "operating_expense", "both"),
        ("5060", "Equipment", "expense", "operating_expense", "both"),
        ("5070", "Marketing & Advertising", "expense", "operating_expense", "business"),
        ("5080", "Professional Services", "expense", "operating_expense", "business"),
        ("5090", "Insurance", "expense", "operating_expense", "both"),
        ("5100", "Vehicle & Transportation", "expense", "operating_expense", "both"),
        ("5110", "Home Office", "expense", "operating_expense", "both"),
        ("5120", "Education & Training", "expense", "operating_expense", "both"),
        ("5130", "Bank Fees & Interest", "expense", "operating_expense", "both"),
        ("5200", "Housing", "expense", "personal_expense", "personal"),
        ("5210", "Groceries", "expense", "personal_expense", "personal"),
        ("5220", "Utilities (Personal)", "expense", "personal_expense", "personal"),
        ("5230", "Health & Medical", "expense", "personal_expense", "both"),
        ("5240", "Entertainment", "expense", "personal_expense", "personal"),
        ("5250", "Clothing", "expense", "personal_expense", "personal"),
        ("5260", "Dining Out", "expense", "personal_expense", "personal"),
        ("5270", "Personal Care", "expense", "personal_expense", "personal"),
        ("5280", "Gifts & Donations", "expense", "personal_expense", "both"),
        ("5290", "Taxes", "expense", "tax_expense", "both"),
    ]

    for code, name, atype, subtype, mode in accounts:
        db.add(Account(code=code, name=name, account_type=atype, subtype=subtype, mode=mode))
    db.commit()
    db.close()
