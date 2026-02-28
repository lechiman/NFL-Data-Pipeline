#!/bin/bash
# Daily Automation Health Monitor
# Run this script daily to check if automated jobs are running properly

set -e

PROJECT_DIR="${PROJECT_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}"
cd "$PROJECT_DIR"

ALERT_LOG="$PROJECT_DIR/worker/logs/automation_alerts.log"
LAST_CHECK_FILE="$PROJECT_DIR/worker/logs/last_monitor_check.txt"

echo "================================================" | tee -a "$ALERT_LOG"
echo "Automation Health Check - $(date)" | tee -a "$ALERT_LOG"
echo "================================================" | tee -a "$ALERT_LOG"
echo ""

ISSUES_FOUND=0

# ============================================================================
# Check if cron jobs are configured
# ============================================================================
echo "Checking cron job configuration..." | tee -a "$ALERT_LOG"

if ! crontab -l 2>/dev/null | grep -q "tuesday-etl-cron.sh"; then
    echo "❌ ALERT: Tuesday ETL cron job NOT configured!" | tee -a "$ALERT_LOG"
    ISSUES_FOUND=$((ISSUES_FOUND + 1))
else
    echo "✅ Tuesday ETL cron job configured" | tee -a "$ALERT_LOG"
fi

if ! crontab -l 2>/dev/null | grep -q "nextgen-enrichment-cron.sh"; then
    echo "❌ ALERT: NextGen Stats cron job NOT configured!" | tee -a "$ALERT_LOG"
    ISSUES_FOUND=$((ISSUES_FOUND + 1))
else
    echo "✅ NextGen Stats cron job configured" | tee -a "$ALERT_LOG"
fi

echo ""

# ============================================================================
# Check log file freshness (should update at least weekly)
# ============================================================================
echo "Checking log file freshness..." | tee -a "$ALERT_LOG"

CURRENT_TIME=$(date +%s)
ONE_WEEK_AGO=$((CURRENT_TIME - 604800))

# Check NextGen log
if [ -f "$PROJECT_DIR/worker/logs/nextgen_weekly_update.log" ]; then
    NEXTGEN_MOD_TIME=$(stat -f "%m" "$PROJECT_DIR/worker/logs/nextgen_weekly_update.log")
    if [ "$NEXTGEN_MOD_TIME" -lt "$ONE_WEEK_AGO" ]; then
        echo "⚠️  WARNING: NextGen log hasn't been updated in over a week" | tee -a "$ALERT_LOG"
        echo "   Last update: $(stat -f "%Sm" "$PROJECT_DIR/worker/logs/nextgen_weekly_update.log")" | tee -a "$ALERT_LOG"
        ISSUES_FOUND=$((ISSUES_FOUND + 1))
    else
        echo "✅ NextGen log is recent" | tee -a "$ALERT_LOG"
    fi
else
    echo "⚠️  WARNING: NextGen log file not found" | tee -a "$ALERT_LOG"
    ISSUES_FOUND=$((ISSUES_FOUND + 1))
fi

# Check weekly update log
if [ -f "$PROJECT_DIR/worker/logs/weekly_update.log" ]; then
    WEEKLY_MOD_TIME=$(stat -f "%m" "$PROJECT_DIR/worker/logs/weekly_update.log")
    if [ "$WEEKLY_MOD_TIME" -lt "$ONE_WEEK_AGO" ]; then
        echo "⚠️  WARNING: Weekly update log hasn't been updated in over a week" | tee -a "$ALERT_LOG"
        echo "   Last update: $(stat -f "%Sm" "$PROJECT_DIR/worker/logs/weekly_update.log")" | tee -a "$ALERT_LOG"
        ISSUES_FOUND=$((ISSUES_FOUND + 1))
    else
        echo "✅ Weekly update log is recent" | tee -a "$ALERT_LOG"
    fi
else
    echo "⚠️  WARNING: Weekly update log file not found" | tee -a "$ALERT_LOG"
    ISSUES_FOUND=$((ISSUES_FOUND + 1))
fi

echo ""

# ============================================================================
# Check database freshness
# ============================================================================
echo "Checking database freshness..." | tee -a "$ALERT_LOG"

# Check if MySQL is running
if docker compose ps mysql 2>/dev/null | grep -q "Up"; then
    # Get latest game update
    MYSQL_USER="${MYSQL_USER:-sports_user}"
    MYSQL_PASS="${MYSQL_PASSWORD:-}"
    MYSQL_DB="${MYSQL_DB:-sports_analytics}"
    LATEST_UPDATE=$(docker compose exec -T mysql mysql -u "$MYSQL_USER" -p"$MYSQL_PASS" "$MYSQL_DB" -e "SELECT MAX(updated_at) FROM games WHERE season = 2025;" -sN 2>/dev/null || echo "")
    
    if [ -n "$LATEST_UPDATE" ]; then
        echo "✅ Latest game update: $LATEST_UPDATE" | tee -a "$ALERT_LOG"
        
        # Check if it's more than a week old
        LATEST_UPDATE_EPOCH=$(date -j -f "%Y-%m-%d %H:%M:%S" "$LATEST_UPDATE" +%s 2>/dev/null || echo "0")
        if [ "$LATEST_UPDATE_EPOCH" != "0" ] && [ "$LATEST_UPDATE_EPOCH" -lt "$ONE_WEEK_AGO" ]; then
            echo "⚠️  WARNING: Database hasn't been updated in over a week!" | tee -a "$ALERT_LOG"
            ISSUES_FOUND=$((ISSUES_FOUND + 1))
        fi
    else
        echo "⚠️  WARNING: Could not determine latest database update" | tee -a "$ALERT_LOG"
        ISSUES_FOUND=$((ISSUES_FOUND + 1))
    fi
    
    # Get data counts
    GAME_COUNT=$(docker compose exec -T mysql mysql -u "$MYSQL_USER" -p"$MYSQL_PASS" "$MYSQL_DB" -e "SELECT COUNT(*) FROM games WHERE season = 2025;" -sN 2>/dev/null || echo "0")
    PLAYER_STATS_COUNT=$(docker compose exec -T mysql mysql -u "$MYSQL_USER" -p"$MYSQL_PASS" "$MYSQL_DB" -e "SELECT COUNT(*) FROM player_game_stats pgs JOIN games g ON pgs.game_id = g.game_id WHERE g.season = 2025;" -sN 2>/dev/null || echo "0")
    NEXTGEN_COUNT=$(docker compose exec -T mysql mysql -u "$MYSQL_USER" -p"$MYSQL_PASS" "$MYSQL_DB" -e "SELECT COUNT(*) FROM player_game_stats pgs JOIN games g ON pgs.game_id = g.game_id WHERE g.season = 2025 AND pgs.air_yards IS NOT NULL;" -sN 2>/dev/null || echo "0")
    
    echo "   2025 Season Data:" | tee -a "$ALERT_LOG"
    echo "     Games: $GAME_COUNT" | tee -a "$ALERT_LOG"
    echo "     Player Stats: $PLAYER_STATS_COUNT" | tee -a "$ALERT_LOG"
    echo "     NextGen Enriched: $NEXTGEN_COUNT" | tee -a "$ALERT_LOG"
    
else
    echo "❌ ALERT: Database file not found!" | tee -a "$ALERT_LOG"
    ISSUES_FOUND=$((ISSUES_FOUND + 1))
fi

echo ""

# ============================================================================
# Check for errors in recent logs
# ============================================================================
echo "Checking for errors in recent logs..." | tee -a "$ALERT_LOG"

if [ -f "$PROJECT_DIR/worker/logs/weekly_update.log" ]; then
    ERROR_COUNT=$(tail -100 "$PROJECT_DIR/worker/logs/weekly_update.log" | grep -ci "error\|failed\|exception" || echo "0")
    if [ "$ERROR_COUNT" -gt 0 ]; then
        echo "⚠️  WARNING: Found $ERROR_COUNT error(s) in weekly update log" | tee -a "$ALERT_LOG"
        echo "   Last error:" | tee -a "$ALERT_LOG"
        tail -100 "$PROJECT_DIR/worker/logs/weekly_update.log" | grep -i "error\|failed\|exception" | tail -1 | sed 's/^/   /' | tee -a "$ALERT_LOG"
        ISSUES_FOUND=$((ISSUES_FOUND + 1))
    else
        echo "✅ No recent errors in weekly update log" | tee -a "$ALERT_LOG"
    fi
fi

if [ -f "$PROJECT_DIR/worker/logs/nextgen_weekly_update.log" ]; then
    ERROR_COUNT=$(tail -100 "$PROJECT_DIR/worker/logs/nextgen_weekly_update.log" | grep -ci "error\|failed\|exception" || echo "0")
    if [ "$ERROR_COUNT" -gt 0 ]; then
        echo "⚠️  WARNING: Found $ERROR_COUNT error(s) in NextGen log" | tee -a "$ALERT_LOG"
        echo "   Last error:" | tee -a "$ALERT_LOG"
        tail -100 "$PROJECT_DIR/worker/logs/nextgen_weekly_update.log" | grep -i "error\|failed\|exception" | tail -1 | sed 's/^/   /' | tee -a "$ALERT_LOG"
        ISSUES_FOUND=$((ISSUES_FOUND + 1))
    else
        echo "✅ No recent errors in NextGen log" | tee -a "$ALERT_LOG"
    fi
fi

echo ""

# ============================================================================
# Summary
# ============================================================================
echo "================================================" | tee -a "$ALERT_LOG"
if [ $ISSUES_FOUND -eq 0 ]; then
    echo "✅ ALL CHECKS PASSED - Automation is healthy!" | tee -a "$ALERT_LOG"
    EXIT_CODE=0
else
    echo "⚠️  $ISSUES_FOUND ISSUE(S) FOUND - Review alerts above" | tee -a "$ALERT_LOG"
    echo "" | tee -a "$ALERT_LOG"
    echo "Recommended actions:" | tee -a "$ALERT_LOG"
    echo "  1. Check cron service: sudo launchctl list | grep cron" | tee -a "$ALERT_LOG"
    echo "  2. View cron logs: tail -50 worker/logs/tuesday-cron.log" | tee -a "$ALERT_LOG"
    echo "  3. Run manual update: cd worker && python jobs/run_weekly_update.py" | tee -a "$ALERT_LOG"
    echo "  4. Check automation guide: cat NEXTGEN_AUTOMATION_GUIDE.md" | tee -a "$ALERT_LOG"
    EXIT_CODE=1
fi
echo "================================================" | tee -a "$ALERT_LOG"
echo ""

# Save timestamp of this check
date +%s > "$LAST_CHECK_FILE"

# Optional: Send alert email if issues found (requires mail setup)
if [ $ISSUES_FOUND -gt 0 ] && command -v mail &> /dev/null; then
    # Uncomment the following line to enable email alerts
    # echo "Automation issues detected. See $ALERT_LOG for details." | mail -s "Sports Analytics: Automation Alert" your-email@example.com
    :
fi

exit $EXIT_CODE






