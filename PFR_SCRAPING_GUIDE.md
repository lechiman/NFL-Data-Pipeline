# Pro Football Reference Scraping Guide

This guide details exactly what data you need to scrape from Pro Football Reference (PFR) to populate your Sports Analytics platform.

## 📋 Table of Contents

- [Overview](#overview)
- [1. Teams Data](#1-teams-data)
- [2. Players Data](#2-players-data)
- [3. Schedule/Games Data](#3-schedulegames-data)
- [4. Team Game Stats](#4-team-game-stats)
- [5. Player Game Stats](#5-player-game-stats)
- [PFR Scraping Strategy](#pfr-scraping-strategy)
- [Implementation Tips](#implementation-tips)
- [Sample Code Structure](#sample-code-structure)
- [Important Limitations](#important-limitations)

---

## Overview

Your ETL pipeline requires 5 main data providers methods to be implemented:

1. `get_teams()` - Team information
2. `get_players()` - Player roster data
3. `get_schedule()` - Game schedule
4. `get_team_game_stats()` - Team-level game statistics
5. `get_player_game_stats()` - Player-level game statistics

Each section below details the exact fields, PFR URLs, and scraping strategies.

---

## 1. Teams Data

**Method:** `get_teams(season: int)`

**PFR URL:** `https://www.pro-football-reference.com/years/{season}/`

### Fields to Scrape

| Field | Type | Description | Source |
|-------|------|-------------|--------|
| `team_id` | int | Unique team identifier | Generate from PFR team code |
| `name` | str | Full team name | "Kansas City Chiefs" |
| `abbr` | str | Team abbreviation | "KC" or "KAN" (normalize) |
| `conference` | str | AFC or NFC | Standings table |
| `division` | str | North/South/East/West | Standings table |

### Where to Find

- **Standings tables:** `#AFC` and `#NFC` table IDs
- Page shows all 32 teams with conference/division
- Team abbreviations need normalization (PFR uses 3-letter codes)

### Example Data Structure

```python
{
    "team_id": 1,
    "name": "Kansas City Chiefs",
    "abbr": "KC",  # Normalize from "KAN"
    "conference": "AFC",
    "division": "West"
}
```

### Parsing Notes

- Extract from standings table rows
- Map PFR 3-letter codes to your 2-3 letter system
- Consistent IDs year-over-year (use team abbr hash or fixed mapping)

---

## 2. Players Data

**Method:** `get_players(season: int, team_abbr: Optional[str])`

**PFR URLs:**
- Team roster: `https://www.pro-football-reference.com/teams/{team}/{season}_roster.htm`
- Fantasy leaders: `https://www.pro-football-reference.com/years/{season}/fantasy.htm`
- Player profile: `https://www.pro-football-reference.com/players/{L}/{PlayerID}.htm`

### Fields to Scrape

| Field | Type | Description | Source |
|-------|------|-------------|--------|
| `player_id` | int | Unique player identifier | Generate from PFR slug |
| `team_id` | int | Current team | Match team abbr |
| `position` | str | QB/RB/WR/TE/K/DEF | Roster page |
| `name` | str | Player full name | "Patrick Mahomes" |
| `age` | int | Player age this season | Roster page |
| `height` | int | Height in inches | Convert from "6-2" |
| `weight` | int | Weight in pounds | Roster page |
| `rookie_year` | int | Year entered league | Player profile (optional) |
| `status` | str | Active/Injured/Retired | Default "Active" |

### Where to Find

**Option 1: Team Rosters** (Complete but requires 32 scrapes)
```
https://www.pro-football-reference.com/teams/kan/2024_roster.htm
```
- Has full roster with physical stats
- Need to iterate through all 32 teams

**Option 2: Fantasy Pages** (Faster but only active players)
```
https://www.pro-football-reference.com/years/2024/fantasy.htm
```
- All fantasy-relevant players in one page
- Missing some physical stats

### Example Data Structure

```python
{
    "player_id": 1,  # Generate from "MahoPa00" slug
    "team_id": 1,
    "position": "QB",
    "name": "Patrick Mahomes",
    "age": 28,
    "height": 75,  # 6'3" = 75 inches
    "weight": 225,
    "rookie_year": 2017,
    "status": "Active"
}
```

### Parsing Notes

- **Height conversion:** "6-2" → `(6 * 12) + 2 = 74` inches
- **Player ID:** Extract from URL slug (`/players/M/MahoPa00.htm` → `MahoPa00`)
- **Position normalization:** Some pages use "QB", others "Quarterback"
- **Team changes:** Use current team from roster page

---

## 3. Schedule/Games Data

**Method:** `get_schedule(season: int, week: Optional[int])`

**PFR URL:** `https://www.pro-football-reference.com/years/{season}/games.htm`

### Fields to Scrape

| Field | Type | Description | Source |
|-------|------|-------------|--------|
| `game_id` | int | Unique game identifier | Generate sequentially |
| `season` | int | Season year | Parameter |
| `week` | int | Week number (1-22) | Schedule table |
| `kickoff_datetime` | datetime | Game start time | Date column (estimate time) |
| `home_team_id` | int | Home team | Match abbr to team_id |
| `away_team_id` | int | Away team | Match abbr to team_id |
| `venue` | str | Stadium name | Boxscore (optional) |
| `weather_json` | dict | Weather conditions | Boxscore (limited data) |

### Where to Find

**Main Schedule Page**
```
https://www.pro-football-reference.com/years/2024/games.htm
```
- Table ID: `#games`
- Shows all games for season (regular + playoffs)

**Individual Boxscores** (for venue/weather)
```
https://www.pro-football-reference.com/boxscores/{game_id}.htm
```

### Example Data Structure

```python
{
    "game_id": 202409050,  # Format: YYYYMMDD0 (add increment for doubleheaders)
    "season": 2024,
    "week": 1,
    "kickoff_datetime": datetime(2024, 9, 5, 20, 20),  # 8:20 PM ET
    "home_team_id": 1,
    "away_team_id": 3,
    "venue": "GEHA Field at Arrowhead Stadium",
    "weather_json": {
        "temperature": 72,
        "condition": "Clear",
        "wind": 5,
        "humidity": 65
    }
}
```

### Parsing Notes

- **Game ID:** Use PFR's format or generate from date: `YYYYMMDD{seq}`
- **Time:** PFR shows date but often not exact time; estimate or use default (1:00 PM, 4:25 PM, 8:20 PM)
- **Weather:** Limited on PFR; may need external weather API
- **Playoffs:** Weeks 19-22 are Wild Card, Divisional, Conference, Super Bowl

---

## 4. Team Game Stats

**Method:** `get_team_game_stats(season: int, week: Optional[int], game_id: Optional[int])`

**PFR URL:** `https://www.pro-football-reference.com/boxscores/{game_id}.htm`

### Fields to Scrape

| Field | Type | Description | PFR Location |
|-------|------|-------------|--------------|
| `game_id` | int | Game identifier | URL |
| `team_id` | int | Team identifier | Match abbr |
| **Scoring** | | | |
| `points` | int | Final score | Score table |
| `plays` | int | Total offensive plays | Team stats table |
| `yards` | int | Total yards | Team stats table |
| **Attempts** | | | |
| `pass_attempts` | int | Pass attempts | Team stats |
| `rush_attempts` | int | Rush attempts | Team stats |
| `pass_rate` | float | Pass % of total plays | Calculate |
| **Efficiency** | | | |
| `third_down_attempts` | int | 3rd down tries | Team stats |
| `third_down_conversions` | int | 3rd down conversions | Team stats |
| `fourth_down_attempts` | int | 4th down tries | Team stats |
| `fourth_down_conversions` | int | 4th down conversions | Team stats |
| `red_zone_trips` | int | Times in red zone | Scoring summary |
| `red_zone_conversions` | int | Red zone TDs | Scoring summary |
| **Turnovers** | | | |
| `turnovers` | int | Total turnovers | Calculate: fumbles + INTs |
| `fumbles` | int | Fumbles lost | Team stats |
| `interceptions_thrown` | int | INTs thrown | Team stats |
| `penalties` | int | Number of penalties | Team stats |
| `penalty_yards` | int | Penalty yards | Team stats |
| `sacks_allowed` | int | Times sacked | Team stats |
| **Advanced** | | | |
| `time_of_possession` | int | Time in seconds | Convert "32:15" |
| `pace` | float | Plays per minute | Calculate |

### Where to Find

**Boxscore Page:**
```
https://www.pro-football-reference.com/boxscores/202409050kan.htm
```

**Key Tables:**
- `#team_stats` - Main team statistics table
- Score table (at top) - Final scores
- Scoring summary - Red zone conversions
- Team stats section - Third/fourth down efficiency

### Example Data Structure

```python
{
    "game_id": 202409050,
    "team_id": 1,
    "points": 27,
    "plays": 65,
    "pass_attempts": 35,
    "rush_attempts": 25,
    "yards": 398,
    "turnovers": 1,
    "pace": 2.15,  # plays per minute
    "pass_rate": 0.583,  # 35/(35+25)
    "red_zone_trips": 4,
    "red_zone_conversions": 3,
    "third_down_attempts": 12,
    "third_down_conversions": 5,
    "fourth_down_attempts": 1,
    "fourth_down_conversions": 0,
    "time_of_possession": 1845,  # 30:45 in seconds
    "penalties": 6,
    "penalty_yards": 48,
    "sacks_allowed": 2,
    "fumbles": 1,
    "interceptions_thrown": 0
}
```

### Parsing Notes

- **Time of possession:** Convert "32:15" to `(32 * 60) + 15 = 1935` seconds
- **Pace calculation:** `plays / (time_of_possession / 60)`
- **Red zone stats:** May require parsing scoring summary table
- **Both teams:** Each boxscore has stats for home AND away team

---

## 5. Player Game Stats

**Method:** `get_player_game_stats(season: int, week: Optional[int], position: Optional[str], player_id: Optional[int])`

**PFR URLs:**
- QB stats: `https://www.pro-football-reference.com/years/{season}/passing.htm`
- RB stats: `https://www.pro-football-reference.com/years/{season}/rushing.htm`
- WR/TE stats: `https://www.pro-football-reference.com/years/{season}/receiving.htm`
- Game logs: `https://www.pro-football-reference.com/players/{L}/{PlayerID}/gamelog/{season}/`

### 5.1 Passing Stats (QB)

| Field | Type | Description | PFR Source |
|-------|------|-------------|------------|
| `player_id` | int | Player identifier | - |
| `game_id` | int | Game identifier | Match date + teams |
| `team_id` | int | Player's team | - |
| `snap_share` | float | % of snaps played | ⚠️ NOT AVAILABLE |
| **Passing** | | | |
| `pass_att` | int | Pass attempts | Passing table |
| `pass_cmp` | int | Completions | Passing table |
| `pass_yards` | int | Passing yards | Passing table |
| `pass_td` | int | Passing TDs | Passing table |
| `ints` | int | Interceptions | Passing table |
| `sacks` | int | Times sacked | Passing table |
| `sack_yards` | int | Sack yardage lost | Passing table |
| `air_yards` | int | Air yards | ⚠️ NOT AVAILABLE |
| **Rushing** | | | |
| `carries` | int | Rush attempts | Rushing table |
| `rush_yards` | int | Rushing yards | Rushing table |
| `rush_td` | int | Rushing TDs | Rushing table |

### 5.2 Rushing Stats (RB)

| Field | Type | Description | PFR Source |
|-------|------|-------------|------------|
| `player_id` | int | Player identifier | - |
| `game_id` | int | Game identifier | - |
| `team_id` | int | Player's team | - |
| `snap_share` | float | % of snaps played | ⚠️ NOT AVAILABLE |
| **Rushing** | | | |
| `carries` | int | Rush attempts | Rushing table |
| `rush_yards` | int | Rushing yards | Rushing table |
| `rush_td` | int | Rushing TDs | Rushing table |
| `rush_first_downs` | int | First downs rushing | ⚠️ NOT AVAILABLE |
| `rush_fumbles` | int | Fumbles | Fumbles table |
| `yards_after_contact` | int | YAC | ⚠️ NOT AVAILABLE |
| **Receiving** | | | |
| `targets` | int | Pass targets | Receiving table |
| `receptions` | int | Catches | Receiving table |
| `rec_yards` | int | Receiving yards | Receiving table |
| `rec_td` | int | Receiving TDs | Receiving table |
| `rec_fumbles` | int | Fumbles on receptions | Fumbles table |
| **Red Zone** | | | |
| `red_zone_carries` | int | RZ rush attempts | ⚠️ Requires calculation |
| `red_zone_targets` | int | RZ targets | ⚠️ Requires calculation |
| `red_zone_touches` | int | Total RZ touches | ⚠️ Requires calculation |

### 5.3 Receiving Stats (WR/TE)

| Field | Type | Description | PFR Source |
|-------|------|-------------|------------|
| `player_id` | int | Player identifier | - |
| `game_id` | int | Game identifier | - |
| `team_id` | int | Player's team | - |
| `snap_share` | float | % of snaps played | ⚠️ NOT AVAILABLE |
| **Receiving** | | | |
| `targets` | int | Pass targets | Receiving table |
| `receptions` | int | Catches | Receiving table |
| `rec_yards` | int | Receiving yards | Receiving table |
| `rec_td` | int | Receiving TDs | Receiving table |
| `rec_first_downs` | int | First downs | ⚠️ NOT AVAILABLE |
| `rec_fumbles` | int | Fumbles | Fumbles table |
| `yards_after_catch` | int | YAC | ⚠️ NOT AVAILABLE |
| `routes` | int | Routes run | ⚠️ NOT AVAILABLE |
| **Rushing** | | | |
| `carries` | int | Rush attempts | Rushing table |
| `rush_yards` | int | Rushing yards | Rushing table |
| `rush_td` | int | Rushing TDs | Rushing table |
| **Red Zone** | | | |
| `red_zone_targets` | int | RZ targets | ⚠️ Requires calculation |
| `red_zone_touches` | int | Total RZ touches | ⚠️ Requires calculation |

### 5.4 Fantasy Points (Calculate After Scraping)

| Field | Type | Description | Calculation |
|-------|------|-------------|-------------|
| `fantasy_points_ppr` | float | PPR scoring | See formula below |
| `fantasy_points_half_ppr` | float | Half PPR scoring | See formula below |
| `fantasy_points_standard` | float | Standard scoring | See formula below |

**Fantasy Scoring Formulas:**

```python
# Base points (all formats)
base_points = (
    (pass_yards * 0.04) +      # 1 pt per 25 pass yards
    (pass_td * 4) -             # 4 pts per pass TD
    (ints * 2) +                # -2 pts per INT
    (rush_yards * 0.1) +        # 1 pt per 10 rush yards
    (rush_td * 6) +             # 6 pts per rush TD
    (rec_yards * 0.1) +         # 1 pt per 10 rec yards
    (rec_td * 6)                # 6 pts per rec TD
)

# Standard scoring
fantasy_points_standard = base_points

# Half PPR: +0.5 per reception
fantasy_points_half_ppr = base_points + (receptions * 0.5)

# Full PPR: +1 per reception
fantasy_points_ppr = base_points + receptions
```

### Where to Find Player Stats

**Option 1: Game Logs** (Best for individual players)
```
https://www.pro-football-reference.com/players/M/MahoPa00/gamelog/2024/
```
- Complete game-by-game stats for one player
- All positions included (passing + rushing + receiving)
- Best for backfilling specific players

**Option 2: Weekly Stat Pages** (Best for bulk scraping)
```
https://www.pro-football-reference.com/years/2024/week_1_passing.htm
https://www.pro-football-reference.com/years/2024/week_1_rushing.htm
https://www.pro-football-reference.com/years/2024/week_1_receiving.htm
```
- All players' stats for one week
- Separate pages per position group
- Best for weekly updates

**Option 3: Season Aggregates** (For season totals)
```
https://www.pro-football-reference.com/years/2024/passing.htm
https://www.pro-football-reference.com/years/2024/rushing.htm
https://www.pro-football-reference.com/years/2024/receiving.htm
```
- Season totals and per-game averages
- Not game-by-game detail

### Example Data Structure

```python
{
    "player_id": 1,
    "game_id": 202409050,
    "team_id": 1,
    "snap_share": None,  # Not available on PFR
    
    # Passing (QB)
    "pass_att": 39,
    "pass_cmp": 27,
    "pass_yards": 291,
    "pass_td": 2,
    "ints": 1,
    "sacks": 2,
    "sack_yards": 15,
    
    # Rushing
    "carries": 3,
    "rush_yards": 15,
    "rush_td": 0,
    
    # Receiving (for non-QBs)
    "targets": 10,
    "receptions": 8,
    "rec_yards": 95,
    "rec_td": 1,
    
    # Red Zone (if calculable)
    "red_zone_touches": 2,
    "red_zone_targets": 1,
    "red_zone_carries": 1,
    
    # Fantasy (calculated)
    "fantasy_points_ppr": 23.5,
    "fantasy_points_half_ppr": 19.5,
    "fantasy_points_standard": 15.5
}
```

---

## PFR Scraping Strategy

### Phase 1: Core Stats (Available on PFR)

**Priority 1 - Foundation:**
1. ✅ Teams - Single page scrape
2. ✅ Players (basic) - Roster pages or fantasy page
3. ✅ Schedule - Single page scrape
4. ✅ Team game stats - Boxscores

**Priority 2 - Player Stats:**
5. ✅ QB stats - Passing tables
6. ✅ RB stats - Rushing + receiving tables
7. ✅ WR/TE stats - Receiving tables
8. ✅ Fantasy points - Calculate from raw stats

### Phase 2: Advanced Stats (Limited/Not Available)

**These require other data sources:**
- ⚠️ Snap share - Need PFF, Sports Info Solutions, or official play-by-play
- ⚠️ Routes run - Need advanced tracking data
- ⚠️ Air yards - Need NextGen Stats or similar
- ⚠️ Yards after contact - Need advanced tracking
- ⚠️ Target quality - Need advanced tracking
- ⚠️ Red zone detail - Requires play-by-play parsing

### Recommended Scraping Order

```python
# Week 1: Basic infrastructure
1. Scrape teams for season
2. Scrape schedule for season
3. Scrape player rosters

# Week 2: Historical data
4. Scrape team game stats for all completed games
5. Scrape player game stats (QB) for all completed games
6. Scrape player game stats (RB/WR/TE) for all completed games

# Week 3: Current season updates
7. Set up weekly cron job
8. Each Monday, scrape previous week's data
9. Update player rosters (trades, injuries)
```

---

## Implementation Tips

### 1. Beautiful Soup Table Parsing

PFR uses semantic HTML with table IDs:

```python
from bs4 import BeautifulSoup
import requests

def scrape_passing_stats(season, week):
    url = f"https://www.pro-football-reference.com/years/{season}/week_{week}_passing.htm"
    response = requests.get(url, headers={'User-Agent': 'YourBot/1.0'})
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # Find the passing stats table
    table = soup.find('table', id='passing')
    
    stats = []
    for row in table.find('tbody').find_all('tr'):
        if row.get('class') and 'thead' in row.get('class'):
            continue  # Skip header rows
        
        cells = row.find_all(['th', 'td'])
        stat = {
            'player_name': cells[0].get_text(),
            'team': cells[1].get_text(),
            'pass_cmp': int(cells[7].get_text()),
            'pass_att': int(cells[8].get_text()),
            'pass_yards': int(cells[9].get_text()),
            'pass_td': int(cells[10].get_text()),
            'ints': int(cells[11].get_text()),
            # ... etc
        }
        stats.append(stat)
    
    return stats
```

### 2. Rate Limiting

PFR is heavily scraped - be respectful:

```python
import time
from datetime import datetime

class RateLimiter:
    def __init__(self, requests_per_minute=20):
        self.rpm = requests_per_minute
        self.delay = 60.0 / requests_per_minute
        self.last_request = None
    
    def wait(self):
        if self.last_request:
            elapsed = (datetime.now() - self.last_request).total_seconds()
            if elapsed < self.delay:
                time.sleep(self.delay - elapsed)
        self.last_request = datetime.now()

# Usage
limiter = RateLimiter(requests_per_minute=20)

def fetch_page(url):
    limiter.wait()
    response = requests.get(url)
    return response
```

### 3. Handling Player IDs

Generate consistent IDs from PFR's player slugs:

```python
def generate_player_id(pfr_slug):
    """
    Convert PFR slug to numeric ID
    Example: "MahoPa00" -> hash to integer
    """
    import hashlib
    hash_object = hashlib.md5(pfr_slug.encode())
    # Take first 8 bytes and convert to int
    return int(hash_object.hexdigest()[:8], 16)

# Or maintain a mapping table
PLAYER_ID_MAP = {
    "MahoPa00": 1,
    "AlleJo02": 2,
    # ... etc
}
```

### 4. Team Abbreviation Normalization

PFR uses 3-letter codes; you might use 2-3 letter:

```python
PFR_TO_STANDARD = {
    "KAN": "KC",
    "NWE": "NE",
    "SFO": "SF",
    "GNB": "GB",
    "TAM": "TB",
    "NOR": "NO",
    "RAM": "LAR",
    "RAV": "BAL",
    # ... complete mapping
}

def normalize_team_abbr(pfr_abbr):
    return PFR_TO_STANDARD.get(pfr_abbr, pfr_abbr)
```

### 5. Caching Responses

Cache HTML to avoid re-scraping:

```python
import os
import hashlib

def fetch_cached(url, cache_dir='cache'):
    # Create cache key from URL
    cache_key = hashlib.md5(url.encode()).hexdigest()
    cache_path = os.path.join(cache_dir, f"{cache_key}.html")
    
    # Check if cached
    if os.path.exists(cache_path):
        with open(cache_path, 'r') as f:
            return f.read()
    
    # Fetch and cache
    response = requests.get(url)
    os.makedirs(cache_dir, exist_ok=True)
    with open(cache_path, 'w') as f:
        f.write(response.text)
    
    return response.text
```

### 6. Error Handling

Gracefully handle missing data:

```python
def safe_int(value, default=0):
    """Safely convert to int, return default if fails"""
    try:
        return int(value) if value and value.strip() else default
    except (ValueError, AttributeError):
        return default

def safe_float(value, default=0.0):
    """Safely convert to float, return default if fails"""
    try:
        return float(value) if value and value.strip() else default
    except (ValueError, AttributeError):
        return default

# Usage in parsing
stat = {
    'pass_yards': safe_int(cells[9].get_text()),
    'snap_share': safe_float(cells[15].get_text()) if len(cells) > 15 else None,
}
```

### 7. User-Agent Header

Use a descriptive User-Agent:

```python
HEADERS = {
    'User-Agent': 'SportsAnalyticsBot/1.0 (+https://yoursite.com/contact)',
    'Accept': 'text/html,application/xhtml+xml',
    'Accept-Language': 'en-US,en;q=0.9',
}

response = requests.get(url, headers=HEADERS)
```

---

## Sample Code Structure

### Complete PFR Provider Implementation

```python
# worker/providers/pfr_provider.py

from typing import List, Dict, Any, Optional
from datetime import datetime
import time
import requests
from bs4 import BeautifulSoup
from worker.providers.base import BaseProvider

class PFRProvider(BaseProvider):
    """Pro Football Reference data provider"""
    
    def __init__(self):
        self.base_url = "https://www.pro-football-reference.com"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'SportsAnalyticsBot/1.0'
        })
        self.request_delay = 3  # seconds between requests
        
    def _fetch(self, url: str) -> str:
        """Fetch URL with rate limiting"""
        time.sleep(self.request_delay)
        response = self.session.get(url)
        response.raise_for_status()
        return response.text
    
    def get_teams(self, season: int) -> List[Dict[str, Any]]:
        """Scrape team data from season page"""
        url = f"{self.base_url}/years/{season}/"
        html = self._fetch(url)
        soup = BeautifulSoup(html, 'html.parser')
        
        teams = []
        
        # Parse AFC teams
        afc_table = soup.find('table', id='AFC')
        teams.extend(self._parse_teams_table(afc_table, 'AFC'))
        
        # Parse NFC teams
        nfc_table = soup.find('table', id='NFC')
        teams.extend(self._parse_teams_table(nfc_table, 'NFC'))
        
        return teams
    
    def _parse_teams_table(self, table, conference: str) -> List[Dict[str, Any]]:
        """Parse teams from standings table"""
        teams = []
        
        for row in table.find('tbody').find_all('tr'):
            cells = row.find_all(['th', 'td'])
            team_cell = cells[0]
            team_link = team_cell.find('a')
            
            if not team_link:
                continue
            
            team_abbr_pfr = team_link['href'].split('/')[2]
            team_name = team_link.get_text()
            
            teams.append({
                'team_id': self._generate_team_id(team_abbr_pfr),
                'name': team_name,
                'abbr': self._normalize_team_abbr(team_abbr_pfr),
                'conference': conference,
                'division': self._extract_division(row)
            })
        
        return teams
    
    def get_players(self, season: int, team_abbr: Optional[str] = None) -> List[Dict[str, Any]]:
        """Scrape player roster data"""
        if team_abbr:
            # Scrape specific team roster
            return self._scrape_team_roster(season, team_abbr)
        else:
            # Scrape all players from fantasy page
            return self._scrape_all_players(season)
    
    def _scrape_all_players(self, season: int) -> List[Dict[str, Any]]:
        """Scrape all fantasy-relevant players"""
        url = f"{self.base_url}/years/{season}/fantasy.htm"
        html = self._fetch(url)
        soup = BeautifulSoup(html, 'html.parser')
        
        table = soup.find('table', id='fantasy')
        players = []
        
        for row in table.find('tbody').find_all('tr'):
            if row.get('class') and 'thead' in row.get('class'):
                continue
            
            cells = row.find_all(['th', 'td'])
            player_cell = cells[0]
            player_link = player_cell.find('a')
            
            if not player_link:
                continue
            
            player_slug = player_link['href'].split('/')[3].replace('.htm', '')
            
            players.append({
                'player_id': self._generate_player_id(player_slug),
                'name': player_link.get_text(),
                'team_id': self._get_team_id_from_abbr(cells[1].get_text()),
                'position': cells[2].get_text(),
                'age': self._safe_int(cells[3].get_text()),
                'status': 'Active',
                # Height/weight may need separate roster scrape
                'height': None,
                'weight': None,
                'rookie_year': None
            })
        
        return players
    
    def get_schedule(self, season: int, week: Optional[int] = None) -> List[Dict[str, Any]]:
        """Scrape game schedule"""
        url = f"{self.base_url}/years/{season}/games.htm"
        html = self._fetch(url)
        soup = BeautifulSoup(html, 'html.parser')
        
        table = soup.find('table', id='games')
        games = []
        
        for row in table.find('tbody').find_all('tr'):
            if row.get('class') and 'thead' in row.get('class'):
                continue
            
            cells = row.find_all(['th', 'td'])
            game_week = self._safe_int(cells[0].get_text())
            
            if week and game_week != week:
                continue
            
            games.append({
                'game_id': self._generate_game_id(cells),
                'season': season,
                'week': game_week,
                'kickoff_datetime': self._parse_game_datetime(cells[1].get_text()),
                'away_team_id': self._get_team_id_from_abbr(cells[4].get_text()),
                'home_team_id': self._get_team_id_from_abbr(cells[6].get_text()),
                'venue': None,  # Requires boxscore scrape
                'weather_json': None
            })
        
        return games
    
    def get_team_game_stats(
        self,
        season: int,
        week: Optional[int] = None,
        game_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Scrape team game statistics from boxscores"""
        # Implementation would scrape individual boxscores
        # For brevity, showing structure only
        pass
    
    def get_player_game_stats(
        self,
        season: int,
        week: Optional[int] = None,
        position: Optional[str] = None,
        player_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Scrape player game statistics"""
        if player_id:
            return self._scrape_player_game_log(season, player_id)
        elif week and position:
            return self._scrape_weekly_position_stats(season, week, position)
        else:
            return self._scrape_season_position_stats(season, position)
    
    def _scrape_weekly_position_stats(
        self,
        season: int,
        week: int,
        position: str
    ) -> List[Dict[str, Any]]:
        """Scrape all players' stats for a week/position"""
        if position == 'QB':
            stat_type = 'passing'
        elif position == 'RB':
            stat_type = 'rushing'
        else:  # WR/TE
            stat_type = 'receiving'
        
        url = f"{self.base_url}/years/{season}/week_{week}_{stat_type}.htm"
        html = self._fetch(url)
        soup = BeautifulSoup(html, 'html.parser')
        
        table = soup.find('table', id=stat_type)
        stats = []
        
        # Parse table rows...
        # (Implementation details)
        
        return stats
    
    @property
    def provider_name(self) -> str:
        return "Pro Football Reference"
    
    @property
    def supports_real_time(self) -> bool:
        return False
    
    # Helper methods
    def _generate_team_id(self, abbr: str) -> int:
        """Generate consistent team ID"""
        import hashlib
        return int(hashlib.md5(abbr.encode()).hexdigest()[:8], 16)
    
    def _generate_player_id(self, slug: str) -> int:
        """Generate consistent player ID from PFR slug"""
        import hashlib
        return int(hashlib.md5(slug.encode()).hexdigest()[:8], 16)
    
    def _normalize_team_abbr(self, pfr_abbr: str) -> str:
        """Convert PFR abbreviation to standard"""
        mapping = {
            'kan': 'KC',
            'nwe': 'NE',
            'sfo': 'SF',
            # ... complete mapping
        }
        return mapping.get(pfr_abbr.lower(), pfr_abbr.upper())
    
    def _safe_int(self, value: str, default: int = 0) -> int:
        """Safely convert to int"""
        try:
            return int(value) if value and value.strip() else default
        except (ValueError, AttributeError):
            return default
```

---

## Important Limitations

### ⚠️ Data NOT Available on PFR

The following fields in your database schema are **NOT available** on Pro Football Reference:

1. **`snap_share`** - Percentage of snaps played
   - **Alternative:** Pro Football Focus (PFF), Sports Info Solutions
   - **Workaround:** Estimate based on game starts (1.0 for starters)

2. **`routes`** - Routes run by receivers
   - **Alternative:** PFF, NextGen Stats
   - **Workaround:** Leave null or estimate from targets

3. **`air_yards`** - Passing air yards
   - **Alternative:** NextGen Stats, Sports Info Solutions
   - **Workaround:** Leave null

4. **`yards_after_contact`** - YAC for RBs
   - **Alternative:** PFF
   - **Workaround:** Leave null

5. **`yards_after_catch`** - YAC for receivers
   - **Alternative:** NextGen Stats (has "yards after catch")
   - **Workaround:** May be calculable from total yards - air yards

6. **Red Zone Details** (targets/carries in red zone)
   - **Alternative:** Play-by-play data parsing
   - **Workaround:** Leave null or parse PBP from PFR

7. **First Downs** (by rushing/receiving)
   - **Partial availability** on some PFR pages
   - **Workaround:** May be available in advanced splits

### ✅ Data Available but Requires Extra Work

- **Weather:** Limited on PFR; use external weather API
- **Venue:** Available but requires boxscore scrape
- **Time of possession:** Available but needs format conversion
- **Fumbles:** Split between multiple tables (fumbles vs fumbles lost)

### 📊 Suggested Data Source Tiers

**Tier 1: Free (PFR)**
- Core stats: passing, rushing, receiving yards/TDs
- Team stats: points, plays, efficiency
- Schedule and scores
- Basic player info

**Tier 2: Freemium (NextGen Stats, ESPN)**
- Air yards
- Completion probability
- Average separation
- Basic tracking data

**Tier 3: Paid (PFF, SIS, Sportradar)**
- Snap counts and snap share
- Routes run
- Target quality
- Advanced blocking/coverage grades
- Real-time data

### 💡 Recommendation

**Start with PFR for:**
- MVP (Minimum Viable Product) launch
- Core fantasy stats that drive 80% of decisions
- Historical data backfill

**Add premium sources when:**
- You have paying users
- Advanced metrics become differentiator
- Real-time updates are required
- You need snap share for lineup decisions

---

## Next Steps

1. **Create PFR provider:** Implement `worker/providers/pfr_provider.py`
2. **Test with one week:** Scrape Week 1 of 2024 season
3. **Validate data:** Run through your ETL pipeline
4. **Backfill history:** Scrape 2022-2024 seasons
5. **Set up weekly cron:** Auto-update each Monday
6. **Monitor for changes:** PFR occasionally updates HTML structure

---

## Legal & Ethical Considerations

### ✅ Best Practices

- **Respect `robots.txt`:** Check PFR's robots.txt file
- **Rate limit:** 20 requests/minute maximum
- **User-Agent:** Identify yourself
- **Cache responses:** Don't re-scrape unnecessarily
- **Terms of Service:** Review PFR's ToS
- **Attribution:** Credit PFR as data source

### 🚫 Don't Do This

- Don't overwhelm their servers (no parallel scraping)
- Don't scrape more frequently than needed
- Don't use scraped data for commercial gambling products without permission
- Don't remove copyright notices
- Don't bypass paywalls if they add them

### 💼 Commercial Use

If you're building a commercial product:
1. Consider reaching out to PFR/Sports Reference
2. Explore official data partnerships
3. Use paid APIs for production (SportRadar, Stats Perform)
4. PFR scraping is for educational/personal projects

---

## Support

For questions about this scraping guide:
- Review PFR's HTML structure using browser DevTools
- Check Beautiful Soup documentation for parsing help
- Test with small samples before full scraping
- Monitor PFR's website for structure changes

**Good luck with your scraping! 🚀**

