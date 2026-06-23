#!/usr/bin/env bash
# TaxHelper — Cross-Platform Launcher
#
# Usage:
#   ./start.sh          # Start web server only
#   ./start.sh --desktop # Start with Electron (if installed)
#   ./start.sh --install-desktop # Install Electron deps first

set -e

DIR="$(cd "$(dirname "$0")" && pwd)"
PORT=${PORT:-8010}

echo "📊 TaxHelper — Business Tax Assistant"
echo "======================================"

# Check if --desktop flag is set
if [ "$1" = "--desktop" ]; then
  echo "🚀 Starting Electron app..."
  cd "$DIR/desktop"
  if [ ! -d "node_modules" ]; then
    echo "📦 Installing Electron dependencies..."
    npm install
  fi
  npm start
  exit 0
fi

if [ "$1" = "--install-desktop" ]; then
  echo "📦 Installing Electron dependencies..."
  cd "$DIR/desktop"
  npm install
  echo "✅ Done! Run './start.sh --desktop' to launch."
  exit 0
fi

# Start web server
echo "🌐 Starting web server on http://localhost:$PORT"
echo ""
echo "  📤 Upload:    http://localhost:$PORT/documents"
echo "  💳 Txns:     http://localhost:$PORT/transactions"
echo "  📒 Books:    http://localhost:$PORT/books"
echo "  🧮 Tax:      http://localhost:$PORT/calculator"
echo "  📋 Organizer: http://localhost:$PORT/organizer"
echo ""
echo "Press Ctrl+C to stop."
echo ""

cd "$DIR"
python main.py
