#!/bin/bash

# Quick start script to load 2025 NFL season data and set up automation

set -e

echo "================================"
echo "🏈 NFL 2025 Season Setup"
echo "================================"
echo ""
echo "This script will:"
echo "  1. Load 2025 NFL season data into your database"
echo "  2. Set up automated Tuesday 3 AM ET updates"
echo ""
read -p "Continue? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Setup cancelled."
    exit 0
fi

# Get to project root
cd "$(dirname "${BASH_SOURCE[0]}")"

echo ""
echo "================================"
echo "Step 1: Loading 2025 NFL Data"
echo "================================"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "⚠️  No virtual environment found. Creating one..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r api/requirements.txt
    pip install -r worker/requirements.txt
else
    source venv/bin/activate
fi

# Run initial 2025 data load
cd worker
echo "Fetching 2025 NFL season data from ESPN..."
echo "This may take 10-30 minutes depending on how many weeks have been played."
echo ""
python jobs/run_2025_initial_load.py

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ 2025 NFL season data loaded successfully!"
else
    echo ""
    echo "❌ Error loading 2025 data. Check logs/2025_initial_load.log for details."
    exit 1
fi

cd ..

echo ""
echo "================================"
echo "Step 2: Setting Up Automation"
echo "================================"
echo ""

# Run cron setup
./setup_tuesday_cron.sh

echo ""
echo "================================"
echo "✅ Setup Complete!"
echo "================================"
echo ""
echo "Your database now has 2025 NFL season data."
echo "Updates will run automatically every Tuesday at 3 AM ET."
echo ""
echo "Next steps:"
echo "  1. Start your API: cd api && python main.py"
echo "  2. Start your web app: cd web && npm run dev"
echo "  3. View logs: tail -f worker/logs/tuesday-cron.log"
echo ""
echo "For more information, see: NFL_2025_SETUP_GUIDE.md"
echo ""

