@echo off
REM ============================================================
REM  TAXHELPER — One-Click Start for Windows
REM  Just double-click this file. Python is checked automatically.
REM ============================================================
title TaxHelper — Starting...

echo.
echo  📊 TaxHelper — Business Accounting App
echo  ========================================
echo.

REM Check if Python is installed
where python >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo  ❌ Python is not installed.
    echo.
    echo  Download and install Python from:
    echo  https://www.python.org/downloads/
    echo.
    echo  Make sure to check "Add Python to PATH" during install.
    echo.
    pause
    exit /b 1
)

REM Check Python version
python --version 2>&1 | findstr "3." >nul
if %ERRORLEVEL% NEQ 0 (
    echo  ❌ Python 3.x is required.
    pause
    exit /b 1
)

REM Install required packages
echo  📦 Installing required packages...
cd /d "%~dp0"
python -m pip install -r requirements.txt -q 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo  ⚠️  Some packages failed to install. Trying anyway...
)

echo.
echo  🚀 Launching TaxHelper...
echo.
echo  Your browser will open in a moment.
echo  Close this window or press Ctrl+C to stop the app.
echo.

REM Start the app
python main.py

pause
