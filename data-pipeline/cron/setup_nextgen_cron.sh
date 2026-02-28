#!/bin/bash
# Setup automatic weekly NextGen Stats updates

set -e

echo "======================================"
echo "NextGen Stats Automation Setup"
echo "======================================"
echo ""

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
CRON_SCRIPT="$PROJECT_ROOT/worker/cron/nextgen-enrichment-cron.sh"

echo "This will set up automatic weekly NextGen Stats updates"
echo "Schedule: Every Tuesday at 3:00 AM"
echo ""
echo "Current crontab entries:"
crontab -l 2>/dev/null || echo "(no crontab entries found)"
echo ""

read -p "Do you want to add NextGen Stats automation? (y/n) " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
    # Create temporary file with existing crontab + new entry
    TEMP_CRON=$(mktemp)
    
    # Get existing crontab (if any)
    crontab -l 2>/dev/null > "$TEMP_CRON" || true
    
    # Check if entry already exists
    if grep -q "nextgen-enrichment-cron.sh" "$TEMP_CRON" 2>/dev/null; then
        echo "⚠️  NextGen cron job already exists!"
        echo "Existing entry:"
        grep "nextgen-enrichment-cron.sh" "$TEMP_CRON"
    else
        # Add new cron entry
        echo "" >> "$TEMP_CRON"
        echo "# NextGen Stats weekly update - Every Tuesday at 3 AM" >> "$TEMP_CRON"
        echo "0 3 * * 2 cd $PROJECT_ROOT && bash $CRON_SCRIPT" >> "$TEMP_CRON"
        
        # Install new crontab
        crontab "$TEMP_CRON"
        
        echo "✅ NextGen Stats automation installed!"
        echo ""
        echo "Schedule: Every Tuesday at 3:00 AM"
        echo "Script: $CRON_SCRIPT"
        echo "Logs: $PROJECT_ROOT/worker/logs/nextgen_weekly_update.log"
    fi
    
    # Cleanup
    rm -f "$TEMP_CRON"
    
    echo ""
    echo "Current crontab:"
    crontab -l
    
    echo ""
    echo "======================================"
    echo "✅ Setup Complete!"
    echo "======================================"
    echo ""
    echo "NextGen stats will now update automatically every Tuesday at 3 AM"
    echo ""
    echo "To check logs:"
    echo "  tail -f worker/logs/nextgen_weekly_update.log"
    echo ""
    echo "To manually run:"
    echo "  bash worker/cron/nextgen-enrichment-cron.sh"
    echo ""
    echo "To remove automation:"
    echo "  crontab -e  (then delete the NextGen line)"
    echo ""
else
    echo ""
    echo "❌ Setup cancelled"
    echo ""
    echo "To set up later, run:"
    echo "  ./setup_nextgen_cron.sh"
    echo ""
fi

