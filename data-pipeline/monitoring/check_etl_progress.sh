#!/bin/bash
# ETL Progress Monitor

echo "================================================"
echo "  ETL PROGRESS MONITOR"
echo "================================================"
echo ""

# Check if ETL is running
if ps aux | grep "run_full_etl" | grep -v grep > /dev/null; then
    echo "✓ ETL Process: RUNNING"
    ps aux | grep "run_full_etl" | grep -v grep | awk '{print "  PID:", $2, "| CPU:", $3"%", "| Memory:", $4"%"}'
else
    echo "✗ ETL Process: NOT RUNNING"
fi

echo ""
echo "Database Record Counts:"
echo "------------------------"
cd "$(dirname "$0")"

# Check if MySQL is running
MYSQL_USER="${MYSQL_USER:-sports_user}"
MYSQL_PASS="${MYSQL_PASSWORD:-}"
MYSQL_DB="${MYSQL_DB:-sports_analytics}"

if docker compose ps mysql 2>/dev/null | grep -q "Up"; then
    docker compose exec -T mysql mysql -u "$MYSQL_USER" -p"$MYSQL_PASS" "$MYSQL_DB" -e "
        SELECT '  Teams:        ', LPAD(COUNT(*), 5, ' ') FROM teams
        UNION ALL SELECT '  Players:      ', LPAD(COUNT(*), 5, ' ') FROM players
        UNION ALL SELECT '  Games:        ', LPAD(COUNT(*), 5, ' ') FROM games
        UNION ALL SELECT '  Team Stats:   ', LPAD(COUNT(*), 5, ' ') FROM team_game_stats
        UNION ALL SELECT '  Player Stats: ', LPAD(COUNT(*), 5, ' ') FROM player_game_stats;
    " -sN 2>/dev/null || echo "  ⚠️  Could not connect to MySQL"
else
    echo "  ❌ MySQL is not running. Run: docker compose up -d mysql"
fi

echo ""
echo "Latest Log Entries:"
echo "------------------------"
tail -5 worker/logs/full_etl.log 2>/dev/null || tail -5 worker/logs/weekly_update.log 2>/dev/null || echo "  No log file found"

echo ""
echo "================================================"
echo "Run this script anytime: ./check_etl_progress.sh"
echo "================================================"

