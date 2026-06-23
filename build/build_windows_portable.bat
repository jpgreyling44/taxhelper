@echo off
REM ================================================================
REM  TaxHelper — Windows Portable Build Script
REM  Creates a self-contained portable package with embedded Python.
REM  No admin rights needed. No Python installation required.
REM ================================================================
title TaxHelper — Building Portable Package...
cd /d "%~dp0.."
set ROOT=%CD%
set BUILD=%ROOT%\build
set DIST=%BUILD%\dist\TaxHelper

echo.
echo  ╔═══════════════════════════════════════════════╗
echo  ║   📦 TaxHelper — Windows Portable Build      ║
echo  ╚═══════════════════════════════════════════════╝
echo.
echo  Building portable package (no Python needed)...
echo.

REM Clean previous build
if exist "%BUILD%\dist" rmdir /s /q "%BUILD%\dist"
mkdir "%DIST%"
mkdir "%DIST%\uploads"

REM Step 1: Download portable Python
echo  [1/5] Downloading portable Python...
set PYTHON_URL=https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip
set PYTHON_ZIP=%BUILD%\python.zip

if not exist "%PYTHON_ZIP%" (
    echo  Downloading Python 3.11 embeddable (15 MB)...
    powershell -Command "& {[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%PYTHON_URL%' -OutFile '%PYTHON_ZIP%'}"
    if errorlevel 1 (
        echo  ❌ Download failed. Please check your internet connection.
        pause
        exit /b 1
    )
)
echo  ✅ Python downloaded.

REM Step 2: Extract Python
echo  [2/5] Extracting portable Python...
powershell -Command "& {Expand-Archive -Path '%PYTHON_ZIP%' -DestinationPath '%DIST%\python' -Force}"
if errorlevel 1 (
    echo  ❌ Extraction failed.
    pause
    exit /b 1
)

REM Step 3: Enable pip in embedded Python
echo  [3/5] Enabling pip...
if exist "%DIST%\python\python._pth" (
    powershell -Command "& {(Get-Content '%DIST%\python\python._pth') -replace '#import site','import site' | Set-Content '%DIST%\python\python._pth'}"
)
if not exist "%DIST%\python\get-pip.py" (
    powershell -Command "& {[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://bootstrap.pypa.io/get-pip.py' -OutFile '%DIST%\python\get-pip.py'}"
)
"%DIST%\python\python.exe" "%DIST%\python\get-pip.py" --no-warn-script-location 2>nul

REM Step 4: Install dependencies
echo  [4/5] Installing dependencies...
"%DIST%\python\python.exe" -m pip install -r "%ROOT%\requirements.txt" -q --no-warn-script-location 2>nul
if errorlevel 1 (
    echo  ⚠️  Some packages failed. The app may still work.
)

REM Step 5: Copy app files
echo  [5/5] Copying application files...
copy "%ROOT%\main.py" "%DIST%\" >nul
copy "%ROOT%\database.py" "%DIST%\" >nul
copy "%ROOT%\requirements.txt" "%DIST%\" >nul

REM Copy folders
xcopy "%ROOT%\templates" "%DIST%\templates\" /E /I /Q >nul
xcopy "%ROOT%\static" "%DIST%\static\" /E /I /Q >nul
xcopy "%ROOT%\uploads" "%DIST%\uploads\" /E /I /Q >nul

REM Copy icons for PWA
if not exist "%DIST%\static\icons" mkdir "%DIST%\static\icons"
xcopy "%ROOT%\static\icons" "%DIST%\static\icons\" /E /I /Q >nul 2>nul

REM Create launcher scripts
echo  Creating launcher...
(
echo @echo off
echo title TaxHelper — Running
echo.
echo echo  📊 TaxHelper — Business Accounting App
echo echo.
echo cd /d "%%~dp0"
echo start "" http://localhost:8010
echo "%%~dp0python\python.exe" main.py
echo pause
) > "%DIST%\TaxHelper.bat"

(
echo @echo off
echo start http://localhost:8010
echo "%%~dp0python\python.exe" main.py
echo pause
) > "%DIST%\start.bat"

REM Clean up
del "%DIST%\requirements.txt" 2>nul

echo.
echo  ✅ Build complete!
echo.
echo  📁 Portable package created at:
echo  %DIST%
echo.
echo  🪟 Double-click TaxHelper.bat to run.
echo  No Python installation needed.
echo.
echo  📦 Size: 
dir /s "%DIST%" 2>nul | find "File(s)"
echo.
echo  To create a distributable .exe installer, run:
echo    build_windows_installer.bat
echo.
pause
