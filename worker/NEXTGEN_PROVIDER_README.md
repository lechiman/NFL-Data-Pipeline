# NextGen Stats Provider

## ✅ IMPLEMENTED - Using nfl_data_py

The NextGen Stats provider is now fully implemented using the `nfl_data_py` library!

## Overview

This directory contains a NextGen Stats provider implementation for enriching player game statistics with advanced metrics like air yards, yards after catch, separation, and efficiency.

## 🎯 What Was Implemented

### Files Created:

1. **`providers/nextgen_nfldata_provider.py`** - ✅ Working NextGen provider using nfl_data_py
2. **`providers/nextgen_provider.py`** - 🔄 Web scraping attempt (doesn't work - site uses JavaScript)
3. **`jobs/enrich_with_nextgen.py`** - Enrichment job to update existing player stats
4. **`test_nextgen_provider.py`** - Test script to validate provider functionality

### Features:

- ✅ **NextGenProvider class** with methods for:
  - Snap counts (total snaps, snap percentage by position)
  - Receiving stats (routes, air yards, YAC, target separation)
  - Rushing stats (carries, yards after contact, expected yards)
  - Combined data fetching
- ✅ **Enrichment job** that:
  - Fetches NextGen data for specific weeks/seasons
  - Matches players by name and team
  - Updates `player_game_stats` table with advanced metrics
  - Handles errors gracefully with logging
- ✅ **Test script** with comprehensive validation:
  - Tests all data fetching methods
  - Validates rate limiting
  - Displays sample data
  - Reports test results

## ⚠️ Current Limitation

**The NFL NextGen API requires authentication** and is not publicly accessible without credentials.

When tested, the API returns `401 Unauthorized` errors:

```
https://api.nfl.com/v3/shield/stats/snaps/2024/week/7
https://api.nfl.com/v3/shield/stats/receiving/2024/week/7
https://api.nfl.com/v3/shield/stats/rushing/2024/week/7
```

### What You Need for Official API Access:

1. NFL API credentials (client_id, client_secret)
2. OAuth2 authentication flow
3. Proper authorization headers in requests

## 🔄 Alternative Approaches

Since the official API is restricted, consider these alternatives:

### Option 1: Web Scraping NFL.com NextGen Stats

Scrape data from: https://nextgenstats.nfl.com/stats/

**Pros:**

- Free and publicly accessible
- Official NFL data
- Updated regularly

**Cons:**

- Requires HTML parsing (less stable than API)
- Rate limiting concerns
- May violate Terms of Service

**Implementation sketch:**

```python
import requests
from bs4 import BeautifulSoup

def scrape_nextgen_receiving(season, week):
    url = f"https://nextgenstats.nfl.com/stats/receiving/{season}/REG/{week}"
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    # Parse table data...
```

### Option 2: nfl_data_py Library

Use the community-maintained `nfl_data_py` package:

```bash
pip install nfl_data_py
```

```python
import nfl_data_py as nfl

# Get NextGen stats
nextgen_stats = nfl.import_nextgen_stats()
```

**Pros:**

- Free and actively maintained
- Includes NextGen data
- Easy to use

**Cons:**

- Depends on external library
- May not have real-time data
- Limited historical coverage

### Option 3: Pro Football Reference

Scrape advanced stats from Pro Football Reference (already implemented in this project):

```python
from worker.providers.pfr_provider import PFRProvider

provider = PFRProvider()
# PFR has some advanced metrics, though not as comprehensive as NextGen
```

**Pros:**

- Already integrated
- Reliable and well-structured
- Historical data available

**Cons:**

- Not true NextGen Stats
- Fewer advanced metrics
- Rate limiting required

## 📊 Database Schema

The following fields in `player_game_stats` are designed for NextGen enrichment:

```sql
-- General stats
snap_share FLOAT,  -- Percentage of snaps played

-- Receiving stats
routes INTEGER,  -- Routes run
air_yards INTEGER,  -- Intended depth of target
yards_after_catch INTEGER,  -- YAC

-- Rushing stats
yards_after_contact INTEGER,  -- Yards after first contact
```

## 🚀 Usage

### Testing the Provider (will show auth errors with current implementation):

```bash
cd worker
python3 test_nextgen_provider.py --season 2024 --week 7 --quick
```

### Running Enrichment Job (once API access is resolved):

```bash
# Enrich specific week
python3 jobs/enrich_with_nextgen.py --season 2024 --week 7

# Enrich entire season
python3 jobs/enrich_with_nextgen.py --season 2024

# Enrich all configured seasons
python3 jobs/enrich_with_nextgen.py --all
```

### Using in Code:

```python
from worker.providers.nextgen_provider import NextGenProvider

# Initialize provider
provider = NextGenProvider(requests_per_minute=60)

# Fetch data (requires API credentials)
snap_data = provider.get_snap_counts(2024, 1)
receiving = provider.get_receiving_nextgen_stats(2024, 1)
rushing = provider.get_rushing_nextgen_stats(2024, 1)

# Get all data at once
all_data = provider.get_all_nextgen_data(2024, 1)
```

## 🔧 Integrating into ETL Pipeline

Once you have working NextGen data access, integrate into your ETL pipeline:

```python
# In worker/pipeline/etl_pipeline.py

from worker.jobs.enrich_with_nextgen import enrich_season_week

# After loading player stats
self.loader.load_player_game_stats(stats)

# Enrich with NextGen
try:
    enrich_season_week(season, week, session, logger)
except Exception as e:
    logger.warning(f"Could not enrich with NextGen: {e}")
```

## 📝 Next Steps

To fully implement NextGen Stats enrichment:

1. **Obtain API Credentials** (if pursuing official API route)

   - Contact NFL Developer Relations
   - Set up OAuth2 authentication
   - Add credentials to environment variables

2. **OR Implement Web Scraping** (recommended for free access)

   - Update `nextgen_provider.py` to scrape NFL.com
   - Add BeautifulSoup4 to requirements.txt
   - Implement robust HTML parsing
   - Add error handling for page structure changes

3. **OR Use nfl_data_py**

   - Add `nfl_data_py` to requirements.txt
   - Create wrapper around library
   - Map data to our schema

4. **Test Thoroughly**

   - Validate data accuracy
   - Ensure player matching works correctly
   - Test with multiple weeks/seasons

5. **Integrate into Production**
   - Add to weekly ETL cron jobs
   - Set up monitoring and alerts
   - Document data refresh schedule

## 📚 Resources

- [NFL NextGen Stats Website](https://nextgenstats.nfl.com/)
- [nfl_data_py GitHub](https://github.com/cooperdff/nfl_data_py)
- [Pro Football Reference](https://www.pro-football-reference.com/)
- [NFL API Documentation (if available)](https://api.nfl.com/)

## 🤝 Contributing

If you successfully implement working NextGen Stats access:

1. Update `nextgen_provider.py` with your implementation
2. Update this README with setup instructions
3. Add any new dependencies to `requirements.txt`
4. Test thoroughly and document any limitations

## ⚖️ Legal Considerations

When scraping or accessing NFL data:

- Review and comply with Terms of Service
- Respect rate limits to avoid being blocked
- Don't use for commercial purposes without proper licensing
- Consider caching data to minimize requests
- Attribute data sources appropriately

---

**Status:** ✅ Provider structure implemented | ⚠️ API access requires authentication | 🔄 Alternative implementations recommended
