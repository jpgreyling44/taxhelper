# TaxHelper — Full Accounting System

Business & personal accounting software. Runs on **Windows, Mac, Android, iPhone/iPad, and any browser via cloud.**

## Quick Start (Pick Your Platform)

| Platform | Method | File |
|----------|--------|------|
| 🪟 **Windows** | Double-click | `TaxHelper.bat` (or build portable `.exe`) |
| 🍎 **Mac** | Double-click | `mac.command` (or build `.app` bundle) |
| 📱 **Android** | Termux | `bash build/setup_android.sh` |
| ☁️ **Any device** | Cloud deploy | `bash build/deploy_cloud.sh` → open URL |

## Build Installers (for distributing to clients)

### Windows — Portable Package (no Python needed)

Run `build/build_windows_portable.bat` → produces a self-contained folder in
`build/dist/TaxHelper/` with embedded Python. Just zip and send. No install needed.

For a proper `.exe` installer:
1. Run `build/build_windows_portable.bat` first
2. Download [Inno Setup](https://jrsoftware.org/isdl.php)
3. Open `build/installer.iss` → Compile
4. Produces `build/installer/TaxHelper_Setup_v2.0.exe`

### Mac — .app Bundle

```bash
chmod +x build/build_mac.sh
./build/build_mac.sh
```

Produces `build/dist_mac/TaxHelper.app` — double-clickable, drag to Applications.

### Android — Termux

```bash
# In Termux on your Android device:
bash build/setup_android.sh
```

Installs Python + dependencies, creates `start_android.sh` launcher.

### Cloud — One-Click Deploy

```bash
bash build/deploy_cloud.sh
```

Follow the instructions to push to GitHub and deploy on Render (free tier).
Your app gets a public URL accessible from any device, any network.

## Features

- 📋 **Chart of Accounts** — 30+ accounts (Assets, Liabilities, Equity, Income, Expenses)
- 📓 **Double-Entry Journal** — every transaction balances
- 📊 **Financial Reports** — Profit & Loss, Balance Sheet, Cash Flow
- 🎯 **Budgets** — set limits per category, track against actuals
- 📤 **Bank Statement Upload** — CSV auto-parsed and categorized
- 📄 **Invoices** — create with line items and tax
- 🧮 **Tax Calculator** — estimate by business type
- 💰 **Multi-Currency** — 13 currencies (USD, EUR, GBP, ZAR, etc.)
- 🔄 **Business / Personal Mode** — switch with one click
- 👥 **Multi-User** — each person registers their own account
- 🔐 **Password Protected** — login with session auth

## Project Structure

```
├── main.py              # App server
├── database.py          # Data models & SQLite
├── templates/           # HTML templates
├── static/              # CSS, icons, PWA
├── build/               # Build scripts & installers
│   ├── build_windows_portable.bat   # Windows portable package
│   ├── build_mac.sh                 # macOS .app builder
│   ├── setup_android.sh             # Android Termux setup
│   ├── deploy_cloud.sh              # Cloud deploy guide
│   └── installer.iss                # Inno Setup installer script
├── desktop/             # Optional Electron wrapper
├── TaxHelper.bat        # Windows launcher
├── mac.command          # macOS launcher (after chmod +x)
├── render.yaml          # Render cloud deployment config
├── USER_GUIDE.html      # Illustrated user guide
└── README.md            # This file
```
