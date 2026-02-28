# NextGen Stats - Quick Start & Automation

## ✅ Status: IMPLEMENTED & WORKING

**Enriched:** 2,207 player-game records (2024: 1,599 | 2025: 608)  
**Fields:** `air_yards`, `yards_after_catch`  
**Provider:** `nfl_data_py` library

---

## 🚀 Quick Start

### Manual Update (Current)

```bash
# Update 2025 season
python3 enrich_nextgen_standalone.py --season 2025

# Update 2024 season
python3 enrich_nextgen_standalone.py --season 2024
```

---

## 🔄 Making Updates Automatic

Currently, NextGen Stats updates are **MANUAL**. Here's how to make them automatic:

---

## Option 1: Cron Job (Recommended) ⏰

### Quick Setup

Run this command:

```bash
./setup_nextgen_cron.sh
```

This will:

- ✅ Set up weekly updates every Tuesday at 3 AM
- ✅ Log all updates to `worker/logs/nextgen_weekly_update.log`
- ✅ Update 2025 season automatically

### Manual Cron Setup

If you prefer to set it up manually:

```bash
# Edit crontab
crontab -e

# Add this line (updates every Tuesday at 3 AM)
0 3 * * 2 cd /Users/lechallday/Documents/Sports\ Analytics\ Demo2 && bash worker/cron/nextgen-enrichment-cron.sh
```

### Verify Cron Job

```bash
# List current cron jobs
crontab -l

# Check logs
tail -f worker/logs/nextgen_weekly_update.log
```

---

## Option 2: Integrate into Existing ETL Pipeline 🔧

Add to your weekly ETL job:

### File: `worker/jobs/run_weekly_update.py`

Add this at the end:

```python
# After your existing ETL...

# Enrich with NextGen Stats
try:
    import subprocess
    logger.info("Enriching with NextGen Stats...")

    result = subprocess.run(
        ["python3", "enrich_nextgen_standalone.py", "--season", "2025"],
        capture_output=True,
        text=True,
        cwd="/Users/lechallday/Documents/Sports Analytics Demo2"
    )

    if result.returncode == 0:
        logger.info(f"✅ NextGen enrichment complete: {result.stdout}")
    else:
        logger.error(f"❌ NextGen enrichment failed: {result.stderr}")

except Exception as e:
    logger.error(f"Error enriching NextGen: {e}")
```

---

## Option 3: Manual Schedule (Simple) 📅

If you prefer to run manually on a schedule:

**Every Tuesday morning:**

```bash
cd /Users/lechallday/Documents/Sports\ Analytics\ Demo2
python3 enrich_nextgen_standalone.py --season 2025
```

Set a calendar reminder or use a task management tool.

---

## 📊 What Gets Updated Automatically

### With Automation:

- ✅ **2025 season** updates weekly with latest NextGen data
- ✅ **Air yards** refreshed for all new games
- ✅ **Yards after catch** refreshed for all new games
- ✅ Automatic logging of results

### Frequency Recommendations:

| Season          | Update Frequency | Reasoning                      |
| --------------- | ---------------- | ------------------------------ |
| 2025 (current)  | **Weekly**       | New games every week           |
| 2024 (complete) | Once or never    | Season finished, data stable   |
| 2023 and older  | Never            | Historical data doesn't change |

---

## 🔍 Monitoring

### Check if automation is working:

```bash
# View recent updates
tail -20 worker/logs/nextgen_weekly_update.log

# Check when it last ran
ls -lh worker/logs/nextgen_weekly_update.log

# Verify data is updating
sqlite3 api/sports_analytics.db "
    SELECT
        MAX(updated_at) as last_update,
        COUNT(*) as total_records
    FROM player_game_stats
    WHERE air_yards IS NOT NULL;
"
```

### Expected behavior:

Every Tuesday morning, you should see:

```
✅ Enriched XXX records for 2025 season
```

---

## ⚙️ Configuration

### Change Update Schedule

Edit the cron expression:

| Schedule             | Cron Expression | Description           |
| -------------------- | --------------- | --------------------- |
| Every Tuesday 3 AM   | `0 3 * * 2`     | Default (recommended) |
| Every Monday 2 AM    | `0 2 * * 1`     | Earlier in week       |
| Every Wednesday 4 AM | `0 4 * * 3`     | Mid-week              |
| Daily at midnight    | `0 0 * * *`     | Overkill but possible |

### Change Target Season

Edit `worker/cron/nextgen-enrichment-cron.sh`:

```bash
# Update current season
python3 enrich_nextgen_standalone.py --season 2025

# Or update multiple seasons
python3 enrich_nextgen_standalone.py --season 2024
python3 enrich_nextgen_standalone.py --season 2025
```

---

## 🛠️ Troubleshooting

### Cron job not running?

```bash
# Check cron service is running (macOS)
sudo launchctl list | grep cron

# Check system logs
grep CRON /var/log/system.log | tail -20

# Test the script manually
bash worker/cron/nextgen-enrichment-cron.sh
```

### No data being updated?

```bash
# Run with verbose output
python3 enrich_nextgen_standalone.py --season 2025

# Check if nfl_data_py has new data
python3 -c "
import nfl_data_py as nfl
df = nfl.import_ngs_data('receiving', [2025])
print(f'Available: {len(df)} players')
"
```

### Permission errors?

```bash
# Ensure scripts are executable
chmod +x worker/cron/nextgen-enrichment-cron.sh
chmod +x enrich_nextgen_standalone.py

# Ensure log directory exists
mkdir -p worker/logs
chmod 755 worker/logs
```

---

## 📝 Best Practices

### 1. **Run After Main ETL**

- Main ETL loads game data (Sunday/Monday nights)
- NextGen enrichment runs Tuesday morning
- This ensures new games are enriched

### 2. **Monitor Logs**

```bash
# Add to your monitoring
tail -f worker/logs/nextgen_weekly_update.log
```

### 3. **Alert on Failures**

Add to cron script:

```bash
# Send email on failure (optional)
if [ $? -ne 0 ]; then
    echo "NextGen enrichment failed" | mail -s "Alert: NextGen Failed" you@example.com
fi
```

### 4. **Keep Historical Logs**

Logs rotate automatically, but you can archive:

```bash
# Archive old logs monthly
tar -czf logs/archive/nextgen_$(date +%Y%m).tar.gz logs/nextgen_weekly_update.log
```

---

## 🎯 Summary

### Current State: ❌ Manual

```bash
# You must run this manually
python3 enrich_nextgen_standalone.py --season 2025
```

### After Setup: ✅ Automatic

```bash
# Runs automatically every Tuesday at 3 AM
# No action needed!
```

---

## 🚀 Quick Start

**To enable automation now:**

```bash
# 1. Run setup script
./setup_nextgen_cron.sh

# 2. Verify it's scheduled
crontab -l

# 3. Done! Updates happen automatically
```

**To test it works:**

```bash
# Run manually first
bash worker/cron/nextgen-enrichment-cron.sh

# Check logs
cat worker/logs/nextgen_weekly_update.log
```

---

## 📞 Need Help?

- **Files created:**
  - `setup_nextgen_cron.sh` - Automation setup script
  - `worker/cron/nextgen-enrichment-cron.sh` - Weekly update script
- **Logs location:**

  - `worker/logs/nextgen_weekly_update.log`

- **Manual fallback:**
  - `python3 enrich_nextgen_standalone.py --season 2025`

---

**Current Status:** ⏳ Manual (run `./setup_nextgen_cron.sh` to enable automation)
