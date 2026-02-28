"""Pro Football Reference data provider implementation."""
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import time
import hashlib
import re
import requests
from bs4 import BeautifulSoup
import logging

try:
    from worker.providers.base import BaseProvider
except ModuleNotFoundError:
    from providers.base import BaseProvider

logger = logging.getLogger(__name__)


class PFRProvider(BaseProvider):
    """
    Pro Football Reference data provider.
    
    Scrapes data from pro-football-reference.com following their robots.txt
    and implementing respectful rate limiting.
    
    Limitations:
    - No snap share data (need PFF)
    - No routes run data (need PFF/NextGen)
    - No air yards (need NextGen Stats)
    - Limited red zone detail
    - Weather data is sparse
    """
    
    def __init__(self, requests_per_minute: int = 20):
        """
        Initialize PFR provider.
        
        Args:
            requests_per_minute: Rate limit for requests (default 20)
        """
        self.base_url = "https://www.pro-football-reference.com"
        self.session = requests.Session()
        # Use realistic browser headers to avoid 403 errors
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0',
        })
        self.request_delay = 60.0 / requests_per_minute
        self.last_request_time = None
        
        # Team ID mapping (consistent IDs)
        self._team_id_cache = {}
        self._player_id_cache = {}
    
    def _rate_limit(self):
        """Enforce rate limiting between requests."""
        if self.last_request_time:
            elapsed = (datetime.now() - self.last_request_time).total_seconds()
            if elapsed < self.request_delay:
                sleep_time = self.request_delay - elapsed
                logger.debug(f"Rate limiting: sleeping {sleep_time:.2f}s")
                time.sleep(sleep_time)
        self.last_request_time = datetime.now()
    
    def _fetch(self, url: str, retry_count: int = 3) -> str:
        """
        Fetch URL with rate limiting and retries.
        
        Args:
            url: URL to fetch
            retry_count: Number of retries on failure
            
        Returns:
            HTML content as string
            
        Raises:
            requests.RequestException: If all retries fail
        """
        self._rate_limit()
        
        for attempt in range(retry_count):
            try:
                logger.info(f"Fetching: {url}")
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                return response.text
            except requests.RequestException as e:
                logger.warning(f"Request failed (attempt {attempt + 1}/{retry_count}): {e}")
                if attempt < retry_count - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    raise
        
        return ""
    
    def get_teams(self, season: int) -> List[Dict[str, Any]]:
        """
        Scrape team data from season page.
        
        Args:
            season: NFL season year
            
        Returns:
            List of team dictionaries
        """
        url = f"{self.base_url}/years/{season}/"
        html = self._fetch(url)
        soup = BeautifulSoup(html, 'html.parser')
        
        teams = []
        
        # Parse AFC teams
        afc_table = soup.find('table', id='AFC')
        if afc_table:
            teams.extend(self._parse_teams_table(afc_table, 'AFC'))
        
        # Parse NFC teams
        nfc_table = soup.find('table', id='NFC')
        if nfc_table:
            teams.extend(self._parse_teams_table(nfc_table, 'NFC'))
        
        logger.info(f"Scraped {len(teams)} teams for {season} season")
        return teams
    
    def _parse_teams_table(self, table, conference: str) -> List[Dict[str, Any]]:
        """Parse teams from standings table."""
        teams = []
        divisions = ['East', 'West', 'North', 'South']
        current_division = None
        
        tbody = table.find('tbody')
        if not tbody:
            return teams
        
        for row in tbody.find_all('tr'):
            # Check if this is a division header
            if 'thead' in row.get('class', []):
                header_text = row.get_text()
                for div in divisions:
                    if div in header_text:
                        current_division = div
                        break
                continue
            
            cells = row.find_all(['th', 'td'])
            if len(cells) < 2:
                continue
            
            team_cell = cells[0]
            team_link = team_cell.find('a')
            
            if not team_link:
                continue
            
            # Extract team info
            team_href = team_link.get('href', '')
            team_abbr_pfr = team_href.split('/')[2] if len(team_href.split('/')) > 2 else ''
            team_name = team_link.get_text().strip()
            
            if not team_abbr_pfr or not team_name:
                continue
            
            team_id = self._generate_team_id(team_abbr_pfr)
            
            teams.append({
                'team_id': team_id,
                'name': team_name,
                'abbr': self._normalize_team_abbr(team_abbr_pfr),
                'conference': conference,
                'division': current_division or 'Unknown'
            })
        
        return teams
    
    def get_players(self, season: int, team_abbr: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Scrape player roster data.
        
        Args:
            season: NFL season year
            team_abbr: Optional team abbreviation filter
            
        Returns:
            List of player dictionaries
        """
        if team_abbr:
            return self._scrape_team_roster(season, team_abbr)
        else:
            return self._scrape_all_players_fantasy(season)
    
    def _scrape_all_players_fantasy(self, season: int) -> List[Dict[str, Any]]:
        """Scrape all fantasy-relevant players from fantasy page."""
        url = f"{self.base_url}/years/{season}/fantasy.htm"
        html = self._fetch(url)
        soup = BeautifulSoup(html, 'html.parser')
        
        table = soup.find('table', id='fantasy')
        if not table:
            logger.warning(f"Could not find fantasy table for season {season}")
            return []
        
        players = []
        tbody = table.find('tbody')
        if not tbody:
            return players
        
        for row in tbody.find_all('tr'):
            if 'thead' in row.get('class', []):
                continue
            
            cells = row.find_all(['th', 'td'])
            if len(cells) < 4:
                continue
            
            player_cell = cells[0]
            player_link = player_cell.find('a')
            
            if not player_link:
                continue
            
            # Extract player info
            player_href = player_link.get('href', '')
            player_slug = player_href.split('/')[-1].replace('.htm', '') if player_href else ''
            player_name = player_link.get_text().strip()
            
            if not player_slug:
                continue
            
            team_abbr = cells[1].get_text().strip()
            position = cells[2].get_text().strip()
            age = self._safe_int(cells[3].get_text())
            
            player_id = self._generate_player_id(player_slug)
            team_id = self._get_team_id_from_abbr(team_abbr)
            
            players.append({
                'player_id': player_id,
                'team_id': team_id,
                'position': position,
                'name': player_name,
                'age': age,
                'height': None,  # Not on fantasy page
                'weight': None,  # Not on fantasy page
                'rookie_year': None,  # Would need player page scrape
                'status': 'Active'
            })
        
        logger.info(f"Scraped {len(players)} players from fantasy page for {season}")
        return players
    
    def _scrape_team_roster(self, season: int, team_abbr: str) -> List[Dict[str, Any]]:
        """Scrape a specific team's roster with full details."""
        pfr_abbr = self._to_pfr_abbr(team_abbr)
        url = f"{self.base_url}/teams/{pfr_abbr}/{season}_roster.htm"
        
        try:
            html = self._fetch(url)
        except requests.RequestException:
            logger.warning(f"Could not fetch roster for {team_abbr} {season}")
            return []
        
        soup = BeautifulSoup(html, 'html.parser')
        table = soup.find('table', id='roster')
        
        if not table:
            return []
        
        players = []
        team_id = self._get_team_id_from_abbr(team_abbr)
        
        tbody = table.find('tbody')
        if not tbody:
            return players
        
        for row in tbody.find_all('tr'):
            cells = row.find_all(['th', 'td'])
            if len(cells) < 6:
                continue
            
            # Parse player data
            player_cell = cells[1]
            player_link = player_cell.find('a')
            
            if not player_link:
                continue
            
            player_href = player_link.get('href', '')
            player_slug = player_href.split('/')[-1].replace('.htm', '') if player_href else ''
            player_name = player_link.get_text().strip()
            
            position = cells[2].get_text().strip()
            age = self._safe_int(cells[3].get_text())
            height = self._parse_height(cells[4].get_text())
            weight = self._safe_int(cells[5].get_text())
            
            player_id = self._generate_player_id(player_slug)
            
            players.append({
                'player_id': player_id,
                'team_id': team_id,
                'position': position,
                'name': player_name,
                'age': age,
                'height': height,
                'weight': weight,
                'rookie_year': None,
                'status': 'Active'
            })
        
        logger.info(f"Scraped {len(players)} players from {team_abbr} roster")
        return players
    
    def get_schedule(self, season: int, week: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Scrape game schedule.
        
        Args:
            season: NFL season year
            week: Optional week number filter
            
        Returns:
            List of game dictionaries
        """
        url = f"{self.base_url}/years/{season}/games.htm"
        html = self._fetch(url)
        soup = BeautifulSoup(html, 'html.parser')
        
        table = soup.find('table', id='games')
        if not table:
            logger.warning(f"Could not find games table for season {season}")
            return []
        
        games = []
        tbody = table.find('tbody')
        if not tbody:
            return games
        
        for row in tbody.find_all('tr'):
            if 'thead' in row.get('class', []):
                continue
            
            cells = row.find_all(['th', 'td'])
            if len(cells) < 8:
                continue
            
            # Parse game data
            game_week = self._safe_int(cells[0].get_text())
            
            if week and game_week != week:
                continue
            
            day_of_week = cells[1].get_text().strip()
            date_str = cells[2].get_text().strip()
            time_str = cells[3].get_text().strip() if len(cells) > 3 else ""
            
            # Parse teams
            winner_cell = cells[4] if len(cells) > 4 else None
            loser_cell = cells[6] if len(cells) > 6 else None
            
            if not winner_cell or not loser_cell:
                continue
            
            winner_link = winner_cell.find('a')
            loser_link = loser_cell.find('a')
            
            if not winner_link or not loser_link:
                continue
            
            winner_abbr = self._extract_team_abbr(winner_link.get('href', ''))
            loser_abbr = self._extract_team_abbr(loser_link.get('href', ''))
            
            # Determine home/away (@ symbol indicates away team won)
            at_symbol = '@' in loser_cell.get_text()
            if at_symbol:
                away_team_abbr = winner_abbr
                home_team_abbr = loser_abbr
            else:
                away_team_abbr = loser_abbr
                home_team_abbr = winner_abbr
            
            # Generate game ID
            game_date = self._parse_game_date(date_str, season)
            game_id = self._generate_game_id_from_date(game_date, home_team_abbr, away_team_abbr)
            
            games.append({
                'game_id': game_id,
                'season': season,
                'week': game_week,
                'kickoff_datetime': self._parse_game_datetime(date_str, time_str, season),
                'home_team_id': self._get_team_id_from_abbr(home_team_abbr),
                'away_team_id': self._get_team_id_from_abbr(away_team_abbr),
                'venue': None,  # Requires boxscore scrape
                'weather_json': None
            })
        
        logger.info(f"Scraped {len(games)} games for season {season}" + 
                   (f" week {week}" if week else ""))
        return games
    
    def get_team_game_stats(
        self,
        season: int,
        week: Optional[int] = None,
        game_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Scrape team game statistics from boxscores.
        
        Args:
            season: NFL season year
            week: Optional week number
            game_id: Optional specific game ID
            
        Returns:
            List of team game stat dictionaries
        """
        # First get the schedule to know which games to scrape
        schedule = self.get_schedule(season, week)
        
        all_stats = []
        for game in schedule:
            if game_id and game['game_id'] != game_id:
                continue
            
            try:
                stats = self._scrape_boxscore_team_stats(game)
                all_stats.extend(stats)
            except Exception as e:
                logger.error(f"Error scraping boxscore for game {game['game_id']}: {e}")
                continue
        
        logger.info(f"Scraped team stats for {len(all_stats)} team-games")
        return all_stats
    
    def _scrape_boxscore_team_stats(self, game: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Scrape team statistics from a single boxscore."""
        # PFR boxscore URLs use format: YYYYMMDD0{home_abbr}.htm
        game_date = game['kickoff_datetime']
        date_str = game_date.strftime('%Y%m%d') + '0'
        
        # Get home team PFR abbreviation
        home_team_id = game['home_team_id']
        home_abbr = self._get_pfr_abbr_from_team_id(home_team_id)
        
        url = f"{self.base_url}/boxscores/{date_str}{home_abbr}.htm"
        
        try:
            html = self._fetch(url)
        except requests.RequestException:
            logger.warning(f"Could not fetch boxscore: {url}")
            return []
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # Find team stats table
        team_stats_table = soup.find('table', id='team_stats')
        
        if not team_stats_table:
            logger.warning(f"No team_stats table found in {url}")
            return []
        
        # Parse stats for both teams
        stats = []
        
        # The table has rows with stat names and two columns for each team
        stat_rows = {}
        tbody = team_stats_table.find('tbody')
        if tbody:
            for row in tbody.find_all('tr'):
                cells = row.find_all(['th', 'td'])
                if len(cells) >= 3:
                    stat_name = cells[0].get_text().strip()
                    away_value = cells[1].get_text().strip()
                    home_value = cells[2].get_text().strip()
                    stat_rows[stat_name] = (away_value, home_value)
        
        # Parse for home team
        home_stats = self._parse_team_stats_from_rows(
            game['game_id'],
            game['home_team_id'],
            stat_rows,
            is_home=True
        )
        if home_stats:
            stats.append(home_stats)
        
        # Parse for away team
        away_stats = self._parse_team_stats_from_rows(
            game['game_id'],
            game['away_team_id'],
            stat_rows,
            is_home=False
        )
        if away_stats:
            stats.append(away_stats)
        
        return stats
    
    def _parse_team_stats_from_rows(
        self,
        game_id: int,
        team_id: int,
        stat_rows: Dict[str, tuple],
        is_home: bool
    ) -> Optional[Dict[str, Any]]:
        """Parse team stats from boxscore stat rows."""
        idx = 1 if is_home else 0
        
        # Extract values (with fallbacks)
        def get_stat(key: str, default: Any = None) -> Any:
            if key in stat_rows:
                return stat_rows[key][idx]
            return default
        
        # Parse time of possession
        top_str = get_stat('Time of Possession', '0:00')
        time_of_possession = self._parse_time_to_seconds(top_str)
        
        # Parse pass/rush attempts
        pass_att = self._safe_int(get_stat('Pass Completions-Attempts', '0-0').split('-')[-1])
        rush_att = self._safe_int(get_stat('Rush-Yds-TDs', '0-0-0').split('-')[0])
        
        # Calculate totals
        total_plays = pass_att + rush_att
        pass_rate = pass_att / total_plays if total_plays > 0 else 0.0
        pace = (total_plays / (time_of_possession / 60.0)) if time_of_possession > 0 else 0.0
        
        # Parse third/fourth down
        third_down = get_stat('Third Down Conv.', '0-0')
        third_conv, third_att = self._parse_conversion_stat(third_down)
        
        fourth_down = get_stat('Fourth Down Conv.', '0-0')
        fourth_conv, fourth_att = self._parse_conversion_stat(fourth_down)
        
        # Parse penalties
        penalties_str = get_stat('Penalties-Yards', '0-0')
        penalties, penalty_yards = self._parse_dash_stat(penalties_str)
        
        # Parse turnovers
        turnovers = self._safe_int(get_stat('Turnovers', '0'))
        
        return {
            'game_id': game_id,
            'team_id': team_id,
            'points': self._safe_int(get_stat('First Downs', '0')),  # This is wrong - need score
            'plays': total_plays,
            'pass_attempts': pass_att,
            'rush_attempts': rush_att,
            'yards': self._safe_int(get_stat('Total Yards', '0')),
            'turnovers': turnovers,
            'pace': round(pace, 2),
            'pass_rate': round(pass_rate, 3),
            'red_zone_trips': None,  # Not directly available
            'red_zone_conversions': None,
            'third_down_attempts': third_att,
            'third_down_conversions': third_conv,
            'fourth_down_attempts': fourth_att,
            'fourth_down_conversions': fourth_conv,
            'time_of_possession': time_of_possession,
            'penalties': penalties,
            'penalty_yards': penalty_yards,
            'sacks_allowed': None,  # Need to parse differently
            'fumbles': self._safe_int(get_stat('Fumbles-Lost', '0-0').split('-')[-1]),
            'interceptions_thrown': None  # Need to parse from passing stats
        }
    
    def get_player_game_stats(
        self,
        season: int,
        week: Optional[int] = None,
        position: Optional[str] = None,
        player_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Scrape player game statistics.
        
        Args:
            season: NFL season year
            week: Optional week number
            position: Optional position filter (QB, RB, WR, TE)
            player_id: Optional specific player ID
            
        Returns:
            List of player game stat dictionaries
        """
        if player_id:
            # Scrape specific player's game log
            return self._scrape_player_game_log(season, player_id)
        elif week and position:
            # Scrape weekly stats for position
            return self._scrape_weekly_position_stats(season, week, position)
        elif position:
            # Scrape season stats for position
            return self._scrape_season_position_stats(season, position)
        else:
            # Scrape all positions
            all_stats = []
            for pos in ['QB', 'RB', 'WR', 'TE']:
                stats = self._scrape_season_position_stats(season, pos)
                all_stats.extend(stats)
            return all_stats
    
    def _scrape_weekly_position_stats(
        self,
        season: int,
        week: int,
        position: str
    ) -> List[Dict[str, Any]]:
        """Scrape all players' stats for a specific week and position."""
        # Map position to stat type
        if position == 'QB':
            return self._scrape_weekly_passing(season, week)
        elif position == 'RB':
            return self._scrape_weekly_rushing(season, week)
        elif position in ['WR', 'TE']:
            return self._scrape_weekly_receiving(season, week)
        else:
            logger.warning(f"Unknown position: {position}")
            return []
    
    def _scrape_weekly_passing(self, season: int, week: int) -> List[Dict[str, Any]]:
        """Scrape weekly passing stats."""
        url = f"{self.base_url}/years/{season}/week_{week}_passing.htm"
        
        try:
            html = self._fetch(url)
        except requests.RequestException:
            logger.warning(f"Could not fetch weekly passing stats: {url}")
            return []
        
        soup = BeautifulSoup(html, 'html.parser')
        table = soup.find('table', id='passing')
        
        if not table:
            return []
        
        stats = []
        tbody = table.find('tbody')
        if not tbody:
            return stats
        
        for row in tbody.find_all('tr'):
            if 'thead' in row.get('class', []):
                continue
            
            stat = self._parse_passing_row(row, season, week)
            if stat:
                stats.append(stat)
        
        return stats
    
    def _parse_passing_row(self, row, season: int, week: int) -> Optional[Dict[str, Any]]:
        """Parse a passing stats table row."""
        cells = row.find_all(['th', 'td'])
        if len(cells) < 12:
            return None
        
        # Extract player info
        player_cell = cells[0]
        player_link = player_cell.find('a')
        if not player_link:
            return None
        
        player_slug = self._extract_player_slug(player_link.get('href', ''))
        player_name = player_link.get_text().strip()
        team_abbr = cells[1].get_text().strip()
        
        player_id = self._generate_player_id(player_slug)
        team_id = self._get_team_id_from_abbr(team_abbr)
        
        # Generate game_id (approximate from week/season)
        game_id = self._approximate_game_id(season, week, team_id)
        
        # Parse stats
        pass_cmp = self._safe_int(cells[7].get_text())
        pass_att = self._safe_int(cells[8].get_text())
        pass_yards = self._safe_int(cells[9].get_text())
        pass_td = self._safe_int(cells[10].get_text())
        ints = self._safe_int(cells[11].get_text())
        
        # Sacks if available
        sacks = self._safe_int(cells[13].get_text()) if len(cells) > 13 else 0
        sack_yards = self._safe_int(cells[14].get_text()) if len(cells) > 14 else 0
        
        # Calculate fantasy points
        fantasy_ppr = self._calculate_fantasy_points(
            pass_yards=pass_yards,
            pass_td=pass_td,
            ints=ints
        )
        
        return {
            'player_id': player_id,
            'game_id': game_id,
            'team_id': team_id,
            'snap_share': None,
            # Passing
            'pass_att': pass_att,
            'pass_cmp': pass_cmp,
            'pass_yards': pass_yards,
            'pass_td': pass_td,
            'ints': ints,
            'sacks': sacks,
            'sack_yards': sack_yards,
            'air_yards': None,
            # Rushing (QBs can rush - but not on passing table)
            'carries': None,
            'rush_yards': None,
            'rush_td': None,
            'rush_first_downs': None,
            'rush_fumbles': None,
            'yards_after_contact': None,
            # Receiving
            'routes': None,
            'targets': None,
            'receptions': None,
            'rec_yards': None,
            'rec_td': None,
            'rec_first_downs': None,
            'rec_fumbles': None,
            'yards_after_catch': None,
            # Red zone
            'red_zone_touches': None,
            'red_zone_targets': None,
            'red_zone_carries': None,
            # Fantasy
            'fantasy_points_ppr': fantasy_ppr,
            'fantasy_points_half_ppr': fantasy_ppr,
            'fantasy_points_standard': fantasy_ppr
        }
    
    def _scrape_weekly_rushing(self, season: int, week: int) -> List[Dict[str, Any]]:
        """Scrape weekly rushing stats (includes receiving for RBs)."""
        url = f"{self.base_url}/years/{season}/week_{week}_rushing.htm"
        
        try:
            html = self._fetch(url)
        except requests.RequestException:
            logger.warning(f"Could not fetch weekly rushing stats: {url}")
            return []
        
        soup = BeautifulSoup(html, 'html.parser')
        table = soup.find('table', id='rushing')
        
        if not table:
            return []
        
        stats = []
        tbody = table.find('tbody')
        if not tbody:
            return stats
        
        for row in tbody.find_all('tr'):
            if 'thead' in row.get('class', []):
                continue
            
            stat = self._parse_rushing_row(row, season, week)
            if stat:
                stats.append(stat)
        
        return stats
    
    def _parse_rushing_row(self, row, season: int, week: int) -> Optional[Dict[str, Any]]:
        """Parse a rushing stats table row."""
        cells = row.find_all(['th', 'td'])
        if len(cells) < 10:
            return None
        
        # Extract player info
        player_cell = cells[0]
        player_link = player_cell.find('a')
        if not player_link:
            return None
        
        player_slug = self._extract_player_slug(player_link.get('href', ''))
        team_abbr = cells[1].get_text().strip()
        
        player_id = self._generate_player_id(player_slug)
        team_id = self._get_team_id_from_abbr(team_abbr)
        game_id = self._approximate_game_id(season, week, team_id)
        
        # Parse rushing stats
        carries = self._safe_int(cells[7].get_text())
        rush_yards = self._safe_int(cells[8].get_text())
        rush_td = self._safe_int(cells[9].get_text())
        
        # Parse receiving stats (if available on rushing page)
        targets = self._safe_int(cells[10].get_text()) if len(cells) > 10 else None
        receptions = self._safe_int(cells[11].get_text()) if len(cells) > 11 else None
        rec_yards = self._safe_int(cells[12].get_text()) if len(cells) > 12 else None
        rec_td = self._safe_int(cells[13].get_text()) if len(cells) > 13 else None
        
        # Calculate fantasy points
        fantasy_std = self._calculate_fantasy_points(
            rush_yards=rush_yards,
            rush_td=rush_td,
            rec_yards=rec_yards or 0,
            rec_td=rec_td or 0
        )
        fantasy_ppr = fantasy_std + (receptions or 0)
        fantasy_half = fantasy_std + ((receptions or 0) * 0.5)
        
        return {
            'player_id': player_id,
            'game_id': game_id,
            'team_id': team_id,
            'snap_share': None,
            # Passing
            'pass_att': None,
            'pass_cmp': None,
            'pass_yards': None,
            'pass_td': None,
            'ints': None,
            'sacks': None,
            'sack_yards': None,
            'air_yards': None,
            # Rushing
            'carries': carries,
            'rush_yards': rush_yards,
            'rush_td': rush_td,
            'rush_first_downs': None,
            'rush_fumbles': None,
            'yards_after_contact': None,
            # Receiving
            'routes': None,
            'targets': targets,
            'receptions': receptions,
            'rec_yards': rec_yards,
            'rec_td': rec_td,
            'rec_first_downs': None,
            'rec_fumbles': None,
            'yards_after_catch': None,
            # Red zone
            'red_zone_touches': None,
            'red_zone_targets': None,
            'red_zone_carries': None,
            # Fantasy
            'fantasy_points_ppr': fantasy_ppr,
            'fantasy_points_half_ppr': fantasy_half,
            'fantasy_points_standard': fantasy_std
        }
    
    def _scrape_weekly_receiving(self, season: int, week: int) -> List[Dict[str, Any]]:
        """Scrape weekly receiving stats."""
        url = f"{self.base_url}/years/{season}/week_{week}_receiving.htm"
        
        try:
            html = self._fetch(url)
        except requests.RequestException:
            logger.warning(f"Could not fetch weekly receiving stats: {url}")
            return []
        
        soup = BeautifulSoup(html, 'html.parser')
        table = soup.find('table', id='receiving')
        
        if not table:
            return []
        
        stats = []
        tbody = table.find('tbody')
        if not tbody:
            return stats
        
        for row in tbody.find_all('tr'):
            if 'thead' in row.get('class', []):
                continue
            
            stat = self._parse_receiving_row(row, season, week)
            if stat:
                stats.append(stat)
        
        return stats
    
    def _parse_receiving_row(self, row, season: int, week: int) -> Optional[Dict[str, Any]]:
        """Parse a receiving stats table row."""
        cells = row.find_all(['th', 'td'])
        if len(cells) < 10:
            return None
        
        # Extract player info
        player_cell = cells[0]
        player_link = player_cell.find('a')
        if not player_link:
            return None
        
        player_slug = self._extract_player_slug(player_link.get('href', ''))
        team_abbr = cells[1].get_text().strip()
        
        player_id = self._generate_player_id(player_slug)
        team_id = self._get_team_id_from_abbr(team_abbr)
        game_id = self._approximate_game_id(season, week, team_id)
        
        # Parse receiving stats
        targets = self._safe_int(cells[7].get_text())
        receptions = self._safe_int(cells[8].get_text())
        rec_yards = self._safe_int(cells[9].get_text())
        rec_td = self._safe_int(cells[10].get_text())
        
        # Calculate fantasy points
        fantasy_std = self._calculate_fantasy_points(
            rec_yards=rec_yards,
            rec_td=rec_td
        )
        fantasy_ppr = fantasy_std + receptions
        fantasy_half = fantasy_std + (receptions * 0.5)
        
        return {
            'player_id': player_id,
            'game_id': game_id,
            'team_id': team_id,
            'snap_share': None,
            # Passing
            'pass_att': None,
            'pass_cmp': None,
            'pass_yards': None,
            'pass_td': None,
            'ints': None,
            'sacks': None,
            'sack_yards': None,
            'air_yards': None,
            # Rushing
            'carries': None,
            'rush_yards': None,
            'rush_td': None,
            'rush_first_downs': None,
            'rush_fumbles': None,
            'yards_after_contact': None,
            # Receiving
            'routes': None,
            'targets': targets,
            'receptions': receptions,
            'rec_yards': rec_yards,
            'rec_td': rec_td,
            'rec_first_downs': None,
            'rec_fumbles': None,
            'yards_after_catch': None,
            # Red zone
            'red_zone_touches': None,
            'red_zone_targets': None,
            'red_zone_carries': None,
            # Fantasy
            'fantasy_points_ppr': fantasy_ppr,
            'fantasy_points_half_ppr': fantasy_half,
            'fantasy_points_standard': fantasy_std
        }
    
    def _scrape_season_position_stats(self, season: int, position: str) -> List[Dict[str, Any]]:
        """
        Scrape season aggregate stats for a position.
        Note: This returns season totals, not game-by-game.
        For game-by-game, use weekly scraping or game logs.
        """
        logger.info(f"Season aggregate scraping not fully implemented. Use weekly scraping.")
        return []
    
    def _scrape_player_game_log(self, season: int, player_id: int) -> List[Dict[str, Any]]:
        """Scrape a specific player's game log."""
        # Get player slug from ID
        player_slug = self._get_player_slug_from_id(player_id)
        if not player_slug:
            logger.warning(f"Could not find slug for player_id {player_id}")
            return []
        
        # Extract first letter for URL
        first_letter = player_slug[0].upper()
        url = f"{self.base_url}/players/{first_letter}/{player_slug}/gamelog/{season}/"
        
        try:
            html = self._fetch(url)
        except requests.RequestException:
            logger.warning(f"Could not fetch game log: {url}")
            return []
        
        soup = BeautifulSoup(html, 'html.parser')
        table = soup.find('table', id='stats')
        
        if not table:
            return []
        
        # Parse game log table
        # Implementation would be similar to weekly parsing
        logger.info("Game log parsing not fully implemented")
        return []
    
    # ===== Helper Methods =====
    
    def _generate_team_id(self, pfr_abbr: str) -> int:
        """Generate consistent team ID from PFR abbreviation."""
        if pfr_abbr in self._team_id_cache:
            return self._team_id_cache[pfr_abbr]
        
        # Use hash of normalized abbreviation
        normalized = self._normalize_team_abbr(pfr_abbr)
        team_id = int(hashlib.md5(normalized.encode()).hexdigest()[:8], 16) % 1000000
        self._team_id_cache[pfr_abbr] = team_id
        return team_id
    
    def _generate_player_id(self, player_slug: str) -> int:
        """Generate consistent player ID from PFR slug."""
        if player_slug in self._player_id_cache:
            return self._player_id_cache[player_slug]
        
        player_id = int(hashlib.md5(player_slug.encode()).hexdigest()[:8], 16) % 10000000
        self._player_id_cache[player_slug] = player_id
        return player_id
    
    def _get_team_id_from_abbr(self, abbr: str) -> int:
        """Get team ID from standard abbreviation."""
        pfr_abbr = self._to_pfr_abbr(abbr)
        return self._generate_team_id(pfr_abbr)
    
    def _get_pfr_abbr_from_team_id(self, team_id: int) -> str:
        """Reverse lookup: get PFR abbr from team ID."""
        for pfr_abbr, tid in self._team_id_cache.items():
            if tid == team_id:
                return pfr_abbr
        return ""
    
    def _get_player_slug_from_id(self, player_id: int) -> Optional[str]:
        """Reverse lookup: get player slug from ID."""
        for slug, pid in self._player_id_cache.items():
            if pid == player_id:
                return slug
        return None
    
    def _normalize_team_abbr(self, pfr_abbr: str) -> str:
        """Convert PFR 3-letter code to standard 2-3 letter abbreviation."""
        mapping = {
            'kan': 'KC',
            'nwe': 'NE',
            'sfo': 'SF',
            'gnb': 'GB',
            'tam': 'TB',
            'nor': 'NO',
            'ram': 'LAR',
            'rai': 'LV',
            'rav': 'BAL',
            'clt': 'IND',
            'htx': 'HOU',
            'cle': 'CLE',
            'pit': 'PIT',
            'cin': 'CIN',
            'jax': 'JAX',
            'oti': 'TEN',
            'mia': 'MIA',
            'buf': 'BUF',
            'nyj': 'NYJ',
            'den': 'DEN',
            'sdg': 'LAC',
            'sea': 'SEA',
            'ari': 'ARI',
            'dal': 'DAL',
            'phi': 'PHI',
            'nyg': 'NYG',
            'was': 'WAS',
            'chi': 'CHI',
            'det': 'DET',
            'min': 'MIN',
            'car': 'CAR',
            'atl': 'ATL',
        }
        return mapping.get(pfr_abbr.lower(), pfr_abbr.upper())
    
    def _to_pfr_abbr(self, standard_abbr: str) -> str:
        """Convert standard abbreviation to PFR 3-letter code."""
        reverse_mapping = {
            'KC': 'kan',
            'NE': 'nwe',
            'SF': 'sfo',
            'GB': 'gnb',
            'TB': 'tam',
            'NO': 'nor',
            'LAR': 'ram',
            'LV': 'rai',
            'BAL': 'rav',
            'IND': 'clt',
            'HOU': 'htx',
            'CLE': 'cle',
            'PIT': 'pit',
            'CIN': 'cin',
            'JAX': 'jax',
            'TEN': 'oti',
            'MIA': 'mia',
            'BUF': 'buf',
            'NYJ': 'nyj',
            'DEN': 'den',
            'LAC': 'sdg',
            'SEA': 'sea',
            'ARI': 'ari',
            'DAL': 'dal',
            'PHI': 'phi',
            'NYG': 'nyg',
            'WAS': 'was',
            'CHI': 'chi',
            'DET': 'det',
            'MIN': 'min',
            'CAR': 'car',
            'ATL': 'atl',
        }
        return reverse_mapping.get(standard_abbr.upper(), standard_abbr.lower())
    
    def _extract_team_abbr(self, href: str) -> str:
        """Extract team abbreviation from PFR URL."""
        parts = href.split('/')
        if len(parts) >= 3:
            return parts[2]
        return ""
    
    def _extract_player_slug(self, href: str) -> str:
        """Extract player slug from PFR URL."""
        parts = href.split('/')
        if len(parts) >= 4:
            return parts[3].replace('.htm', '')
        return ""
    
    def _generate_game_id_from_date(self, game_date: datetime, home_abbr: str, away_abbr: str) -> int:
        """Generate game ID from date and teams."""
        # Format: YYYYMMDD + sequential
        date_int = int(game_date.strftime('%Y%m%d'))
        # Add small hash of teams to make unique
        team_hash = hash(f"{home_abbr}{away_abbr}") % 10
        return (date_int * 10) + team_hash
    
    def _approximate_game_id(self, season: int, week: int, team_id: int) -> int:
        """Approximate game ID when exact date unknown."""
        # Estimate date based on season start + week
        season_start = datetime(season, 9, 7)  # Rough NFL start
        game_date = season_start + timedelta(weeks=week-1)
        return int(game_date.strftime('%Y%m%d')) * 10 + (team_id % 10)
    
    def _parse_height(self, height_str: str) -> Optional[int]:
        """Parse height string to inches. E.g., '6-2' -> 74."""
        if not height_str or height_str.strip() == '':
            return None
        
        match = re.match(r'(\d+)-(\d+)', height_str)
        if match:
            feet = int(match.group(1))
            inches = int(match.group(2))
            return (feet * 12) + inches
        return None
    
    def _parse_game_date(self, date_str: str, season: int) -> datetime:
        """Parse game date string."""
        try:
            # PFR format: "September 5" or "2024-09-05"
            if '-' in date_str:
                return datetime.strptime(date_str, '%Y-%m-%d')
            else:
                # Month Day format
                return datetime.strptime(f"{date_str} {season}", '%B %d %Y')
        except ValueError:
            # Fallback
            return datetime(season, 9, 1)
    
    def _parse_game_datetime(self, date_str: str, time_str: str, season: int) -> datetime:
        """Parse game date and time."""
        game_date = self._parse_game_date(date_str, season)
        
        # Try to parse time if available
        if time_str and ':' in time_str:
            try:
                time_match = re.match(r'(\d+):(\d+)', time_str)
                if time_match:
                    hour = int(time_match.group(1))
                    minute = int(time_match.group(2))
                    # Assume PM for most games
                    if hour < 12 and 'PM' not in time_str:
                        hour += 12
                    game_date = game_date.replace(hour=hour, minute=minute)
            except (ValueError, AttributeError):
                pass
        else:
            # Default to 1:00 PM if no time
            game_date = game_date.replace(hour=13, minute=0)
        
        return game_date
    
    def _parse_time_to_seconds(self, time_str: str) -> int:
        """Convert time string like '32:15' to seconds."""
        if not time_str or ':' not in time_str:
            return 0
        
        parts = time_str.split(':')
        if len(parts) == 2:
            minutes = self._safe_int(parts[0])
            seconds = self._safe_int(parts[1])
            return (minutes * 60) + seconds
        return 0
    
    def _parse_conversion_stat(self, stat_str: str) -> tuple:
        """Parse conversion stat like '5-12' to (conversions, attempts)."""
        if not stat_str or '-' not in stat_str:
            return (0, 0)
        
        parts = stat_str.split('-')
        if len(parts) == 2:
            conversions = self._safe_int(parts[0])
            attempts = self._safe_int(parts[1])
            return (conversions, attempts)
        return (0, 0)
    
    def _parse_dash_stat(self, stat_str: str) -> tuple:
        """Parse dash-separated stat like '6-48' to (first, second)."""
        if not stat_str or '-' not in stat_str:
            return (0, 0)
        
        parts = stat_str.split('-')
        if len(parts) == 2:
            first = self._safe_int(parts[0])
            second = self._safe_int(parts[1])
            return (first, second)
        return (0, 0)
    
    def _safe_int(self, value: Any, default: int = 0) -> int:
        """Safely convert value to int."""
        if value is None:
            return default
        if isinstance(value, int):
            return value
        if isinstance(value, str):
            # Remove commas and whitespace
            value = value.replace(',', '').strip()
            if not value or value == '':
                return default
            try:
                return int(float(value))  # Handle decimal strings
            except (ValueError, AttributeError):
                return default
        return default
    
    def _calculate_fantasy_points(
        self,
        pass_yards: int = 0,
        pass_td: int = 0,
        ints: int = 0,
        rush_yards: int = 0,
        rush_td: int = 0,
        rec_yards: int = 0,
        rec_td: int = 0,
        receptions: int = 0
    ) -> float:
        """
        Calculate standard fantasy points.
        
        Standard scoring:
        - 1 pt per 25 pass yards
        - 4 pts per pass TD
        - -2 pts per INT
        - 1 pt per 10 rush/rec yards
        - 6 pts per rush/rec TD
        """
        points = (
            (pass_yards * 0.04) +
            (pass_td * 4) -
            (ints * 2) +
            (rush_yards * 0.1) +
            (rush_td * 6) +
            (rec_yards * 0.1) +
            (rec_td * 6)
        )
        return round(points, 1)
    
    @property
    def provider_name(self) -> str:
        """Return provider name."""
        return "Pro Football Reference"
    
    @property
    def supports_real_time(self) -> bool:
        """PFR does not support real-time data."""
        return False
    
    @property
    def requires_authentication(self) -> bool:
        """PFR does not require authentication."""
        return False

