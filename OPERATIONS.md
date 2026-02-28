# Operations Guide

Quick reference for running and managing the Sports Analytics Platform.

## Table of Contents

- [Starting Services](#starting-services)
- [Stopping Services](#stopping-services)
- [Data Management](#data-management)
- [Checking Status](#checking-status)
- [Troubleshooting](#troubleshooting)
- [Automated Updates](#automated-updates)

---

## Starting Services

### Start Website (Frontend)

```bash
./start_web.sh
```

- Runs on: **http://localhost:3000**
- Auto-installs dependencies if needed
- Runs in foreground (Ctrl+C to stop)

### Start API (Backend)

```bash
./start_api.sh
```

- Runs on: **http://localhost:8000**
- API docs: **http://localhost:8000/docs**
- Health check: **http://localhost:8000/healthz**

### Start Both Services

```bash
# Terminal 1
./start_api.sh

# Terminal 2 (new terminal window/tab)
./start_web.sh
```

---

## Stopping Services

### Stop Website

```bash
# If running in foreground
Ctrl+C

# Force kill all Next.js processes
pkill -f "next dev"
```

### Stop API

```bash
# If running in foreground
Ctrl+C

# Force kill API processes
pkill -f "uvicorn"
```

### Stop All Services

```bash
pkill -f "next dev" && pkill -f "uvicorn"
```

---

## Data Management

### Manual Data Fetch (Weekly Update)

Fetches the latest 3-4 weeks of NFL data from ESPN:

```bash
cd "/Users/lechallday/Documents/Sports Analytics Demo2"
PYTHONPATH=$PWD:$PWD/worker python worker/jobs/run_weekly_update.py
```

**What it does:**

- Fetches latest game schedules
- Updates team stats
- Updates player stats (QB, RB, WR, TE)
- Takes ~5-10 minutes

### Compute Betting Statistics

After fetching new data, compute betting stats:

```bash
cd "/Users/lechallday/Documents/Sports Analytics Demo2"
PYTHONPATH=$PWD:$PWD/worker python worker/jobs/compute_betting_stats.py
```

### Full Season Data Load

Load complete historical data for a season:

```bash
cd "/Users/lechallday/Documents/Sports Analytics Demo2"
PYTHONPATH=$PWD:$PWD/worker python worker/jobs/run_2025_initial_load.py
```

**Warning:** This takes 30-60 minutes and makes many API calls.

### Complete ETL Pipeline

Run the full ETL pipeline (all seasons, all data):

```bash
cd "/Users/lechallday/Documents/Sports Analytics Demo2/worker"
PYTHONPATH=$PWD:.. python jobs/run_full_etl.py
```

---

## Checking Status

### Check What's Running

```bash
# Check if website is running
ps aux | grep "next dev" | grep -v grep

# Check if API is running
ps aux | grep "uvicorn" | grep -v grep

# Check website response
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:3000

# Check API response
curl -s http://localhost:8000/healthz
```

### Check Data Status

```bash
cd "/Users/lechallday/Documents/Sports Analytics Demo2"

# Check latest data in database
sqlite3 api/sports_analytics.db "
SELECT
  g.week,
  COUNT(DISTINCT g.game_id) as games,
  COUNT(pgs.id) as player_stats
FROM games g
LEFT JOIN player_game_stats pgs ON g.game_id=pgs.game_id
WHERE g.season=2025
GROUP BY g.week
ORDER BY g.week DESC
LIMIT 5;
"
```

### View Logs

```bash
# Website logs
tail -f web_server.log

# API logs
tail -f api_server.log

# ETL logs
tail -f worker/logs/weekly_update.log

# Cron job logs
tail -f worker/logs/tuesday-cron.log
```

---

## Troubleshooting

### Website Won't Start

```bash
# Clear Next.js cache and restart
cd "/Users/lechallday/Documents/Sports Analytics Demo2/web"
rm -rf .next
cd ..
./start_web.sh
```

### Website Shows Errors

```bash
# Kill and restart with clean cache
pkill -f "next dev"
cd "/Users/lechallday/Documents/Sports Analytics Demo2/web"
rm -rf .next node_modules/.cache
cd ..
./start_web.sh
```

### API Won't Connect

```bash
# Check if API is actually running
curl http://localhost:8000/healthz

# Check if database exists
ls -lh api/sports_analytics.db

# Restart API
pkill -f "uvicorn"
./start_api.sh
```

### Data Fetch Fails

```bash
# Check network connectivity
ping espn.com

# Check rate limiting (wait 1 minute between retries)
# ESPN API: 60 requests per minute

# View detailed error logs
tail -50 worker/logs/weekly_update.log
```

### Port Already in Use

```bash
# Find process using port 3000 (website)
lsof -ti:3000

# Kill process on port 3000
kill -9 $(lsof -ti:3000)

# Find process using port 8000 (API)
lsof -ti:8000

# Kill process on port 8000
kill -9 $(lsof -ti:8000)
```

---

## Automated Updates

### View Cron Schedule

```bash
# Check if Tuesday cron is installed
crontab -l

# Expected output:
# 0 8 * * 2 cd /Users/lechallday/Documents/Sports Analytics Demo2 && ./worker/cron/tuesday-etl-cron.sh >> ./worker/logs/tuesday-cron.log 2>&1
```

**Schedule:** Every Tuesday at 8:00 AM UTC (3:00 AM EST / 4:00 AM EDT)

### Install/Reinstall Cron Job

```bash
cd "/Users/lechallday/Documents/Sports Analytics Demo2"
./setup_tuesday_cron.sh
```

### Remove Cron Job

```bash
# Edit crontab
crontab -e

# Delete the line containing 'tuesday-etl-cron.sh'
# Save and exit
```

### Manual Cron Run (Test)

```bash
cd "/Users/lechallday/Documents/Sports Analytics Demo2"
./worker/cron/tuesday-etl-cron.sh
```

---

## Quick Reference

### Daily Operations

**Start everything:**

```bash
# Terminal 1
./start_api.sh

# Terminal 2
./start_web.sh
```

**Stop everything:**

```bash
pkill -f "next dev" && pkill -f "uvicorn"
```

**Update data manually:**

```bash
PYTHONPATH=$PWD:$PWD/worker python worker/jobs/run_weekly_update.py
```

### Environment Setup

**Project location:**

```
/Users/lechallday/Documents/Sports Analytics Demo2
```

**Services:**

- Website: http://localhost:3000
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs

**Database:**

```
api/sports_analytics.db
```

---

## Need Help?

- **Logs:** Check `*_server.log` and `worker/logs/*.log`
- **Documentation:** See `README.md`, `DEPLOYMENT.md`, `ESPN_PROVIDER_README.md`
- **Database Schema:** See `DATABASE_SCHEMA.md`
- **API Endpoints:** Visit http://localhost:8000/docs (when API is running)

---

## Tips

1. **Always run from project root** - Most commands expect to be run from `/Users/lechallday/Documents/Sports Analytics Demo2`

2. **Wait between data fetches** - ESPN API rate limit is 60 requests/minute

3. **Check logs first** - Most issues can be diagnosed from log files

4. **Tuesday updates are automatic** - Don't manually fetch on Tuesdays unless something fails

5. **Keep API running** - The website needs the API to function

6. **Browser cache** - If website looks wrong, try hard refresh (Cmd+Shift+R)

---

_Last updated: October 19, 2025_
