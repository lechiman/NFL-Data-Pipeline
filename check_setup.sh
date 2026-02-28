#!/bin/bash
# Check if everything is set up correctly for the Sports Analytics website

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "🔍 Sports Analytics - System Check"
echo "===================================="
echo ""

# Check Node.js
echo "📦 Checking Node.js..."
if command -v node &> /dev/null; then
    NODE_VERSION=$(node --version)
    echo "✅ Node.js installed: $NODE_VERSION"
else
    echo "❌ Node.js NOT installed"
    echo "   Install with: brew install node"
    echo "   Or visit: https://nodejs.org/"
fi

# Check npm
echo ""
echo "📦 Checking npm..."
if command -v npm &> /dev/null; then
    NPM_VERSION=$(npm --version)
    echo "✅ npm installed: $NPM_VERSION"
else
    echo "❌ npm NOT installed (comes with Node.js)"
fi

# Check Python
echo ""
echo "🐍 Checking Python..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version)
    echo "✅ Python installed: $PYTHON_VERSION"
else
    echo "❌ Python NOT installed"
fi

# Check if MySQL is running
echo ""
echo "💾 Checking database..."
if docker compose ps mysql 2>/dev/null | grep -q "Up"; then
    echo "✅ MySQL is running"
    # Try to connect and get table count
    TABLES=$(docker compose exec -T mysql mysql -u sports_user -psports_password sports_analytics -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'sports_analytics'" -sN 2>/dev/null || echo "0")
    if [ "$TABLES" -gt 0 ]; then
        echo "✅ Database has $TABLES tables"
    else
        echo "⚠️  MySQL running but no tables found"
        echo "   Run: python scripts/create_mysql_schema.py"
    fi
else
    echo "❌ MySQL is NOT running"
    echo "   Run: docker compose up -d mysql"
fi

# Check if web dependencies are installed
echo ""
echo "📚 Checking web dependencies..."
if [ -d "${SCRIPT_DIR}/web/node_modules" ]; then
    MODULE_COUNT=$(ls "${SCRIPT_DIR}/web/node_modules" | wc -l | tr -d ' ')
    echo "✅ Web dependencies installed: $MODULE_COUNT packages"
else
    echo "❌ Web dependencies NOT installed"
    echo "   Run: cd web && npm install"
fi

# Check if API is running
echo ""
echo "🚀 Checking API server..."
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ API server is running on port 8000"
else
    echo "❌ API server NOT running"
    echo "   Start with: ./start_api.sh"
fi

# Check if web server is running
echo ""
echo "🌐 Checking web server..."
if lsof -Pi :3000 -sTCP:LISTEN -t > /dev/null 2>&1; then
    echo "✅ Web server is running on port 3000"
else
    echo "❌ Web server NOT running"
    echo "   Start with: ./start_web.sh (after installing Node.js)"
fi

# Summary
echo ""
echo "===================================="
echo "📋 Summary:"
echo "===================================="

ISSUES=0

if ! command -v node &> /dev/null; then
    echo "❌ Install Node.js first!"
    ISSUES=$((ISSUES+1))
fi

if ! command -v npm &> /dev/null; then
    echo "❌ npm missing (comes with Node.js)"
    ISSUES=$((ISSUES+1))
fi

if [ ! -f "$DB_PATH" ]; then
    echo "❌ Database not created"
    ISSUES=$((ISSUES+1))
fi

if [ ! -d "${SCRIPT_DIR}/web/node_modules" ]; then
    echo "❌ Web dependencies not installed"
    ISSUES=$((ISSUES+1))
fi

if ! curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "❌ API server not running"
    ISSUES=$((ISSUES+1))
fi

if ! lsof -Pi :3000 -sTCP:LISTEN -t > /dev/null 2>&1; then
    echo "❌ Web server not running"
    ISSUES=$((ISSUES+1))
fi

if [ $ISSUES -eq 0 ]; then
    echo "✅ Everything looks good!"
    echo ""
    echo "🎉 Visit: http://localhost:3000"
else
    echo ""
    echo "⚠️  Found $ISSUES issue(s) to fix"
    echo ""
    echo "Quick fix:"
    if ! command -v node &> /dev/null; then
        echo "  1. Install Node.js: brew install node"
    fi
    if [ ! -d "/Users/lechallday/Documents/Sports Analytics Demo2/web/node_modules" ]; then
        echo "  2. Install dependencies: cd web && npm install"
    fi
    if ! curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo "  3. Start API: ./start_api.sh"
    fi
    if ! lsof -Pi :3000 -sTCP:LISTEN -t > /dev/null 2>&1; then
        echo "  4. Start web: ./start_web.sh"
    fi
fi

echo ""




