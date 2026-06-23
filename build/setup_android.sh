#!/data/data/com.termux/files/usr/bin/bash
# ================================================================
#  TaxHelper — Android (Termux) Auto-Setup
#  Run this in Termux on your Android phone or tablet.
#  It installs everything needed and starts TaxHelper.
#
#  How to use:
#    1. Install Termux from F-Droid (NOT Google Play)
#       https://f-droid.org/packages/com.termux/
#    2. Copy the TaxHelper folder to your phone
#    3. In Termux, type:
#       cd /path/to/tax-helper
#       bash build/setup_android.sh
# ================================================================

DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$DIR"

echo "╔═══════════════════════════════════════════════╗"
echo "║   📱 TaxHelper — Android Setup (Termux)      ║"
echo "╚═══════════════════════════════════════════════╝"
echo ""

# Step 1: Update packages
echo "[1/5] Updating Termux packages..."
pkg update -y -q 2>/dev/null

# Step 2: Install Python
echo "[2/5] Installing Python..."
pkg install -y python python-pip clang 2>/dev/null

# Step 3: Install dependencies
echo "[3/5] Installing Python dependencies..."
pip install -r "$DIR/requirements.txt" -q 2>/dev/null

# Step 4: Create launcher script
echo "[4/5] Creating launcher..."
LAUNCHER="$DIR/start_android.sh"
cat > "$LAUNCHER" << 'EOF'
#!/data/data/com.termux/files/usr/bin/bash
echo "📊 TaxHelper — Starting..."
echo ""
echo "🌐 Open this URL in Chrome:"
echo "   http://localhost:8010"
echo ""
echo "📱 Install as PWA:"
echo "   Chrome menu → Add to Home screen"
echo ""
cd "$(dirname "$0")"
python main.py
EOF
chmod +x "$LAUNCHER"

# Step 5: Show instructions
echo "[5/5] Setup complete!"
echo ""
echo "✅ TaxHelper is ready!"
echo ""
echo "📋 To start TaxHelper on Android:"
echo "   ------------------------------"
echo "   1. In Termux, type:"
echo "      bash start_android.sh"
echo ""
echo "   2. Open Chrome → go to http://localhost:8010"
echo ""
echo "   3. (Optional) Install as PWA app:"
echo "      Chrome menu (⋮) → Add to Home screen"
echo ""
echo "📌 NOTE: Termux must stay open while TaxHelper runs."
echo "   You can switch away, just don't swipe Termux away."
echo ""
