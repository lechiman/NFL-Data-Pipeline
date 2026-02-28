# PFR Provider Usage Guide

## Overview

The `PFRProvider` class is a complete implementation of the `BaseProvider` interface for scraping data from Pro Football Reference (pro-football-reference.com).

## Quick Start

### 1. Basic Usage

```python
from worker.providers.pfr_provider import PFRProvider

# Initialize provider
provider = PFRProvider(requests_per_minute=20)

# Scrape teams for 2024 season
teams = provider.get_teams(2024)

# Scrape schedule for Week 1
games = provider.get_schedule(2024, week=1)

# Scrape players
players = provider.get_players(2024)

# Scrape player stats for Week 1 QBs
qb_stats = provider.get_player_game_stats(2024, week=1, position='QB')
```

### 2. Run Test Script

Test the provider before using in production:

```bash
cd worker
python test_pfr_provider.py
```

This will:
- Scrape teams for 2024
- Scrape Week 1 schedule
- Scrape fantasy players
- Scrape player stats (QB, RB, WR)
- Show sample data

### 3. Use in ETL Pipeline

Replace the mock provider in your ETL jobs:

```python
# worker/jobs/run_full_etl.py

from worker.providers.pfr_provider import PFRProvider
from worker.pipeline.etl_pipeline import ETLPipeline

# Initialize with PFR provider instead of mock
provider = PFRProvider(requests_per_minute=20)
pipeline = ETLPipeline(provider)

# Run ETL
seasons = [2022, 2023, 2024]
for season in seasons:
    print(f"Processing season {season}...")
    pipeline.run_full_season_etl(season)
```

## Features

### ✅ Implemented

- **Teams** - Scrapes all 32 NFL teams with conference/division
- **Schedule** - Scrapes full season schedule (18 weeks + playoffs)
- **Players** - Scrapes fantasy-relevant players with physical stats
- **Player Stats** - Weekly stats for QB/RB/WR/TE positions
- **Team Stats** - Team-level game statistics from boxscores
- **Fantasy Points** - Auto-calculates PPR/Half-PPR/Standard scoring
- **Rate Limiting** - Respects 20 requests/minute default
- **Error Handling** - Graceful fallbacks for missing data
- **Caching** - Maintains ID cache for consistency

### ⚠️ Limitations

Fields **NOT available** on PFR (will be `None`):
- `snap_share` - Need Pro Football Focus (PFF)
- `routes` - Need PFF or NextGen Stats
- `air_yards` - Need NextGen Stats
- `yards_after_contact` - Need PFF
- `yards_after_catch` - Partially available
- Red zone details - Limited data

### 📊 Data Quality

**High Quality:**
- Core stats (yards, TDs, attempts)
- Team stats (plays, yards, conversions)
- Schedule and game info

**Medium Quality:**
- Physical stats (height/weight on roster pages only)
- Weather data (sparse on PFR)
- Venue info (requires extra scraping)

**Low Quality / Not Available:**
- Advanced metrics (see Limitations above)
- Real-time / in-game data

## API Reference

### Initialize Provider

```python
provider = PFRProvider(requests_per_minute=20)
```

**Parameters:**
- `requests_per_minute` (int): Rate limit (default 20)

### get_teams(season)

Scrape team data for a season.

```python
teams = provider.get_teams(2024)
```

**Returns:** List of dicts with:
- `team_id` (int): Unique team identifier
- `name` (str): "Kansas City Chiefs"
- `abbr` (str): "KC"
- `conference` (str): "AFC" or "NFC"
- `division` (str): "West", "East", "North", "South"

### get_players(season, team_abbr=None)

Scrape player roster data.

```python
# All fantasy-relevant players
players = provider.get_players(2024)

# Specific team roster
kc_players = provider.get_players(2024, team_abbr='KC')
```

**Returns:** List of dicts with:
- `player_id` (int): Unique player identifier
- `team_id` (int): Current team
- `position` (str): "QB", "RB", "WR", "TE", etc.
- `name` (str): Player name
- `age` (int): Age
- `height` (int): Height in inches (if available)
- `weight` (int): Weight in pounds (if available)
- `rookie_year` (int): Year entered league (if available)
- `status` (str): "Active"

### get_schedule(season, week=None)

Scrape game schedule.

```python
# Full season
all_games = provider.get_schedule(2024)

# Specific week
week_1 = provider.get_schedule(2024, week=1)
```

**Returns:** List of dicts with:
- `game_id` (int): Unique game identifier
- `season` (int): Season year
- `week` (int): Week number (1-22)
- `kickoff_datetime` (datetime): Game start time
- `home_team_id` (int): Home team
- `away_team_id` (int): Away team
- `venue` (str): Stadium (if scraped from boxscore)
- `weather_json` (dict): Weather conditions (limited)

### get_team_game_stats(season, week=None, game_id=None)

Scrape team-level game statistics.

```python
# All Week 1 games
week_1_stats = provider.get_team_game_stats(2024, week=1)

# Specific game
game_stats = provider.get_team_game_stats(2024, game_id=202409050)
```

**Returns:** List of dicts with:
- `game_id` (int): Game identifier
- `team_id` (int): Team identifier
- `points` (int): Points scored
- `plays` (int): Total plays
- `yards` (int): Total yards
- `pass_attempts` (int): Pass attempts
- `rush_attempts` (int): Rush attempts
- `pass_rate` (float): Pass percentage
- `pace` (float): Plays per minute
- `turnovers` (int): Total turnovers
- `third_down_attempts` (int): 3rd down tries
- `third_down_conversions` (int): 3rd down conversions
- `fourth_down_attempts` (int): 4th down tries
- `fourth_down_conversions` (int): 4th down conversions
- `time_of_possession` (int): Time in seconds
- `penalties` (int): Number of penalties
- `penalty_yards` (int): Penalty yards
- And more...

### get_player_game_stats(season, week=None, position=None, player_id=None)

Scrape player-level game statistics.

```python
# Week 1 QBs
qb_stats = provider.get_player_game_stats(2024, week=1, position='QB')

# Week 1 RBs
rb_stats = provider.get_player_game_stats(2024, week=1, position='RB')

# Week 1 WRs/TEs
wr_stats = provider.get_player_game_stats(2024, week=1, position='WR')

# Specific player (by player_id)
player_stats = provider.get_player_game_stats(2024, player_id=12345)
```

**Returns:** List of dicts with 40+ fields including:

**Passing:**
- `pass_att`, `pass_cmp`, `pass_yards`, `pass_td`, `ints`
- `sacks`, `sack_yards`

**Rushing:**
- `carries`, `rush_yards`, `rush_td`

**Receiving:**
- `targets`, `receptions`, `rec_yards`, `rec_td`

**Fantasy:**
- `fantasy_points_ppr`
- `fantasy_points_half_ppr`
- `fantasy_points_standard`

**Note:** Many advanced fields will be `None` (see Limitations)

## Rate Limiting & Best Practices

### Rate Limits

Default: **20 requests per minute**

The provider automatically:
- Waits between requests
- Implements exponential backoff on errors
- Retries failed requests (3 attempts)

### Best Practices

1. **Start Small**: Test with one week before scraping full seasons
2. **Cache Results**: Save scraped data to avoid re-scraping
3. **Scrape Off-Peak**: Run during low-traffic times
4. **Monitor Errors**: Log and handle failures gracefully
5. **Respect ToS**: Review PFR's Terms of Service

### Example: Scrape with Caching

```python
import json
import os
from datetime import datetime

def scrape_with_cache(provider, season, week):
    """Scrape data with file-based caching."""
    cache_file = f"cache/week_{season}_{week}.json"
    
    # Check cache
    if os.path.exists(cache_file):
        print(f"Loading from cache: {cache_file}")
        with open(cache_file, 'r') as f:
            return json.load(f)
    
    # Scrape fresh data
    print(f"Scraping week {week}...")
    data = {
        'schedule': provider.get_schedule(season, week),
        'qb_stats': provider.get_player_game_stats(season, week, 'QB'),
        'rb_stats': provider.get_player_game_stats(season, week, 'RB'),
        'wr_stats': provider.get_player_game_stats(season, week, 'WR'),
    }
    
    # Save to cache
    os.makedirs('cache', exist_ok=True)
    with open(cache_file, 'w') as f:
        json.dump(data, f, default=str)
    
    return data
```

## Error Handling

### Common Errors

**RequestException:**
```python
try:
    teams = provider.get_teams(2024)
except requests.RequestException as e:
    print(f"Failed to fetch data: {e}")
    # Retry or log error
```

**No Data Found:**
```python
games = provider.get_schedule(2024, week=99)  # Invalid week
# Returns empty list []
```

**Missing Table:**
```python
# If PFR changes HTML structure
stats = provider.get_player_game_stats(2024, week=1, position='QB')
# May return empty list if table not found
```

### Robust Error Handling

```python
import logging

logger = logging.getLogger(__name__)

def safe_scrape(provider, season, week):
    """Scrape with comprehensive error handling."""
    try:
        data = provider.get_player_game_stats(season, week, 'QB')
        
        if not data:
            logger.warning(f"No data found for {season} Week {week}")
            return None
        
        logger.info(f"Scraped {len(data)} QB stats")
        return data
        
    except requests.RequestException as e:
        logger.error(f"Network error: {e}")
        return None
        
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return None
```

## Integration with ETL Pipeline

### Replace Mock Provider

In `worker/jobs/run_full_etl.py`:

```python
# OLD:
from worker.providers.mock_provider import MockProvider
provider = MockProvider()

# NEW:
from worker.providers.pfr_provider import PFRProvider
provider = PFRProvider(requests_per_minute=20)
```

### Weekly Update Job

```python
# worker/jobs/run_weekly_update.py

from worker.providers.pfr_provider import PFRProvider
from worker.pipeline.etl_pipeline import ETLPipeline
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    """Update stats for current week."""
    provider = PFRProvider(requests_per_minute=20)
    pipeline = ETLPipeline(provider)
    
    # Determine current week (you'd calculate this properly)
    season = 2024
    current_week = 5
    
    logger.info(f"Updating {season} Week {current_week}")
    
    try:
        # Update schedule
        games = provider.get_schedule(season, current_week)
        pipeline.load_schedule(games)
        
        # Update player stats
        for position in ['QB', 'RB', 'WR', 'TE']:
            stats = provider.get_player_game_stats(season, current_week, position)
            pipeline.load_player_stats(stats)
        
        logger.info("Weekly update complete")
        
    except Exception as e:
        logger.error(f"Weekly update failed: {e}", exc_info=True)
        raise

if __name__ == '__main__':
    main()
```

## Troubleshooting

### Issue: Slow Scraping

**Cause:** Rate limiting (3 seconds between requests)

**Solution:**
- This is intentional to be respectful
- Scrape during off-hours
- Cache results to avoid re-scraping
- Consider paid API for production

### Issue: Empty Results

**Possible Causes:**
1. Invalid season/week combination
2. PFR HTML structure changed
3. Network issues
4. Rate limit exceeded

**Debug Steps:**
```python
# Enable debug logging
logging.basicConfig(level=logging.DEBUG)

# Check specific URL manually
url = "https://www.pro-football-reference.com/years/2024/games.htm"
response = requests.get(url)
print(response.status_code)  # Should be 200
```

### Issue: Missing Advanced Stats

**Cause:** PFR doesn't have snap share, routes, etc.

**Solution:**
- Accept `None` values for unavailable fields
- Use PFF or NextGen Stats for advanced metrics
- Focus on core stats that drive 80% of decisions

### Issue: Team/Player ID Mismatches

**Cause:** Different IDs between scraping runs

**Solution:**
- Provider uses consistent hash-based IDs
- IDs are cached per session
- For persistent IDs, maintain mapping table in database

## Production Checklist

Before using in production:

- [ ] Test with one week of data
- [ ] Verify fantasy point calculations
- [ ] Set up error logging and monitoring
- [ ] Implement caching strategy
- [ ] Review PFR Terms of Service
- [ ] Set appropriate rate limits
- [ ] Add retry logic for network failures
- [ ] Monitor for HTML structure changes
- [ ] Set up alerts for scraping failures
- [ ] Document any customizations made

## Advanced Usage

### Custom Rate Limiting

```python
# Slower rate for production
provider = PFRProvider(requests_per_minute=10)

# Faster rate for testing (be careful!)
provider = PFRProvider(requests_per_minute=30)
```

### Extending the Provider

```python
class CustomPFRProvider(PFRProvider):
    """Extended provider with custom features."""
    
    def get_injury_report(self, season, week):
        """Add injury report scraping."""
        url = f"{self.base_url}/years/{season}/week_{week}_injuries.htm"
        html = self._fetch(url)
        # Parse injury data
        return injuries
```

### Combining with Other Providers

```python
from worker.providers.pfr_provider import PFRProvider
from worker.providers.nextgen_provider import NextGenProvider

# Use PFR for core stats
pfr = PFRProvider()
core_stats = pfr.get_player_game_stats(2024, week=1, position='WR')

# Use NextGen for advanced stats
nextgen = NextGenProvider()
advanced_stats = nextgen.get_air_yards(2024, week=1)

# Merge data
for stat in core_stats:
    player_id = stat['player_id']
    if player_id in advanced_stats:
        stat['air_yards'] = advanced_stats[player_id]['air_yards']
```

## Support

For issues or questions:
1. Check the [PFR_SCRAPING_GUIDE.md](../PFR_SCRAPING_GUIDE.md) for detailed field mappings
2. Review PFR's HTML structure in browser DevTools
3. Enable debug logging to see what's being scraped
4. Test with the `test_pfr_provider.py` script

## Legal Notice

This scraper is for educational and personal use. When using in production:
- Review Pro Football Reference's Terms of Service
- Respect rate limits and robots.txt
- Credit PFR as your data source
- Consider official data partnerships for commercial use
- Use paid APIs (SportRadar, Stats Perform) for production apps

---

**Happy Scraping! 🏈**

