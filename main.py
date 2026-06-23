from fastapi import FastAPI, Request, Depends, Form, HTTPException, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from starlette.middleware.sessions import SessionMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date, datetime, timedelta
import json, os, calendar, csv, io, re, math, secrets, hashlib, base64
from pathlib import Path

from database import (
    init_db, get_db, get_mode, set_mode,
    Expense, Invoice, TaxRecord, Deadline, Document, Transaction,
    Account, JournalEntry, JournalLine, Budget, SavingsGoal, NetWorth, Setting,
    Profile, User,
)

app = FastAPI(title="Full Accounting System")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# ─── Currency Configuration ────────────────────────────

CURRENCIES = {
    "USD": {"symbol": "$", "name": "US Dollar"},
    "EUR": {"symbol": "€", "name": "Euro"},
    "GBP": {"symbol": "£", "name": "British Pound"},
    "JPY": {"symbol": "¥", "name": "Japanese Yen"},
    "CAD": {"symbol": "C$", "name": "Canadian Dollar"},
    "AUD": {"symbol": "A$", "name": "Australian Dollar"},
    "CHF": {"symbol": "CHF", "name": "Swiss Franc"},
    "INR": {"symbol": "₹", "name": "Indian Rupee"},
    "BRL": {"symbol": "R$", "name": "Brazilian Real"},
    "MXN": {"symbol": "MX$", "name": "Mexican Peso"},
    "CNY": {"symbol": "¥", "name": "Chinese Yuan"},
    "KRW": {"symbol": "₩", "name": "South Korean Won"},
    "ZAR": {"symbol": "R", "name": "South African Rand"},
}


def get_currency(db):
    s = db.query(Setting).filter(Setting.key == "currency").first()
    code = s.value if s else "USD"
    info = CURRENCIES.get(code, CURRENCIES["USD"])
    return code, info["symbol"]


def set_currency(db, code):
    if code not in CURRENCIES:
        return
    s = db.query(Setting).filter(Setting.key == "currency").first()
    if s:
        s.value = code
    else:
        db.add(Setting(key="currency", value=code))
    db.commit()


# Custom Jinja2 filter for currency formatting
def currency_filter(value, symbol="$"):
    return f"{symbol}{value:,.2f}"


templates.env.filters["currency"] = currency_filter

TAX_RATES = {"sole_proprietor": 0.153, "llc": 0.21, "individual": 0.30}
DEFAULT_DEADLINES = [
    {"title": "Q1 Estimated Tax Payment Due", "month": 4, "day": 15},
    {"title": "Q2 Estimated Tax Payment Due", "month": 6, "day": 15},
    {"title": "Q3 Estimated Tax Payment Due", "month": 9, "day": 15},
    {"title": "Q4 Estimated Tax Payment Due", "month": 1, "day": 15},
    {"title": "Federal Tax Return Deadline", "month": 4, "day": 15},
    {"title": "Extension Deadline (if filed)", "month": 10, "day": 15},
]

CATEGORY_RULES = [
    (r'(?i)(deposit|payroll|direct.?deposit|salary|wage|payment.?received|client.?payment|stripe|paypal|square|invoice)', 'Service Income', True, True),
    (r'(?i)(interest|dividend)', 'Interest Income', True, True),
    (r'(?i)(office.?depot|staples|office.?max|paper|printer|ink|toner)', 'Office Supplies', True, False),
    (r'(?i)(adobe|microsoft.?365|google.?workspace|zoom|slack|notion|todoist|asana|clickup|shopify|wix|godaddy|aws|digital.?ocean|heroku|netlify|vercel|github|quick.?books|xero)', 'Software & Subscriptions', True, False),
    (r'(?i)(uber|lyft|taxi|flight|airline|airbnb|hotel|motel|lodging|rental.?car|hertz|avis|enterprise|parking|toll|gas|fuel|mileage)', 'Travel', True, False),
    (r'(?i)(restaurant|dinner|lunch|breakfast|cafe|coffee|starbucks|dunkin|meal|food|grubhub|doordash|ubereats|postmate)', 'Meals & Entertainment', True, False),
    (r'(?i)(rent|lease|utility|electric|power|gas.?bill|water|internet|phone|tmobile|verizon|att|sprint|comcast|xfinity)', 'Rent & Utilities', True, False),
    (r'(?i)(apple|best.?buy|dell|lenovo|hp|computer|laptop|monitor|keyboard|mouse|desk|chair|furniture|equipment)', 'Equipment', True, False),
    (r'(?i)(facebook|google.?ads|instagram|linkedin|tiktok|twitter|x\.com|adwords|advertise|marketing|seo|mailchimp|convertkit)', 'Marketing & Advertising', True, False),
    (r'(?i)(lawyer|attorney|accountant|consultant|contractor|freelancer|upwork|fiverr|legal|notary)', 'Professional Services', True, False),
    (r'(?i)(insurance|health.?plan|dental|vision|life.?insurance|liability)', 'Insurance', True, False),
    (r'(?i)(repair|tire|oil.?change|maintenance|mechanic|auto.?shop|car.?wash|registration|dmv)', 'Vehicle & Transportation', True, False),
    (r'(?i)(homedepot|lowes|home.?depot|paint|tool|hardware|repair|maintenance|cleaning)', 'Home Office', True, False),
    (r'(?i)(udemy|coursera|skillshare|masterclass|pluralsight|udacity|college|university|tuition|course|training|workshop|book|amazon.*book|kindle|audible)', 'Education & Training', True, False),
    (r'(?i)(service.?fee|monthly.?fee|atm.?fee|overdraft|bank.?fee|transfer.?fee|wire.?fee)', 'Bank Fees & Interest', False, False),
    (r'(?i)(walmart|target|costco|whole.?foods|kroger|safeway|publix|aldi|trader.?joe)', 'Groceries', False, False),
    (r'(?i)(netflix|hulu|disney\+|spotify|hbo|paramount|peacock|youtube.?premium|apple.?music)', 'Entertainment', False, False),
    (r'(?i)(doctor|dentist|hospital|pharmacy|cvs|walgreens|optician|therapy|copay|prescription)', 'Health & Medical', True, False),
    (r'(?i)(transfer|payment|zelle|venmo|cash.?app|withdrawal)', 'Transfers', False, False),
]

# ─── Auth Helpers ───────────────────────────────────────

def get_current_user(request: Request, db: Session = Depends(get_db)):
    """Get the logged-in user from session, or None."""
    user_id = request.session.get("user_id")
    if user_id:
        return db.query(User).filter(User.id == user_id, User.is_active == True).first()
    return None


def hash_password(password: str) -> str:
    """Hash a password using PBKDF2-SHA256 with a random salt."""
    salt = os.urandom(32)
    key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100000)
    return base64.b64encode(salt + key).decode()


def verify_password(password: str, stored: str) -> bool:
    """Verify a password against a stored hash."""
    try:
        data = base64.b64decode(stored.encode())
        salt, key = data[:32], data[32:]
        new_key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100000)
        return key == new_key
    except Exception:
        return False


def login_required(request: Request, db: Session = Depends(get_db)):
    """Redirect to login if not authenticated."""
    user = get_current_user(request, db)
    if not user:
        raise HTTPException(status_code=303, detail="Login required")
    return user


# Auth middleware — redirect to login for all protected routes
import re as _re
PUBLIC_PATHS = {"/login", "/register", "/static", "/sw.js", "/manifest.json", "/favicon.ico", "/apple-touch-icon.png"}


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if any(path.startswith(p) for p in PUBLIC_PATHS):
            return await call_next(request)
        
        user_id = request.session.get("user_id")
        if not user_id:
            return RedirectResponse(url="/login", status_code=303)
        
        db = next(get_db())
        user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
        db.close()
        if not user:
            request.session.clear()
            return RedirectResponse(url="/login", status_code=303)
        
        return await call_next(request)


app.add_middleware(AuthMiddleware)

# Session middleware must be added after auth so it's outermost
app.add_middleware(SessionMiddleware, secret_key=secrets.token_urlsafe(32))


# ─── Auth Routes ────────────────────────────────────────

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if user:
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse("login.html", {"request": request})


@app.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.username == username, User.is_active == True).first()
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse("login.html", {
            "request": request,
            "error": "Invalid username or password",
        })
    request.session["user_id"] = user.id
    user.last_login = datetime.utcnow()
    db.commit()
    return RedirectResponse(url="/", status_code=303)


@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if user:
        return RedirectResponse(url="/", status_code=303)
    user_count = db.query(func.count(User.id)).scalar() or 0
    return templates.TemplateResponse("register.html", {
        "request": request,
        "is_first": user_count == 0,
    })


@app.post("/register")
def register(
    request: Request,
    username: str = Form(...),
    email: str = Form(""),
    password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db),
):
    if password != confirm_password:
        return templates.TemplateResponse("register.html", {
            "request": request,
            "error": "Passwords do not match",
        })
    if len(password) < 6:
        return templates.TemplateResponse("register.html", {
            "request": request,
            "error": "Password must be at least 6 characters",
        })
    existing = db.query(User).filter(User.username == username).first()
    if existing:
        return templates.TemplateResponse("register.html", {
            "request": request,
            "error": "Username already taken",
        })
    if email:
        existing_email = db.query(User).filter(User.email == email).first()
        if existing_email:
            return templates.TemplateResponse("register.html", {
                "request": request,
                "error": "Email already registered",
            })

    user_count = db.query(func.count(User.id)).scalar() or 0
    user = User(
        username=username,
        email=email or None,
        password_hash=hash_password(password),
        is_admin=(user_count == 0),
    )
    db.add(user)
    db.commit()
    request.session["user_id"] = user.id
    return RedirectResponse(url="/profile", status_code=303)


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)


# ─── Accounting Helpers ────────────────────────────────

def get_account_balance(db, account_id, period_year=None, period_month=None):
    """Get the net balance (debits - credits) for an account."""
    from sqlalchemy import select, func as sa_func
    stmt = select(sa_func.sum(JournalLine.debit - JournalLine.credit))\
        .select_from(JournalLine)\
        .join(JournalEntry, JournalLine.entry_id == JournalEntry.id)\
        .where(JournalLine.account_id == account_id)
    if period_year:
        stmt = stmt.where(JournalEntry.period_year == period_year)
    if period_month:
        stmt = stmt.where(JournalEntry.period_month == period_month)
    result = db.execute(stmt).scalar()
    return result or 0.0


def get_account_balance_date(db, account_id, as_of_date):
    """Get balance for an account up to a specific date."""
    from sqlalchemy import select, func as sa_func
    stmt = select(sa_func.sum(JournalLine.debit - JournalLine.credit))\
        .select_from(JournalLine)\
        .join(JournalEntry, JournalLine.entry_id == JournalEntry.id)\
        .where(JournalLine.account_id == account_id)\
        .where(JournalEntry.date <= as_of_date)
    result = db.execute(stmt).scalar()
    return result or 0.0


def make_journal_entry(db, date_val, description, lines, entry_type="adjustment", reference=None, mode=None):
    """Create a double-entry journal entry with automatic balancing.
    lines: list of (account_code, debit, credit, description_override) tuples
    """
    if mode is None:
        mode = get_mode(db)

    # Verify balance
    total_debit = sum(l[1] for l in lines)
    total_credit = sum(l[2] for l in lines)
    if abs(total_debit - total_credit) > 0.01:
        raise ValueError(f"Journal entry doesn't balance: ${total_debit:.2f} != ${total_credit:.2f}")

    count = db.query(JournalEntry).count() + 1
    entry_num = f"JE-{date_val.year}-{count:04d}"

    entry = JournalEntry(
        entry_number=entry_num, date=date_val, description=description,
        entry_type=entry_type, reference=reference, mode=mode,
        period_month=date_val.month, period_year=date_val.year,
    )
    db.add(entry)
    db.flush()

    for code, debit, credit, desc_override in lines:
        acct = db.query(Account).filter(Account.code == code).first()
        if not acct:
            raise HTTPException(400, f"Account code {code} not found")
        db.add(JournalLine(
            entry_id=entry.id, account_id=acct.id,
            description=desc_override or description,
            debit=debit, credit=credit,
        ))
    db.commit()
    return entry


def guess_category(description):
    for pattern, cat, deductible, revenue in CATEGORY_RULES:
        if re.search(pattern, description):
            return cat, deductible, revenue
    return "Uncategorized", False, False


def parse_csv_bank_statement(filepath, doc_id, db):
    transactions = []
    total_credits = total_debits = 0
    date_min = date_max = None
    with open(filepath, 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        headers = next(reader, None)
        if not headers:
            return 0, 0, 0, None, None
        h = [x.strip().lower() for x in headers]
        date_idx = next((i for i,v in enumerate(h) if 'date' in v), None)
        desc_idx = next((i for i,v in enumerate(h) if any(k in v for k in ['desc','merch','memo','narrative','payee','detail','transact','name'])), None)
        amount_idx = next((i for i,v in enumerate(h) if v=='amount' or v=='value' or v=='sum' or v=='total'), None)
        debit_idx = next((i for i,v in enumerate(h) if 'debit' in v or 'withdrawal' in v or 'paid' in v or 'out' in v), None)
        credit_idx = next((i for i,v in enumerate(h) if 'credit' in v or 'deposit' in v or 'received' in v or 'in' in v), None)
        for row in reader:
            if not row or len(row) < 2: continue
            txn_date = None
            if date_idx is not None and date_idx < len(row):
                try:
                    parts = row[date_idx].strip().split('/')
                    if len(parts)==3:
                        m,d,y = int(parts[0]),int(parts[1]),int(parts[2])
                        y = y+2000 if y<100 else y
                        txn_date = date(y,m,d)
                except: pass
            desc = row[desc_idx].strip() if desc_idx is not None and desc_idx < len(row) else ""
            amount = 0.0
            if amount_idx is not None and amount_idx < len(row):
                try: amount = float(row[amount_idx].strip().replace('$','').replace(',',''))
                except: pass
            elif debit_idx is not None and credit_idx is not None:
                try:
                    d = float(row[debit_idx].strip().replace('$','').replace(',','').replace('(','-').replace(')','')) if debit_idx < len(row) and row[debit_idx].strip() else 0
                    c = float(row[credit_idx].strip().replace('$','').replace(',','')) if credit_idx < len(row) and row[credit_idx].strip() else 0
                    amount = c - abs(d)
                except: pass
            if amount == 0 and txn_date is None: continue
            is_revenue = amount > 0
            cat, deductible, sug_rev = guess_category(desc)
            if txn_date:
                if date_min is None or txn_date < date_min: date_min = txn_date
                if date_max is None or txn_date > date_max: date_max = txn_date
            if is_revenue: total_credits += abs(amount)
            else: total_debits += abs(amount)
            t = Transaction(document_id=doc_id, date=txn_date or date.today(),
                description=desc or "Unknown", amount=round(amount,2),
                category=cat if cat!="Uncategorized" else ("Income" if is_revenue else "Expense"),
                suggested_category=cat, is_deductible=deductible and not is_revenue,
                is_revenue=is_revenue or sug_rev, payee=desc.split('-')[0].strip() if '-' in desc else (desc or ''))
            db.add(t); transactions.append(t)
    db.commit()
    return len(transactions), round(total_credits,2), round(total_debits,2), date_min, date_max


# ─── Startup ───────────────────────────────────────────

@app.on_event("startup")
def startup():
    init_db()
    seed_deadlines()

def seed_deadlines():
    db = next(get_db())
    if db.query(Deadline).filter(Deadline.year == date.today().year).first():
        db.close(); return
    for dl in DEFAULT_DEADLINES:
        y = date.today().year
        due = date(y+1 if dl["month"]==1 else y, dl["month"], dl["day"])
        db.add(Deadline(title=dl["title"], due_date=due, year=y))
    db.commit(); db.close()


# ─── PWA Routes ───────────────────────────────────────

@app.get("/sw.js")
def sw(): return FileResponse("static/sw.js", media_type="application/javascript")
@app.get("/manifest.json")
def mf(): return FileResponse("static/manifest.json", media_type="application/manifest+json")
@app.get("/favicon.ico")
def fi(): return FileResponse("static/favicon.ico", media_type="image/x-icon")


# ─── Context Processor ────────────────────────────────

def common_context(request: Request, db: Session):
    """Shared context for all templates."""
    mode = get_mode(db)
    currency_code, currency_symbol = get_currency(db)
    accounts = db.query(Account).filter(Account.mode.in_([mode, "both"])).order_by(Account.code).all()
    profile = db.query(Profile).filter(Profile.mode == mode).first()
    profile_name = None
    if profile:
        profile_name = profile.business_name or profile.full_name or None
    # Get current user from session
    current_user = None
    user_id = request.session.get("user_id")
    if user_id:
        current_user = db.query(User).filter(User.id == user_id).first()
    return {
        "mode": mode,
        "accounts": accounts,
        "year": date.today().year,
        "today": date.today(),
        "now": datetime.now(),
        "currency_code": currency_code,
        "currency_symbol": currency_symbol,
        "currencies": CURRENCIES,
        "profile": profile,
        "profile_name": profile_name,
        "profile_incomplete": not profile or not profile.is_setup_complete,
        "current_user": current_user,
    }


# ─── DASHBOARD ────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    ctx = common_context(request, db)
    mode = ctx["mode"]
    year = date.today().year

    # Income & expenses from journal for current period
    income_accts = db.query(Account).filter(Account.account_type == "income", Account.mode.in_([mode,"both"])).all()
    expense_accts = db.query(Account).filter(Account.account_type == "expense", Account.mode.in_([mode,"both"])).all()
    total_income = sum(get_account_balance(db, a.id, year) for a in income_accts)
    total_expenses = sum(get_account_balance(db, a.id, year) for a in expense_accts)

    # Recent transactions
    recent_txns = db.query(JournalEntry).filter(
        JournalEntry.mode == mode
    ).order_by(JournalEntry.date.desc()).limit(10).all()

    # Upcoming deadlines
    deadlines = db.query(Deadline).filter(
        Deadline.year == year
    ).order_by(Deadline.due_date).all()
    upcoming = [d for d in deadlines if not d.completed and d.due_date >= date.today()]
    upcoming.sort(key=lambda x: x.due_date)

    # Documents count
    doc_count = db.query(Document).count()
    txn_count = db.query(Transaction).count()

    # Savings goals (personal mode)
    savings_goals = []
    if mode == "personal":
        savings_goals = db.query(SavingsGoal).all()

    return templates.TemplateResponse("index.html", {
        "request": request, **ctx,
        "total_income": total_income, "total_expenses": total_expenses,
        "net_income": total_income - total_expenses,
        "recent_txns": recent_txns,
        "upcoming_deadlines": upcoming[:5],
        "doc_count": doc_count, "txn_count": txn_count,
        "savings_goals": savings_goals,
    })


# ═════════════════════════════════════════════════════
#  ACCOUNTS (Chart of Accounts)
# ═════════════════════════════════════════════════════

@app.get("/accounts", response_class=HTMLResponse)
def accounts_page(request: Request, db: Session = Depends(get_db)):
    ctx = common_context(request, db)
    mode = ctx["mode"]
    accts = db.query(Account).filter(Account.mode.in_([mode,"both"])).order_by(Account.code).all()

    # Get balances for each account
    account_data = []
    for a in accts:
        bal = get_account_balance(db, a.id)
        account_data.append({**{k: getattr(a, k) for k in ('id','code','name','account_type','subtype','description')}, "balance": bal})

    return templates.TemplateResponse("accounts.html", {
        "request": request, **ctx, "account_data": account_data,
        "account_types": ["asset","liability","equity","income","expense"],
    })


@app.post("/accounts/add")
def add_account(
    code: str = Form(...), name: str = Form(...),
    account_type: str = Form(...), subtype: str = Form(""),
    description: str = Form(""), db: Session = Depends(get_db),
):
    mode = get_mode(db)
    existing = db.query(Account).filter(Account.code == code).first()
    if existing:
        raise HTTPException(400, f"Account code {code} already exists")
    db.add(Account(code=code, name=name, account_type=account_type, subtype=subtype or None, description=description or None, mode=mode))
    db.commit()
    return RedirectResponse(url="/accounts", status_code=303)


@app.post("/accounts/edit/{acct_id}")
def edit_account(
    acct_id: int, name: str = Form(...), subtype: str = Form(""),
    description: str = Form(""), is_active: bool = Form(True),
    db: Session = Depends(get_db),
):
    a = db.query(Account).filter(Account.id == acct_id).first()
    if not a: raise HTTPException(404)
    a.name = name; a.subtype = subtype or None; a.description = description or None; a.is_active = is_active
    db.commit()
    return RedirectResponse(url="/accounts", status_code=303)


@app.post("/accounts/delete/{acct_id}")
def delete_account(acct_id: int, db: Session = Depends(get_db)):
    a = db.query(Account).filter(Account.id == acct_id).first()
    if a:
        # Check if any journal lines use this account
        in_use = db.query(JournalLine).filter(JournalLine.account_id == acct_id).first()
        if in_use:
            a.is_active = False  # Deactivate instead of delete
        else:
            db.delete(a)
        db.commit()
    return RedirectResponse(url="/accounts", status_code=303)


# ═════════════════════════════════════════════════════
#  JOURNAL / GENERAL LEDGER
# ═════════════════════════════════════════════════════

@app.get("/journal", response_class=HTMLResponse)
def journal_page(request: Request, db: Session = Depends(get_db), page: int = 1):
    ctx = common_context(request, db)
    mode = ctx["mode"]
    entries = db.query(JournalEntry).filter(
        JournalEntry.mode == mode
    ).order_by(JournalEntry.date.desc(), JournalEntry.id.desc()).limit(100).offset((page-1)*100).all()

    # Get lines for each entry
    entry_data = []
    for e in entries:
        lines = db.query(JournalLine, Account).join(Account, JournalLine.account_id == Account.id)\
            .filter(JournalLine.entry_id == e.id).all()
        entry_data.append((e, lines))

    total = db.query(func.count(JournalEntry.id)).filter(JournalEntry.mode == mode).scalar()
    total_pages = max(1, (total + 99) // 100)

    return templates.TemplateResponse("journal.html", {
        "request": request, **ctx, "entry_data": entry_data,
        "page": page, "total_pages": total_pages, "total_entries": total,
    })


@app.get("/journal/new", response_class=HTMLResponse)
def new_journal_page(request: Request, db: Session = Depends(get_db)):
    ctx = common_context(request, db)
    # Convert accounts to dicts for JSON serialization
    accounts_json = [{"code": a.code, "name": a.name, "id": a.id} for a in ctx["accounts"]]
    return templates.TemplateResponse("journal_form.html", {
        "request": request, **ctx, "entry": None,
        "accounts_json": accounts_json,
    })


@app.post("/journal/save")
def save_journal_entry(
    entry_id: int = Form(0), date_str: str = Form(...),
    description: str = Form(...), entry_type: str = Form("adjustment"),
    reference: str = Form(""), lines_json: str = Form(...),
    db: Session = Depends(get_db),
):
    mode = get_mode(db)
    entry_date = date.fromisoformat(date_str)
    lines = json.loads(lines_json)

    # Build debit/credit lines
    journal_lines = []
    for line in lines:
        acct_code = line["account"]
        debit = float(line.get("debit", 0))
        credit = float(line.get("credit", 0))
        journal_lines.append((acct_code, debit, credit, line.get("description", "")))

    if entry_id:
        # Update existing entry
        old_entry = db.query(JournalEntry).filter(JournalEntry.id == entry_id).first()
        if not old_entry: raise HTTPException(404)
        db.query(JournalLine).filter(JournalLine.entry_id == entry_id).delete()
        old_entry.date = entry_date
        old_entry.description = description
        old_entry.entry_type = entry_type
        old_entry.reference = reference
        old_entry.period_month = entry_date.month
        old_entry.period_year = entry_date.year
        for code, debit, credit, desc_override in journal_lines:
            acct = db.query(Account).filter(Account.code == code).first()
            if not acct: raise HTTPException(400, f"Account {code} not found")
            db.add(JournalLine(entry_id=entry_id, account_id=acct.id,
                description=desc_override or description, debit=debit, credit=credit))
        db.commit()
    else:
        make_journal_entry(db, entry_date, description, journal_lines, entry_type, reference or None, mode)

    return RedirectResponse(url="/journal", status_code=303)


@app.post("/journal/post-from-txns")
def post_transactions_to_journal(db: Session = Depends(get_db)):
    """Post unposted bank transactions to the general journal."""
    mode = get_mode(db)
    txns = db.query(Transaction).filter(Transaction.amount != 0).limit(50).all()

    # Map transaction categories to account codes
    cat_to_acct = {
        "Service Income": "4020", "Income": "4010", "Interest Income": "4100", "Investment Income": "4050",
        "Office Supplies": "5010", "Software & Subscriptions": "5020",
        "Travel": "5030", "Meals & Entertainment": "5040",
        "Rent & Utilities": "5050", "Equipment": "5060",
        "Marketing & Advertising": "5070", "Professional Services": "5080",
        "Insurance": "5090", "Vehicle & Transportation": "5100",
        "Home Office": "5110", "Education & Training": "5120",
        "Bank Fees & Interest": "5130", "Groceries": "5210",
        "Entertainment": "5240", "Health & Medical": "5230",
        "Transfers": "1010",
    }

    from datetime import date as dt_date
    count = 0
    for txn in txns:
        # Check if already posted
        existing = db.query(JournalEntry).filter(
            JournalEntry.reference == f"TXN-{txn.id}",
            JournalEntry.mode == mode,
        ).first()
        if existing:
            continue

        acct_code = cat_to_acct.get(txn.category, "5010" if txn.amount < 0 else "4020")

        if txn.amount > 0:  # Income
            make_journal_entry(db, txn.date, txn.description,
                [("1010", txn.amount, 0, txn.description),
                 (acct_code, 0, txn.amount, txn.description)],
                "receipt", f"TXN-{txn.id}", mode)
        else:  # Expense
            amt = abs(txn.amount)
            make_journal_entry(db, txn.date, txn.description,
                [(acct_code, amt, 0, txn.description),
                 ("1010", 0, amt, txn.description)],
                "payment", f"TXN-{txn.id}", mode)
        count += 1

    return RedirectResponse(url="/journal", status_code=303)


# ═════════════════════════════════════════════════════
#  FINANCIAL REPORTS
# ═════════════════════════════════════════════════════

@app.get("/reports", response_class=HTMLResponse)
def reports_page(request: Request, db: Session = Depends(get_db), report: str = "pl", period: str = "year"):
    ctx = common_context(request, db)
    mode = ctx["mode"]
    year = date.today().year
    month = date.today().month

    # Determine date range
    if period == "month":
        from_date = date(year, month, 1)
        last_day = calendar.monthrange(year, month)[1]
        to_date = date(year, month, last_day)
    elif period == "quarter":
        q = (month - 1) // 3
        from_date = date(year, q*3 + 1, 1)
        to_date = date(year, q*3 + 3, calendar.monthrange(year, q*3 + 3)[1])
    elif period == "ytd":
        from_date = date(year, 1, 1)
        to_date = date.today()
    else:  # year
        from_date = date(year, 1, 1)
        to_date = date(year, 12, 31)

    # Get accounts by type
    if mode == "personal":
        asset_accts = db.query(Account).filter(Account.account_type == "asset", Account.mode.in_(["personal","both"])).order_by(Account.code).all()
        liability_accts = db.query(Account).filter(Account.account_type == "liability", Account.mode.in_(["personal","both"])).order_by(Account.code).all()
        equity_accts = db.query(Account).filter(Account.account_type == "equity", Account.mode.in_(["personal","both"])).order_by(Account.code).all()
    else:
        asset_accts = db.query(Account).filter(Account.account_type == "asset", Account.mode.in_(["business","both"])).order_by(Account.code).all()
        liability_accts = db.query(Account).filter(Account.account_type == "liability", Account.mode.in_(["business","both"])).order_by(Account.code).all()
        equity_accts = db.query(Account).filter(Account.account_type == "equity", Account.mode.in_(["business","both"])).order_by(Account.code).all()

    income_accts = db.query(Account).filter(Account.account_type == "income", Account.mode.in_([mode,"both"])).order_by(Account.code).all()
    expense_accts = db.query(Account).filter(Account.account_type == "expense", Account.mode.in_([mode,"both"])).order_by(Account.code).all()

    # Get period-filtered balances for P&L
    income_data = []
    for a in income_accts:
        bal = get_account_balance(db, a.id, year)
        if period == "month":
            bal = get_account_balance(db, a.id, year, month)
        elif period == "quarter":
            # sum of 3 months
            q_start = (month-1)//3*3+1
            bal = sum(get_account_balance(db, a.id, year, q_start+i) for i in range(3))
        income_data.append({**{k: getattr(a, k) for k in ('id','code','name')}, "balance": bal})

    expense_data = []
    for a in expense_accts:
        bal = get_account_balance(db, a.id, year)
        if period == "month":
            bal = get_account_balance(db, a.id, year, month)
        elif period == "quarter":
            q_start = (month-1)//3*3+1
            bal = sum(get_account_balance(db, a.id, year, q_start+i) for i in range(3))
        expense_data.append({**{k: getattr(a, k) for k in ('id','code','name')}, "balance": bal})

    total_income = sum(d["balance"] for d in income_data)
    total_expenses = sum(d["balance"] for d in expense_data)

    # Balance sheet (as of today — cumulative balances)
    asset_data = []
    for a in asset_accts:
        bal = get_account_balance_date(db, a.id, date.today())
        asset_data.append({**{k: getattr(a, k) for k in ('id','code','name','subtype')}, "balance": bal})

    liability_data = []
    for a in liability_accts:
        bal = get_account_balance_date(db, a.id, date.today())
        liability_data.append({**{k: getattr(a, k) for k in ('id','code','name','subtype')}, "balance": bal})

    equity_data = []
    for a in equity_accts:
        bal = get_account_balance_date(db, a.id, date.today())
        equity_data.append({**{k: getattr(a, k) for k in ('id','code','name','subtype')}, "balance": bal})

    total_assets = sum(d["balance"] for d in asset_data)
    total_liabilities = sum(d["balance"] for d in liability_data)
    total_equity = sum(d["balance"] for d in equity_data)

    # Net worth (personal) = Assets - Liabilities
    net_worth_calc = total_assets - total_liabilities

    # Cash flow summary
    # Simple: income - expenses = net cash, grouped by month
    months = list(range(1, month+1))
    cash_flow = []
    for m in months:
        m_income = sum(get_account_balance(db, a.id, year, m) for a in income_accts)
        m_expenses = sum(get_account_balance(db, a.id, year, m) for a in expense_accts)
        cash_flow.append({"month": m, "income": m_income, "expenses": m_expenses, "net": m_income - m_expenses})

    return templates.TemplateResponse("reports.html", {
        "request": request, **ctx,
        "report": report, "period": period,
        "from_date": from_date, "to_date": to_date,
        # P&L
        "income_data": income_data, "expense_data": expense_data,
        "total_income": total_income, "total_expenses": total_expenses,
        "net_profit": total_income - total_expenses,
        # Balance Sheet
        "asset_data": asset_data, "liability_data": liability_data, "equity_data": equity_data,
        "total_assets": total_assets, "total_liabilities": total_liabilities, "total_equity": total_equity,
        "net_worth_calc": net_worth_calc,
        # Cash Flow
        "cash_flow": cash_flow,
    })


# ═════════════════════════════════════════════════════
#  BUDGETS
# ═════════════════════════════════════════════════════

@app.get("/budgets", response_class=HTMLResponse)
def budgets_page(request: Request, db: Session = Depends(get_db), period: str = "month"):
    ctx = common_context(request, db)
    mode = ctx["mode"]
    year = date.today().year
    month = date.today().month

    expense_accts = db.query(Account).filter(
        Account.account_type == "expense", Account.mode.in_([mode, "both"])
    ).order_by(Account.code).all()

    budget_data = []
    for a in expense_accts:
        budget = db.query(Budget).filter(
            Budget.account_id == a.id, Budget.period_year == year,
            Budget.mode == mode, Budget.period_month == (month if period == "month" else None)
        ).first()

        actual = get_account_balance(db, a.id, year)
        if period == "month":
            actual = get_account_balance(db, a.id, year, month)

        budget_data.append({
            "account": a, "budget": budget,
            "actual": abs(actual),
            "remaining": (budget.amount - abs(actual)) if budget else 0,
        })

    return templates.TemplateResponse("budgets.html", {
        "request": request, **ctx, "budget_data": budget_data,
        "period": period, "cur_month": month,
    })


@app.post("/budgets/save")
def save_budget(
    account_id: int = Form(...), amount: float = Form(...),
    period_month: int = Form(0), notes: str = Form(""),
    db: Session = Depends(get_db),
):
    mode = get_mode(db)
    year = date.today().year
    pm = period_month if period_month > 0 else None

    existing = db.query(Budget).filter(
        Budget.account_id == account_id, Budget.period_year == year,
        Budget.period_month == pm, Budget.mode == mode
    ).first()

    if existing:
        existing.amount = amount
        existing.notes = notes
    else:
        db.add(Budget(account_id=account_id, mode=mode, period_year=year,
            period_month=pm, amount=amount, notes=notes or None))
    db.commit()
    return RedirectResponse(url="/budgets", status_code=303)


# ═════════════════════════════════════════════════════
#  SAVINGS GOALS (Personal)
# ═════════════════════════════════════════════════════

@app.post("/savings/add")
def add_savings_goal(
    name: str = Form(...), target_amount: float = Form(...),
    target_date: str = Form(""), notes: str = Form(""),
    db: Session = Depends(get_db),
):
    td = date.fromisoformat(target_date) if target_date else None
    db.add(SavingsGoal(name=name, target_amount=target_amount, target_date=td, notes=notes or None))
    db.commit()
    return RedirectResponse(url="/", status_code=303)


@app.post("/savings/contribute/{goal_id}")
def contribute_savings(goal_id: int, amount: float = Form(...), db: Session = Depends(get_db)):
    g = db.query(SavingsGoal).filter(SavingsGoal.id == goal_id).first()
    if g:
        g.current_amount += amount
        db.commit()
    return RedirectResponse(url="/", status_code=303)


@app.post("/savings/delete/{goal_id}")
def delete_savings(goal_id: int, db: Session = Depends(get_db)):
    g = db.query(SavingsGoal).filter(SavingsGoal.id == goal_id).first()
    if g: db.delete(g); db.commit()
    return RedirectResponse(url="/", status_code=303)


# ═════════════════════════════════════════════════════
#  SETTINGS / MODE SWITCH
# ═════════════════════════════════════════════════════

@app.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request, db: Session = Depends(get_db)):
    ctx = common_context(request, db)
    return templates.TemplateResponse("settings.html", {"request": request, **ctx})


@app.post("/settings/mode")
def switch_mode(new_mode: str = Form(...), db: Session = Depends(get_db)):
    if new_mode in ("business", "personal"):
        set_mode(db, new_mode)
    return RedirectResponse(url="/", status_code=303)


@app.post("/settings/currency")
def switch_currency(new_currency: str = Form(...), db: Session = Depends(get_db)):
    if new_currency in CURRENCIES:
        set_currency(db, new_currency)
    return RedirectResponse(url="/settings", status_code=303)


# ═════════════════════════════════════════════════════
#  PROFILE / SETUP
# ═════════════════════════════════════════════════════

@app.get("/profile", response_class=HTMLResponse)
def profile_page(request: Request, db: Session = Depends(get_db)):
    ctx = common_context(request, db)
    return templates.TemplateResponse("profile.html", {"request": request, **ctx})


@app.post("/profile/save")
def save_profile(
    business_name: str = Form(""), full_name: str = Form(""),
    business_type: str = Form(""), tax_id: str = Form(""),
    industry: str = Form(""), website: str = Form(""),
    occupation: str = Form(""),
    email: str = Form(""), phone: str = Form(""),
    address: str = Form(""), city: str = Form(""),
    state: str = Form(""), zip_code: str = Form(""),
    country: str = Form(""),
    db: Session = Depends(get_db),
):
    mode = get_mode(db)
    profile = db.query(Profile).filter(Profile.mode == mode).first()
    if not profile:
        profile = Profile(mode=mode)
        db.add(profile)

    if mode == "business":
        profile.business_name = business_name or None
        profile.business_type = business_type or None
        profile.tax_id = tax_id or None
        profile.industry = industry or None
        profile.website = website or None
    else:
        profile.full_name = full_name or None
        profile.occupation = occupation or None

    profile.email = email or None
    profile.phone = phone or None
    profile.address = address or None
    profile.city = city or None
    profile.state = state or None
    profile.zip_code = zip_code or None
    profile.country = country or None
    profile.is_setup_complete = True
    profile.updated_at = datetime.utcnow()
    db.commit()
    return RedirectResponse(url="/settings", status_code=303)


# ═════════════════════════════════════════════════════
#  DOCUMENTS
# ═════════════════════════════════════════════════════

@app.get("/documents", response_class=HTMLResponse)
def documents_page(request: Request, db: Session = Depends(get_db)):
    ctx = common_context(request, db)
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    return templates.TemplateResponse("documents.html", {
        "request": request, **ctx, "documents": docs,
    })

DOC_CATEGORIES = [("bank_statement","🏦 Bank Statement"),("receipt","🧾 Receipt"),("invoice_pdf","📄 Invoice"),("tax_form","📋 Tax Form"),("other","📁 Other")]

@app.post("/documents/upload")
async def upload_document(
    request: Request, file: UploadFile = File(...),
    doc_category: str = Form("other"), db: Session = Depends(get_db),
):
    if not file.filename: raise HTTPException(400, "No file")
    ext = file.filename.rsplit('.',1)[-1].lower() if '.' in file.filename else ''
    file_type = ext if ext in ('csv','pdf','png','jpg','jpeg','gif') else 'other'
    safe_name = f"{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
    fp = UPLOAD_DIR / safe_name
    fp.write_bytes(await file.read())
    doc = Document(filename=safe_name, original_name=file.filename, file_type=file_type,
        doc_category=doc_category, file_size=fp.stat().st_size)
    db.add(doc); db.commit(); db.refresh(doc)
    if file_type == 'csv':
        c, cr, db_val, dm, dx = parse_csv_bank_statement(str(fp), doc.id, db)
        doc.status = "parsed"; doc.transaction_count = c; doc.total_credits = cr
        doc.total_debits = db_val; doc.date_from = dm; doc.date_to = dx
    else:
        doc.status = "uploaded"
    db.commit()
    return RedirectResponse(url="/documents", status_code=303)

@app.post("/documents/parse/{doc_id}")
def parse_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc: raise HTTPException(404)
    if doc.file_type != 'csv':
        doc.status = "parsed"; db.commit()
        return RedirectResponse(url="/documents", status_code=303)
    fp = UPLOAD_DIR / doc.filename
    if not fp.exists(): raise HTTPException(404)
    c, cr, db_val, dm, dx = parse_csv_bank_statement(str(fp), doc.id, db)
    doc.status = "parsed"; doc.transaction_count = c; doc.total_credits = cr
    doc.total_debits = db_val; doc.date_from = dm; doc.date_to = dx
    db.commit()
    return RedirectResponse(url="/documents", status_code=303)

@app.post("/documents/delete/{doc_id}")
def delete_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if doc:
        p = UPLOAD_DIR / doc.filename
        if p.exists(): p.unlink()
        db.query(Transaction).filter(Transaction.document_id == doc_id).delete()
        db.delete(doc); db.commit()
    return RedirectResponse(url="/documents", status_code=303)

@app.get("/transactions", response_class=HTMLResponse)
def transactions_page(request: Request, db: Session = Depends(get_db), category: str = "", q: str = ""):
    ctx = common_context(request, db)
    query = db.query(Transaction).order_by(Transaction.date.desc())
    if category and category != "all": query = query.filter(Transaction.category == category)
    if q: query = query.filter(Transaction.description.ilike(f"%{q}%"))
    txns = query.limit(500).all()
    cats = [r[0] for r in db.query(Transaction.category).distinct().order_by(Transaction.category).all()]
    total_income = sum(abs(t.amount) for t in txns if t.amount > 0)
    total_expenses = sum(abs(t.amount) for t in txns if t.amount < 0)
    return templates.TemplateResponse("transactions.html", {
        "request": request, **ctx, "transactions": txns, "categories": cats,
        "active_category": category, "search_query": q,
        "total_income": total_income, "total_expenses": total_expenses,
    })

@app.post("/transactions/categorize/{txn_id}")
def recategorize(txn_id: int, category: str = Form(...), is_deductible: bool = Form(True), db: Session = Depends(get_db)):
    t = db.query(Transaction).filter(Transaction.id == txn_id).first()
    if t: t.category = category; t.is_deductible = is_deductible; t.suggested_category = category; db.commit()
    return RedirectResponse(url="/transactions", status_code=303)


# ═════════════════════════════════════════════════════
#  TAX CALCULATOR
# ═════════════════════════════════════════════════════

@app.get("/calculator", response_class=HTMLResponse)
def calculator_page(request: Request, db: Session = Depends(get_db)):
    ctx = common_context(request, db)
    year = date.today().year
    tax_rec = db.query(TaxRecord).filter(TaxRecord.year == year).first()
    income_accts = db.query(Account).filter(Account.account_type == "income").all()
    expense_accts = db.query(Account).filter(Account.account_type == "expense").all()
    auto_revenue = sum(get_account_balance(db, a.id, year) for a in income_accts)
    auto_expenses = sum(get_account_balance(db, a.id, year) for a in expense_accts)
    return templates.TemplateResponse("calculator.html", {
        "request": request, **ctx, "tax_record": tax_rec, "tax_rates": TAX_RATES,
        "auto_revenue": auto_revenue, "auto_expenses": auto_expenses,
    })

@app.post("/calculator/estimate")
def calc_tax(request: Request, revenue: float = Form(...), expenses: float = Form(0), business_type: str = Form("individual"), db: Session = Depends(get_db)):
    taxable = max(0, revenue - expenses)
    rate = TAX_RATES.get(business_type, 0.30)
    estimated = round(taxable * rate, 2)
    ctx = common_context(request, db)
    return templates.TemplateResponse("calculator.html", {
        "request": request, **ctx, "result": {"revenue": revenue, "expenses": expenses,
            "taxable": taxable, "rate": rate*100, "estimated": estimated},
        "tax_rates": TAX_RATES, "auto_revenue": revenue, "auto_expenses": expenses,
    })

@app.post("/calculator/save")
def save_tax(year: int = Form(...), total_revenue: float = Form(0), total_expenses: float = Form(0),
    taxable_income: float = Form(0), estimated_tax: float = Form(0), tax_paid: float = Form(0),
    db: Session = Depends(get_db)):
    rec = db.query(TaxRecord).filter(TaxRecord.year == year).first()
    if rec:
        rec.total_revenue = total_revenue; rec.total_expenses = total_expenses
        rec.taxable_income = taxable_income; rec.estimated_tax = estimated_tax
        rec.tax_paid = tax_paid; rec.tax_due = max(0, estimated_tax - tax_paid)
    else:
        db.add(TaxRecord(year=year, total_revenue=total_revenue, total_expenses=total_expenses,
            taxable_income=taxable_income, estimated_tax=estimated_tax, tax_paid=tax_paid,
            tax_due=max(0, estimated_tax - tax_paid)))
    db.commit()
    return RedirectResponse(url="/calculator", status_code=303)


# ═════════════════════════════════════════════════════
#  EXPENSES
# ═════════════════════════════════════════════════════

EXPENSE_CATS = ["Office Supplies","Software & Subscriptions","Travel","Meals & Entertainment","Rent & Utilities","Equipment","Marketing & Ads","Professional Services","Insurance","Vehicle","Home Office","Education","Bank Fees","Groceries","Housing","Health & Medical","Entertainment","Other"]

@app.get("/expenses", response_class=HTMLResponse)
def expenses_page(request: Request, db: Session = Depends(get_db)):
    ctx = common_context(request, db)
    year = date.today().year
    all_exp = db.query(Expense).filter(Expense.date >= date(year,1,1)).order_by(Expense.date.desc()).all()
    cats = {}
    for e in all_exp: cats[e.category] = cats.get(e.category,0) + e.amount
    total = sum(e.amount for e in all_exp)
    deductible = sum(e.amount for e in all_exp if e.is_deductible)
    return templates.TemplateResponse("expenses.html", {
        "request": request, **ctx, "expenses": all_exp, "categories": EXPENSE_CATS,
        "cat_totals": dict(sorted(cats.items(), key=lambda x:-x[1])), "total": total, "deductible": deductible,
    })

@app.post("/expenses/add")
def add_expense(date_str: str = Form(...), category: str = Form(...), description: str = Form(...),
    amount: float = Form(...), is_deductible: bool = Form(True), notes: str = Form(""), db: Session = Depends(get_db)):
    try: d = date.fromisoformat(date_str)
    except: d = date.today()
    db.add(Expense(date=d, category=category, description=description, amount=amount,
        is_deductible=is_deductible, notes=notes)); db.commit()
    # Also post to journal
    try:
        mode = get_mode(db)
        cat_to_acct = {"Office Supplies":"5010","Software & Subscriptions":"5020","Travel":"5030",
            "Meals & Entertainment":"5040","Rent & Utilities":"5050","Equipment":"5060",
            "Marketing & Ads":"5070","Professional Services":"5080","Insurance":"5090",
            "Vehicle":"5100","Home Office":"5110","Education":"5120","Bank Fees":"5130"}
        acct_code = cat_to_acct.get(category, "5010")
        make_journal_entry(db, d, description, [(acct_code, amount, 0, description), ("1010", 0, amount, description)],
            "payment", mode=mode)
    except: pass
    return RedirectResponse(url="/expenses", status_code=303)

@app.post("/expenses/delete/{eid}")
def delete_expense(eid: int, db: Session = Depends(get_db)):
    e = db.query(Expense).filter(Expense.id == eid).first()
    if e: db.delete(e); db.commit()
    return RedirectResponse(url="/expenses", status_code=303)


# ═════════════════════════════════════════════════════
#  INVOICES
# ═════════════════════════════════════════════════════

@app.get("/invoices", response_class=HTMLResponse)
def invoices_page(request: Request, db: Session = Depends(get_db)):
    ctx = common_context(request, db)
    invs = db.query(Invoice).order_by(Invoice.created_at.desc()).all()
    return templates.TemplateResponse("invoices.html", {"request": request, **ctx, "invoices": invs})

@app.get("/invoices/new", response_class=HTMLResponse)
def new_inv(request: Request, db: Session = Depends(get_db)):
    ctx = common_context(request, db)
    return templates.TemplateResponse("invoice_form.html", {"request": request, **ctx, "invoice": None, "items_json": "[]"})

@app.get("/invoices/edit/{iid}")
def edit_inv(iid: int, request: Request, db: Session = Depends(get_db)):
    ctx = common_context(request, db)
    inv = db.query(Invoice).filter(Invoice.id == iid).first()
    if not inv: raise HTTPException(404)
    items = json.loads(inv.items) if inv.items else []
    return templates.TemplateResponse("invoice_form.html", {"request": request, **ctx, "invoice": inv, "items_json": json.dumps(items)})

@app.post("/invoices/save")
def save_invoice(invoice_id: int = Form(0), client_name: str = Form(...), client_email: str = Form(""),
    client_address: str = Form(""), issue_date: str = Form(...), due_date: str = Form(...),
    items_json: str = Form(...), tax_rate: float = Form(0), currency: str = Form("USD"),
    status: str = Form("draft"), notes: str = Form(""), db: Session = Depends(get_db)):
    items = json.loads(items_json)
    subtotal = sum(item.get("qty",1)*item.get("price",0) for item in items)
    tax_amount = round(subtotal*tax_rate/100,2)
    total = round(subtotal+tax_amount,2)
    if invoice_id:
        inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
        if not inv: raise HTTPException(404)
        inv.client_name = client_name; inv.client_email = client_email; inv.client_address = client_address
        inv.issue_date = date.fromisoformat(issue_date); inv.due_date = date.fromisoformat(due_date)
        inv.items = json.dumps(items, indent=2); inv.subtotal = subtotal; inv.tax_rate = tax_rate
        inv.tax_amount = tax_amount; inv.total = total; inv.currency = currency; inv.status = status; inv.notes = notes
    else:
        count = db.query(Invoice).count()+1
        inv = Invoice(invoice_number=f"INV-{date.today().year}-{count:04d}", client_name=client_name,
            client_email=client_email, client_address=client_address, issue_date=date.fromisoformat(issue_date),
            due_date=date.fromisoformat(due_date), items=json.dumps(items, indent=2), subtotal=subtotal,
            tax_rate=tax_rate, tax_amount=tax_amount, total=total, currency=currency, status=status, notes=notes)
        db.add(inv)
    db.commit()
    return RedirectResponse(url="/invoices", status_code=303)

@app.post("/invoices/delete/{iid}")
def delete_invoice(iid: int, db: Session = Depends(get_db)):
    i = db.query(Invoice).filter(Invoice.id == iid).first()
    if i: db.delete(i); db.commit()
    return RedirectResponse(url="/invoices", status_code=303)


# ═════════════════════════════════════════════════════
#  TAX ORGANIZER
# ═════════════════════════════════════════════════════

@app.get("/organizer", response_class=HTMLResponse)
def organizer_page(request: Request, db: Session = Depends(get_db)):
    ctx = common_context(request, db)
    year = date.today().year
    deadlines = db.query(Deadline).filter(Deadline.year == year).order_by(Deadline.due_date).all()
    docs = db.query(Document).all()
    txns = db.query(Transaction).filter(Transaction.date >= date(year,1,1)).all()
    expenses = db.query(Expense).filter(Expense.date >= date(year,1,1)).all()
    invoices = db.query(Invoice).filter(Invoice.issue_date >= date(year,1,1)).all()
    tax_rec = db.query(TaxRecord).filter(TaxRecord.year == year).first()
    income_accts = db.query(Account).filter(Account.account_type == "income").all()
    expense_accts = db.query(Account).filter(Account.account_type == "expense").all()
    total_revenue = sum(get_account_balance(db, a.id, year) for a in income_accts) + sum(i.total for i in invoices if i.status=="paid")
    total_expenses = sum(get_account_balance(db, a.id, year) for a in expense_accts) + sum(e.amount for e in expenses)

    checklist = [
        {"item":"✅ Set up Chart of Accounts","done": db.query(Account).count() > 0},
        {"item":"📤 Upload bank statements","done": any(d.doc_category=="bank_statement" for d in docs)},
        {"item":"📤 Upload receipts & records","done": any(d.doc_category=="receipt" for d in docs) or len(expenses)>0},
        {"item":"💳 Post transactions to journal","done": db.query(JournalEntry).count() > 0},
        {"item":"🏷️ Categorize all transactions","done": all(t.category!="Uncategorized" for t in txns) if txns else False},
        {"item":"📊 Review P&L report","done": total_revenue > 0 or total_expenses > 0},
        {"item":"📅 Set budgets","done": db.query(Budget).count() > 0},
        {"item":"💰 Estimated tax payments up to date","done": tax_rec and tax_rec.tax_paid > 0},
    ]

    return templates.TemplateResponse("organizer.html", {
        "request": request, **ctx, "deadlines": deadlines,
        "total_revenue": total_revenue, "total_expenses": total_expenses,
        "checklist": checklist, "tax_record": tax_rec,
        "doc_count": len(docs), "txn_count": len(txns),
    })

@app.post("/organizer/deadline/toggle/{did}")
def toggle_dl(did: int, db: Session = Depends(get_db)):
    d = db.query(Deadline).filter(Deadline.id == did).first()
    if d: d.completed = not d.completed; db.commit()
    return RedirectResponse(url="/organizer", status_code=303)

@app.post("/organizer/deadline/add")
def add_dl(title: str = Form(...), due_date: str = Form(...), description: str = Form(""), db: Session = Depends(get_db)):
    d = date.fromisoformat(due_date)
    db.add(Deadline(title=title, due_date=d, year=d.year, description=description or None))
    db.commit()
    return RedirectResponse(url="/organizer", status_code=303)

@app.post("/organizer/deadline/delete/{did}")
def delete_dl(did: int, db: Session = Depends(get_db)):
    d = db.query(Deadline).filter(Deadline.id == did).first()
    if d: db.delete(d); db.commit()
    return RedirectResponse(url="/organizer", status_code=303)


if __name__ == "__main__":
    import uvicorn
    import socket
    import webbrowser
    import threading
    import time

    # Get LAN IP
    hostname = socket.gethostname()
    lan_ip = ""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        lan_ip = s.getsockname()[0]
        s.close()
    except:
        lan_ip = "127.0.0.1"

    print("╔══════════════════════════════════════════════╗")
    print("║       📊 TAXHELPER — Accounting App         ║")
    print("╠══════════════════════════════════════════════╣")
    print(f"║  🌐 Local:    http://localhost:8010          ║")
    print(f"║  🌐 Network:  http://{lan_ip}:8010           ║")
    print("║                                              ║")
    print("║  📱 iPad/iPhone: Open Safari, go to the      ║")
    print(f"║     network address above, then tap          ║")
    print("║     Share → Add to Home Screen               ║")
    print("║                                              ║")
    print("║  Press Ctrl+C to stop                        ║")
    print("╚══════════════════════════════════════════════╝")
    print()

    # Auto-open browser after a short delay
    def open_browser():
        time.sleep(2)
        webbrowser.open(f"http://localhost:8010")

    threading.Thread(target=open_browser, daemon=True).start()

    uvicorn.run(app, host="0.0.0.0", port=8010)
