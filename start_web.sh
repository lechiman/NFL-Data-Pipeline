#!/bin/bash
# Start the Sports Analytics Web Application

echo "🌐 Starting Sports Analytics Web App..."
echo ""

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Navigate to web directory
cd "${SCRIPT_DIR}/web"

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    npm install
fi

echo "🎨 Web app will be available at: http://localhost:3000"
echo ""

npm run dev




