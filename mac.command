#!/bin/bash
# TaxHelper — macOS Launcher
# Double-click this file to start the app.
# If you get a permission error, run this in Terminal:
#   chmod +x TaxHelper.command

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

echo "📊 TaxHelper — Starting..."
echo ""

# Check Python 3
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed."
    echo "Download from: https://www.python.org/downloads/"
    exit 1
fi

# Install dependencies
echo "📦 Checking dependencies..."
pip3 install -r requirements.txt -q 2>/dev/null

echo "🚀 Opening browser..."
python3 main.py

echo ""
echo "Press Enter to close..."
read
