# TaxHelper — Customer Delivery Package

## 📦 What to send

Zip the entire `D:\jparibix\tax-helper\` folder and send it. Here's exactly what's inside:

---

## 📁 FILE MANIFEST

### 🚀 Launchers (double-click to start)

| File | Platform | What it does |
|------|----------|-------------|
| `TaxHelper.bat` | 🪟 Windows | One-click: checks Python, installs deps, opens browser |
| `start.bat` | 🪟 Windows | Quick start (if already set up) |
| `mac.command` | 🍎 Mac | Double-click to launch (run `chmod +x mac.command` first) |
| `build/setup_android.sh` | 📱 Android | Run in Termux — auto-installs everything |
| `build/deploy_cloud.sh` | ☁️ Any device | Deploy to Render (free cloud) — works everywhere |

### 📘 Customer Documentation

| File | What it is |
|------|-----------|
| `USER_GUIDE.html` | Full user guide — open in any browser (covers all platforms) |
| `README.md` | Quick reference |

### ⚙️ App Core

| File/Folder | What it is |
|------------|-----------|
| `main.py` | The app server |
| `database.py` | Data models + SQLite database |
| `requirements.txt` | Python package list |
| `templates/` (19 files) | HTML templates for all pages |
| `static/` | CSS, icons, manifest, service worker |
| `static/style.css` | Dark theme UI |
| `static/sw.js` | PWA service worker (offline support) |
| `static/manifest.json` | PWA manifest (installable on mobile) |
| `static/icons/` | App icons (192px, 512px, apple-touch) |
| `uploads/` | Folder for uploaded bank statements |
| `render.yaml` | Cloud deployment config (Render) |

### 🏗️ Build Tools (for creating installers)

| File | What it builds |
|------|--------------|
| `build/build_windows_portable.bat` | Windows portable folder (no Python needed) |
| `build/build_mac.sh` | macOS .app bundle (drag to Applications) |
| `build/installer.iss` | Windows .exe installer (Inno Setup) |
| `build/setup_android.sh` | Android Termux auto-setup |
| `build/deploy_cloud.sh` | Cloud deploy guide |

### 🔐 Multi-User Auth
- Register / Login pages
- Session-based auth (PBKDF2 password hashing)
- Each user gets their own profile and data
- Logout button in navbar

### 💰 Multi-Currency (13 currencies)
USD, EUR, GBP, JPY, CAD, AUD, CHF, INR, BRL, MXN, CNY, KRW, ZAR

---

## 📋 CUSTOMER DELIVERY CHECKLIST

- [x] `TaxHelper.bat` — Windows one-click launcher
- [x] `mac.command` — macOS launcher
- [x] `USER_GUIDE.html` — Full user guide (Windows, Mac, Android, iPhone/iPad, Cloud)
- [x] `render.yaml` — Cloud deploy config (free, any device, any network)
- [x] `build/setup_android.sh` — Android auto-setup
- [x] All 19 HTML templates
- [x] PWA — installable on Android, iPhone, iPad home screen
- [x] Login/Register — password-protected, multi-user
- [x] 13 currencies
- [x] Business + Personal mode
- [x] Full accounting: Chart of Accounts, Journal, Reports, Budgets, Invoices, Tax
- [x] Bank statement CSV upload → auto-parsed
- [x] Dark responsive UI

---

## 🖥️ App Features (all 14 pages)

| # | Page | Route |
|---|------|-------|
| 1 | Login | `/login` |
| 2 | Register | `/register` |
| 3 | Dashboard | `/` |
| 4 | Chart of Accounts | `/accounts` |
| 5 | General Journal | `/journal` |
| 6 | New Journal Entry | `/journal/new` |
| 7 | Financial Reports | `/reports` |
| 8 | Budgets | `/budgets` |
| 9 | Documents / Upload | `/documents` |
| 10 | Transactions | `/transactions` |
| 11 | Tax Calculator | `/calculator` |
| 12 | Expenses | `/expenses` |
| 13 | Invoices | `/invoices` |
| 14 | Tax Organizer | `/organizer` |
| 15 | Settings | `/settings` |
| 16 | Profile | `/profile` |
