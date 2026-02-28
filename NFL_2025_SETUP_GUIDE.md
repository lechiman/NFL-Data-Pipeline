# 2025 NFL Season Data Setup Guide

This guide will help you add 2025 NFL season stats to your database and set up automated weekly updates every Tuesday at 3:00 AM Eastern Time.

## What's Been Configured

✅ **Worker Configuration Updated**
- Added 2025 to `SEASONS_TO_PULL` in `worker/config.py`
- System will now fetch 2025 NFL season data

✅ **Weekly Update Job Enhanced**
- Improved season detection logic for 2025
- Better handling of regular season vs playoffs
- Correct season year determination (Jan-Feb count as previous year's season)

✅ **Tuesday Cron Job Created**
- New script: `worker/cron/tuesday-etl-cron.sh`
- Runs weekly updates, feature computation, and data verification
- Automated setup script: `setup_tuesday_cron.sh`

✅ **Initial 2025 Data Loader**
- New script: `worker/jobs/run_2025_initial_load.py`
- Loads all available 2025 season data into database

## Step 1: Initial 2025 Data Load

First, populate your database with the 2025 NFL season data:

```bash
cd worker
python jobs/run_2025_initial_load.py
```

This will:
- Fetch 2025 teams from ESPN API
- Fetch 2025 players and rosters
- Fetch game schedules (all weeks)
- Fetch team game statistics
- Fetch player game statistics (QB, RB, WR, TE)
- Load everything into your database

**Expected duration:** 10-30 minutes depending on how many weeks have been played

Monitor progress:
```bash
tail -f worker/logs/2025_initial_load.log
```

## Step 2: Set Up Tuesday 3 AM ET Automation

Run the automated setup script:

```bash
./setup_tuesday_cron.sh
```

This will:
- Configure a cron job to run every Tuesday at 3 AM Eastern Time
- Set up logging to `worker/logs/tuesday-cron.log`
- Display the cron schedule for verification

### Manual Cron Setup (Alternative)

If you prefer to set it up manually:

```bash
# Edit your crontab
crontab -e

# Add this line for 3 AM EST (8 AM UTC):
0 8 * * 2 cd /Users/lechallday/Documents/Sports\ Analytics\ Demo2 && worker/cron/tuesday-etl-cron.sh >> worker/logs/tuesday-cron.log 2>&1
```

**Important Note about Timezones:**
- Cron uses UTC time by default
- 8 AM UTC = 3 AM EST (Eastern Standard Time, Nov-Mar)
- 8 AM UTC = 4 AM EDT (Eastern Daylight Time, Mar-Nov)
- For year-round 3 AM ET, you may need to adjust or use a timezone-aware scheduler

## Step 3: Verify Setup

Check that everything is working:

```bash
# View your cron jobs
crontab -l

# Test the cron script manually
./worker/cron/tuesday-etl-cron.sh

# Check the logs
tail -f worker/logs/tuesday-cron.log
```

## What Happens Every Tuesday at 3 AM

The automated job will:

1. **Update Recent Weeks**
   - Fetches the last 3 weeks of data (configurable)
   - Updates scores, stats, and schedules
   - Handles both regular season and playoffs

2. **Compute Features**
   - Rolling statistics (last 3, 5, 10 games)
   - Opponent strength ratings
   - Team efficiency metrics
   - Trend analysis
   - Usage metrics

3. **Compute Betting Statistics**
   - Spreads and over/under calculations
   - Historical performance metrics
   - Player prop trends

4. **Refresh Views**
   - Updates materialized database views
   - Ensures frontend has latest data

5. **Verify Data**
   - Checks data integrity
   - Logs any issues
   - Validates row counts and relationships

## Monitoring & Logs

### View Cron Logs
```bash
# See latest cron run
tail -50 worker/logs/tuesday-cron.log

# Watch live updates
tail -f worker/logs/tuesday-cron.log
```

### View Weekly Update Logs
```bash
# See detailed ETL logs
tail -100 worker/logs/weekly_update.log

# View feature computation
tail -50 worker/logs/features.log

# View betting stats computation
tail -50 worker/logs/betting_stats.log
```

### Check Database
```bash
# Open SQLite shell
sqlite3 api/sports_analytics.db

# Check recent ingestion runs
SELECT 
  source, 
  status, 
  run_started_at, 
  items,
  error_message
FROM ingestion_log
ORDER BY run_started_at DESC
LIMIT 10;

# Check 2025 data
SELECT COUNT(*) as total_games
FROM games
WHERE season = 2025;

SELECT COUNT(*) as total_player_stats
FROM player_game_stats pgs
JOIN games g ON pgs.game_id = g.game_id
WHERE g.season = 2025;
```

## Manual Updates

If you need to manually update data between scheduled runs:

```bash
# Run weekly update manually
cd worker
python jobs/run_weekly_update.py

# Run full 2025 season refresh
python jobs/run_2025_initial_load.py

# Compute features only
python jobs/compute_features_job.py

# Refresh views only
python jobs/refresh_views_job.py
```

## Configuration Options

Edit `worker/config.py` to customize:

```python
# Update more or fewer recent weeks
CACHE_RECENT_WEEKS = 3  # Default: last 3 weeks

# Adjust rate limiting (be respectful to ESPN)
REQUESTS_PER_MINUTE = 60  # Default: 60 requests/min
REQUEST_DELAY = 3  # Seconds between requests

# Add more seasons
SEASONS_TO_PULL = [2022, 2023, 2024, 2025]
```

## Troubleshooting

### Cron job not running?
```bash
# Check cron service is running
pgrep cron

# Check system logs (macOS)
log show --predicate 'eventMessage contains "cron"' --last 1h

# Check system logs (Linux)
grep CRON /var/log/syslog
```

### No data being fetched?
```bash
# Test ESPN provider manually
cd worker
python test_espn_provider.py

# Check week detection
python -c "from jobs.run_weekly_update import get_current_week; print(f'Current week: {get_current_week()}')"
```

### Database errors?
```bash
# Verify database schema
python jobs/verify_data.py

# Check database size and tables
ls -lh api/sports_analytics.db
sqlite3 api/sports_analytics.db ".tables"
```

## Data Source Information

Your system uses **ESPN Hidden API** for real NFL data:

- **No API key required** - Free public API
- **Real-time data** - Updates as games finish
- **Comprehensive stats** - Passing, rushing, receiving, team stats
- **Rate limits** - Respectful 60 requests/minute
- **Reliability** - Powers ESPN.com website

**Data Available:**
- ✅ Game schedules and scores
- ✅ Team statistics
- ✅ Player statistics (QB, RB, WR, TE)
- ✅ Basic game metrics
- ❌ Advanced metrics (snap counts, routes, PFF grades) - not available

## Next Steps

After setting up 2025 data:

1. **Verify in Web App**
   - Start web server: `npm run dev` (from `web/` directory)
   - Check that 2025 data appears in browse/players/teams
   - Verify betting page shows 2025 games

2. **Set Up Monitoring**
   - Consider adding email/Slack alerts for failed cron jobs
   - Set up log rotation to manage log file sizes
   - Monitor database growth

3. **Optional Enhancements**
   - Add more seasons to historical data
   - Implement machine learning predictions
   - Add more advanced analytics

## Support

If you encounter issues:

1. Check logs: `worker/logs/`
2. Verify ESPN API is accessible: `curl https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams`
3. Test manual ETL run: `python worker/jobs/run_weekly_update.py`
4. Check database integrity: `python worker/jobs/verify_data.py`

## Summary

You now have:
- ✅ 2025 NFL season data in your database
- ✅ Automated weekly updates every Tuesday at 3 AM ET
- ✅ Feature computation and betting stats
- ✅ Comprehensive logging and monitoring
- ✅ Data verification and integrity checks

Your sports analytics platform is ready for the 2025 NFL season! 🏈







