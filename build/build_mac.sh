#!/bin/bash
# ================================================================
#  TaxHelper — Mac .app Bundle Builder
#  Creates a double-clickable TaxHelper.app for macOS.
#  No terminal knowledge needed after this.
#
#  Usage:
#    chmod +x build_mac.sh
#    ./build_mac.sh
#
#  The .app will be in build/dist/TaxHelper.app
# ================================================================

DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$DIR/.."
BUILD="$DIR/dist_mac"
APP_NAME="TaxHelper"
APP_PATH="$BUILD/$APP_NAME.app"

echo "╔═══════════════════════════════════════════════╗"
echo "║   📦 TaxHelper — macOS .app Builder          ║"
echo "╚═══════════════════════════════════════════════╝"
echo ""

# Clean
rm -rf "$BUILD"
mkdir -p "$APP_PATH/Contents/MacOS"
mkdir -p "$APP_PATH/Contents/Resources"

# Create Info.plist
cat > "$APP_PATH/Contents/Info.plist" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>TaxHelper</string>
    <key>CFBundleIdentifier</key>
    <string>com.taxhelper.app</string>
    <key>CFBundleName</key>
    <string>TaxHelper</string>
    <key>CFBundleDisplayName</key>
    <string>TaxHelper</string>
    <key>CFBundleVersion</key>
    <string>2.0</string>
    <key>CFBundleShortVersionString</key>
    <string>2.0</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>LSMinimumSystemVersion</key>
    <string>10.15</string>
    <key>NSHighResolutionCapable</key>
    <true/>
    <key>NSAppTransportSecurity</key>
    <dict>
        <key>NSAllowsArbitraryLoads</key>
        <true/>
    </dict>
</dict>
</plist>
EOF

# Create launcher script
cat > "$APP_PATH/Contents/MacOS/TaxHelper" << 'LAUNCHER'
#!/bin/bash
# TaxHelper macOS Launcher
DIR="$(cd "$(dirname "$0")/../../../" && pwd)"
cd "$DIR"

# Find Python
PYTHON=""
if command -v python3 &> /dev/null; then
    PYTHON="python3"
elif command -v python &> /dev/null; then
    PYTHON="python"
elif [ -f "/usr/bin/python3" ]; then
    PYTHON="/usr/bin/python3"
else
    osascript -e 'display dialog "TaxHelper requires Python 3.\n\nInstall from python.org/downloads" buttons {"OK"} default button 1 with icon stop'
    exit 1
fi

# Install deps
"$PYTHON" -m pip install -r "$DIR/requirements.txt" -q 2>/dev/null

# Start server and open browser
open "http://localhost:8010"
"$PYTHON" "$DIR/main.py"
LAUNCHER

chmod +x "$APP_PATH/Contents/MacOS/TaxHelper"

# Copy app files
cp "$ROOT/main.py" "$APP_PATH/Contents/Resources/"
cp "$ROOT/database.py" "$APP_PATH/Contents/Resources/"
cp "$ROOT/requirements.txt" "$APP_PATH/Contents/Resources/"
cp -R "$ROOT/templates" "$APP_PATH/Contents/Resources/"
cp -R "$ROOT/static" "$APP_PATH/Contents/Resources/"
mkdir -p "$APP_PATH/Contents/Resources/uploads"

# Copy icon (use the PWA icon)
if [ -f "$ROOT/static/icons/icon-512.png" ]; then
    # Create .icns from PNG (basic — using the png directly)
    cp "$ROOT/static/icons/icon-512.png" "$APP_PATH/Contents/Resources/icon.png"
    # Create icns folder
    mkdir -p "$APP_PATH/Contents/Resources/icon.iconset"
    cp "$ROOT/static/icons/icon-512.png" "$APP_PATH/Contents/Resources/icon.iconset/icon_512x512.png"
    cp "$ROOT/static/icons/icon-192.png" "$APP_PATH/Contents/Resources/icon.iconset/icon_256x256.png" 2>/dev/null
fi

# Create symlink so the launcher finds the resources
ln -sf "../Resources" "$APP_PATH/Contents/MacOS/resources"

echo "✅ .app bundle created at:"
echo "   $APP_PATH"
echo ""
echo "📦 To distribute:"
echo "   1. Drag TaxHelper.app into a folder"
echo "   2. Run: zip -r TaxHelper-Mac.zip TaxHelper.app"
echo ""

# Check if running on macOS
if [[ "$OSTYPE" == "darwin"* ]]; then
    echo "🍎 You're on macOS! Would you like to test the app? (y/n)"
    read -r response
    if [[ "$response" =~ ^[Yy]$ ]]; then
        open "$APP_PATH"
    fi
fi
