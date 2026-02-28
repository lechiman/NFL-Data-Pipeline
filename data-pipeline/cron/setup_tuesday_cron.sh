#!/bin/bash

# Setup script for Tuesday 3 AM ET cron job
# This script configures automatic weekly updates for 2025 NFL season data

set -e

echo "================================"
echo "NFL 2025 Season Cron Setup"
echo "================================"
echo ""

# Get absolute path to project
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CRON_SCRIPT="$PROJECT_DIR/worker/cron/tuesday-etl-cron.sh"
LOG_DIR="$PROJECT_DIR/worker/logs"

# Ensure log directory exists
mkdir -p "$LOG_DIR"

# Make cron script executable
chmod +x "$CRON_SCRIPT"

echo "✓ Project directory: $PROJECT_DIR"
echo "✓ Cron script: $CRON_SCRIPT"
echo "✓ Log directory: $LOG_DIR"
echo ""

# Check if cron job already exists
CRON_ENTRY="0 8 * * 2 cd $PROJECT_DIR && $CRON_SCRIPT >> $LOG_DIR/tuesday-cron.log 2>&1"

if crontab -l 2>/dev/null | grep -q "tuesday-etl-cron.sh"; then
    echo "⚠️  Cron job already exists!"
    echo "Current crontab entries for this script:"
    crontab -l | grep "tuesday-etl-cron.sh"
    echo ""
    read -p "Do you want to replace it? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Setup cancelled."
        exit 0
    fi
    # Remove old entry
    crontab -l | grep -v "tuesday-etl-cron.sh" | crontab -
    echo "✓ Removed old cron entry"
fi

# Add new cron job
# Cron time: 0 8 * * 2 = 8 AM UTC = 3 AM ET (during EST)
# Note: During EDT (daylight saving), 8 AM UTC = 4 AM EDT
# For precise 3 AM ET year-round, consider using a scheduling tool that handles timezones

echo "Adding cron job..."
(crontab -l 2>/dev/null; echo "$CRON_ENTRY") | crontab -

echo ""
echo "================================"
echo "✓ Cron Job Setup Complete!"
echo "================================"
echo ""
echo "Schedule: Every Tuesday at 3 AM Eastern Time"
echo "            (8 AM UTC during EST, 7 AM UTC during EDT for year-round 3 AM ET)"
echo ""
echo "Note: The cron is currently set for 8 AM UTC (3 AM EST)."
echo "      During daylight saving time (March-November), this will be 4 AM EDT."
echo "      If you need exactly 3 AM year-round, consider these options:"
echo "      1. Use 7 AM UTC for EDT months (March-November)"
echo "      2. Use a timezone-aware scheduler like systemd timers"
echo ""
echo "Your current crontab:"
crontab -l | grep -A1 -B1 "tuesday-etl-cron.sh" || true
echo ""
echo "To view cron logs:"
echo "  tail -f $LOG_DIR/tuesday-cron.log"
echo ""
echo "To remove the cron job:"
echo "  crontab -e"
echo "  (then delete the line containing 'tuesday-etl-cron.sh')"
echo ""
echo "================================"

