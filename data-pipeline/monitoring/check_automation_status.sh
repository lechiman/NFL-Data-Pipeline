#!/bin/bash
# Comprehensive Automation Status Check
# This script checks the status of all automated processes and data freshness

set -e

echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║         SPORTS ANALYTICS AUTOMATION STATUS CHECK                  ║"
echo "╚════════════════════════════════════════════════════════════════════╝"
echo ""
echo "📅 Current Date: $(date)"
echo ""

PROJECT_DIR="${PROJECT_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}"
cd "$PROJECT_DIR"

# ============================================================================
# SECTION 1: Cron Job Status
# ============================================================================
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔄 AUTOMATED JOBS STATUS"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

CRON_COUNT=$(crontab -l 2>/dev/null | grep -c "Sports Analytics" || echo "0")

if [ "$CRON_COUNT" -gt 0 ] || crontab -l 2>/dev/null | grep -q "tuesday-etl-cron.sh\|nextgen-enrichment-cron.sh"; then
    echo "✅ Cron Jobs: ACTIVE"
    echo ""
    
    if crontab -l 2>/dev/null | grep -q "tuesday-etl-cron.sh"; then
        echo "  📊 Weekly ETL Update:"
        crontab -l 2>/dev/null | grep "tuesday-etl-cron.sh" | sed 's/^/      /'
        
        if [ -f "$PROJECT_DIR/worker/logs/tuesday-cron.log" ]; then
            echo "      Last run: $(stat -f "%Sm" "$PROJECT_DIR/worker/logs/tuesday-cron.log")"
        else
            echo "      ⚠️  No log file found - may not have run yet"
        fi
    else
        echo "  ❌ Weekly ETL Update: NOT CONFIGURED"
    fi
    
    echo ""
    
    if crontab -l 2>/dev/null | grep -q "nextgen-enrichment-cron.sh"; then
        echo "  🏈 NextGen Stats Update:"
        crontab -l 2>/dev/null | grep "nextgen-enrichment-cron.sh" | sed 's/^/      /'
        
        if [ -f "$PROJECT_DIR/worker/logs/nextgen_weekly_update.log" ]; then
            echo "      Last run: $(stat -f "%Sm" "$PROJECT_DIR/worker/logs/nextgen_weekly_update.log")"
        fi
    else
        echo "  ❌ NextGen Stats Update: NOT CONFIGURED"
    fi
else
    echo "❌ Cron Jobs: NONE CONFIGURED"
    echo ""
    echo "  To enable automation:"
    echo "    - Weekly ETL:    ./setup_tuesday_cron.sh"
    echo "    - NextGen Stats: ./setup_nextgen_cron.sh"
fi

echo ""

# ============================================================================
# SECTION 2: Data Freshness
# ============================================================================
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 DATA FRESHNESS"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Current NFL week estimation (Oct 23 = roughly week 8)
CURRENT_MONTH=$(date +%m)
CURRENT_DAY=$(date +%d)
CURRENT_YEAR=$(date +%Y)

# Estimate current week
if [ "$CURRENT_MONTH" -ge 9 ]; then
    # September through December
    DAYS_SINCE_SEPT_1=$(( ($(date +%s) - $(date -j -f "%Y-%m-%d" "${CURRENT_YEAR}-09-01" +%s)) / 86400 ))
    EST_WEEK=$(( (DAYS_SINCE_SEPT_1 / 7) + 1 ))
    if [ $EST_WEEK -gt 18 ]; then
        EST_WEEK=18
    fi
elif [ "$CURRENT_MONTH" -le 2 ]; then
    # January or February - playoffs
    EST_WEEK=19
else
    # Off-season
    EST_WEEK=0
fi

# Query database for data status
# Check if MySQL is running
MYSQL_USER="${MYSQL_USER:-sports_user}"
MYSQL_PASS="${MYSQL_PASSWORD:-}"
MYSQL_DB="${MYSQL_DB:-sports_analytics}"

if docker compose ps mysql 2>/dev/null | grep -q "Up"; then
    echo "2025 NFL Season Data:"
    echo ""
    
    # Get latest week in database
    LATEST_WEEK=$(docker compose exec -T mysql mysql -u "$MYSQL_USER" -p"$MYSQL_PASS" "$MYSQL_DB" -e "SELECT MAX(week) FROM games WHERE season = 2025;" -sN 2>/dev/null || echo "0")
    GAME_COUNT_2025=$(docker compose exec -T mysql mysql -u "$MYSQL_USER" -p"$MYSQL_PASS" "$MYSQL_DB" -e "SELECT COUNT(*) FROM games WHERE season = 2025;" -sN 2>/dev/null || echo "0")
    
    echo "  📅 Estimated Current Week: Week $EST_WEEK"
    echo "  🗄️  Database Latest Week:  Week $LATEST_WEEK"
    
    if [ "$LATEST_WEEK" -ge "$EST_WEEK" ]; then
        echo "  ✅ Status: UP TO DATE"
    else
        WEEKS_BEHIND=$(( EST_WEEK - LATEST_WEEK ))
        echo "  ⚠️  Status: $WEEKS_BEHIND week(s) behind"
    fi
    
    echo ""
    echo "  Games (2025):        $GAME_COUNT_2025"
    
    # Player stats
    PLAYER_STATS_2025=$(docker compose exec -T mysql mysql -u "$MYSQL_USER" -p"$MYSQL_PASS" "$MYSQL_DB" -e "SELECT COUNT(*) FROM player_game_stats pgs JOIN games g ON pgs.game_id = g.game_id WHERE g.season = 2025;" -sN 2>/dev/null || echo "0")
    echo "  Player Stats (2025): $PLAYER_STATS_2025"
    
    # NextGen enrichment
    NEXTGEN_COUNT=$(docker compose exec -T mysql mysql -u "$MYSQL_USER" -p"$MYSQL_PASS" "$MYSQL_DB" -e "SELECT COUNT(*) FROM player_game_stats WHERE air_yards IS NOT NULL;" -sN 2>/dev/null || echo "0")
    NEXTGEN_2025=$(docker compose exec -T mysql mysql -u "$MYSQL_USER" -p"$MYSQL_PASS" "$MYSQL_DB" -e "SELECT COUNT(*) FROM player_game_stats pgs JOIN games g ON pgs.game_id = g.game_id WHERE g.season = 2025 AND pgs.air_yards IS NOT NULL;" -sN 2>/dev/null || echo "0")
    echo "  NextGen Enriched:    $NEXTGEN_COUNT total ($NEXTGEN_2025 in 2025)"
    
    echo ""
    
    # Last update timestamp
    LAST_UPDATE=$(docker compose exec -T mysql mysql -u "$MYSQL_USER" -p"$MYSQL_PASS" "$MYSQL_DB" -e "SELECT MAX(updated_at) FROM games WHERE season = 2025;" -sN 2>/dev/null || echo "N/A")
    echo "  Last Update: $LAST_UPDATE"
else
    echo "❌ MySQL is not running. Run: docker compose up -d mysql"
fi

echo ""

# ============================================================================
# SECTION 3: Recent Activity
# ============================================================================
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📝 RECENT ACTIVITY"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check recent log files
LOG_DIR="$PROJECT_DIR/worker/logs"

if [ -d "$LOG_DIR" ]; then
    echo "Last 5 Updates:"
    echo ""
    
    # Weekly Update
    if [ -f "$LOG_DIR/weekly_update.log" ]; then
        echo "  📊 Weekly ETL:"
        tail -20 "$LOG_DIR/weekly_update.log" | grep "Week [0-9]:" | tail -3 | sed 's/^/      /'
        echo "      (Last run: $(stat -f "%Sm" "$LOG_DIR/weekly_update.log"))"
    fi
    
    echo ""
    
    # NextGen Update
    if [ -f "$LOG_DIR/nextgen_weekly_update.log" ]; then
        echo "  🏈 NextGen Stats:"
        tail -5 "$LOG_DIR/nextgen_weekly_update.log" | grep -E "Enriched:|enrichment complete" | tail -2 | sed 's/^/      /'
        echo "      (Last run: $(stat -f "%Sm" "$LOG_DIR/nextgen_weekly_update.log"))"
    fi
    
    echo ""
    
    # Features
    if [ -f "$LOG_DIR/features.log" ]; then
        echo "  ⚙️  Feature Computation:"
        echo "      (Last run: $(stat -f "%Sm" "$LOG_DIR/features.log"))"
    fi
    
    echo ""
    
    # Betting Stats
    if [ -f "$LOG_DIR/betting_stats.log" ]; then
        echo "  💰 Betting Stats:"
        echo "      (Last run: $(stat -f "%Sm" "$LOG_DIR/betting_stats.log"))"
    fi
fi

echo ""

# ============================================================================
# SECTION 4: Recommendations
# ============================================================================
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "💡 RECOMMENDATIONS"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check if data needs updating
if [ "$LATEST_WEEK" -lt "$EST_WEEK" ]; then
    echo "⚠️  YOUR DATA NEEDS UPDATING!"
    echo ""
    echo "  Current Week: ~$EST_WEEK"
    echo "  Database has: Week $LATEST_WEEK"
    echo ""
    echo "  To update now:"
    echo "    cd worker && python jobs/run_weekly_update.py"
    echo ""
fi

# Check cron status
if ! crontab -l 2>/dev/null | grep -q "tuesday-etl-cron.sh"; then
    echo "⚠️  WEEKLY ETL NOT AUTOMATED"
    echo ""
    echo "  To enable:"
    echo "    ./setup_tuesday_cron.sh"
    echo ""
fi

if ! crontab -l 2>/dev/null | grep -q "nextgen-enrichment-cron.sh"; then
    echo "⚠️  NEXTGEN STATS NOT AUTOMATED"
    echo ""
    echo "  To enable:"
    echo "    ./setup_nextgen_cron.sh"
    echo ""
fi

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📖 For more information:"
echo "   - Weekly ETL:    NFL_2025_SETUP_GUIDE.md"
echo "   - NextGen Stats: NEXTGEN_AUTOMATION_GUIDE.md"
echo "   - Operations:    OPERATIONS.md"
echo ""
echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║                        STATUS CHECK COMPLETE                       ║"
echo "╚════════════════════════════════════════════════════════════════════╝"






