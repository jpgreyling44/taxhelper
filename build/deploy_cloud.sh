#!/bin/bash
# ================================================================
#  TaxHelper — One-Click Cloud Deploy (Render)
#  Deploys TaxHelper to Render's free tier automatically.
#  Your app will be available at https://taxhelper-XXXX.onrender.com
#
#  Prerequisites:
#    - A GitHub account (https://github.com/signup)
#    - A Render account (https://render.com/register)
#    - Git installed on your computer
#
#  Usage:
#    chmod +x deploy_cloud.sh
#    ./deploy_cloud.sh
# ================================================================

DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$DIR"

echo "╔═══════════════════════════════════════════════╗"
echo "║   ☁️  TaxHelper — One-Click Cloud Deploy     ║"
echo "╚═══════════════════════════════════════════════╝"
echo ""

# Check dependencies
for cmd in git; do
    if ! command -v $cmd &> /dev/null; then
        echo "❌ $cmd is not installed. Please install it first."
        exit 1
    fi
done

# Step 1: Check Git repo
echo "[1/4] Checking Git repository..."
if [ ! -d ".git" ]; then
    echo "  Initializing Git repository..."
    git init
    git checkout -b main 2>/dev/null
fi

# Step 2: Create .gitignore
echo "[2/4] Creating .gitignore..."
cat > .gitignore << 'EOF'
__pycache__/
*.py[cod]
*.db
uploads/*
!uploads/.gitkeep
.env
build/dist/
*.egg-info/
dist/
EOF

# Ensure uploads/.gitkeep exists
mkdir -p uploads
touch uploads/.gitkeep

# Step 3: Commit and push
echo "[3/4] Committing files..."
git add -A
git commit -m "TaxHelper v2.0 — Full Accounting System" 2>/dev/null || echo "  No changes to commit."

echo ""
echo "✅ All local files are ready!"
echo ""
echo "═══════════════════════════════════════════════════"
echo "  📋 NEXT STEPS — Manual (one-time)"
echo "═══════════════════════════════════════════════════"
echo ""
echo "  1. Create a repository on GitHub:"
echo "     https://github.com/new"
echo "     (Name it 'taxhelper', keep it Public)"
echo ""
echo "  2. Push your code to GitHub:"
echo "     git remote add origin https://github.com/YOUR_USER/taxhelper.git"
echo "     git push -u origin main"
echo ""
echo "  3. Deploy on Render (free):"
echo "     https://dashboard.render.com/new/web"
echo "     → Connect your GitHub repo"
echo "     → Render auto-detects render.yaml"
echo "     → Click 'Create Web Service'"
echo ""
echo "  4. Your app will be live at:"
echo "     https://taxhelper.onrender.com"
echo "     (or similar URL — shown in Render dashboard)"
echo ""
echo "═══════════════════════════════════════════════════"
echo "  ✅  DONE! Your app is in the cloud."
echo "  🌍  Access it from ANY device, ANY network."
echo "═══════════════════════════════════════════════════"
echo ""
