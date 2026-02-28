"""ESPN Hidden API data provider implementation."""

import hashlib
import logging
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import requests

try:
    from worker.providers.base import BaseProvider
except ModuleNotFoundError:
    from providers.base import BaseProvider

logger = logging.getLogger(__name__)


class ESPNProvider(BaseProvider):
    """
    ESPN Hidden API provider.

    Uses ESPN's unofficial public API endpoints that power their website.
    No authentication required, JSON responses, more reliable than scraping.

    Features:
    - Free (no API keys)
    - JSON responses
    - Real NFL data
    - Good rate limits
    - More stable than scraping

    Limitations:
    - Unofficial (could change)
    - No advanced metrics (snap share, routes, etc.)
    - Limited historical data in some endpoints
    """

    def __init__(self, requests_per_minute: int = 60):
        """
        Initialize ESPN provider.

        Args:
            requests_per_minute: Rate limit for requests (default 60, ESPN is more permissive)
        """
        self.base_url = "https://site.api.espn.com/apis/site/v2/sports/football/nfl"
        self.core_api_url = (
            "https://sports.core.api.espn.com/v2/sports/football/leagues/nfl"
        )
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "Accept": "application/json",
            }
        )
        self.request_delay = 60.0 / requests_per_minute
        self.last_request_time = None

        # Caches
        self._team_id_cache = {}
        self._player_id_cache = {}
        self._team_abbr_to_id = {}

    def _rate_limit(self):
        """Enforce rate limiting between requests."""
        if self.last_request_time:
            elapsed = (datetime.now() - self.last_request_time).total_seconds()
            if elapsed < self.request_delay:
                sleep_time = self.request_delay - elapsed
                time.sleep(sleep_time)
        self.last_request_time = datetime.now()

    def _fetch(self, url: str, retry_count: int = 3) -> Dict[str, Any]:
        """
        Fetch URL and return JSON.

        Args:
            url: URL to fetch
            retry_count: Number of retries on failure

        Returns:
            JSON response as dictionary
        """
        self._rate_limit()

        for attempt in range(retry_count):
            try:
                logger.info(f"Fetching: {url}")
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                return response.json()
            except requests.RequestException as e:
                logger.warning(
                    f"Request failed (attempt {attempt + 1}/{retry_count}): {e}"
                )
                if attempt < retry_count - 1:
                    time.sleep(2**attempt)  # Exponential backoff
                else:
                    raise

        return {}

    def get_teams(self, season: int) -> List[Dict[str, Any]]:
        """
        Get NFL teams from ESPN API.

        Args:
            season: NFL season year

        Returns:
            List of team dictionaries
        """
        url = f"{self.base_url}/teams"
        data = self._fetch(url)

        teams = []
        sports_data = data.get("sports", [])

        if not sports_data:
            logger.warning("No sports data found in ESPN response")
            return teams

        leagues = sports_data[0].get("leagues", [])
        if not leagues:
            logger.warning("No leagues found in ESPN response")
            return teams

        teams_data = leagues[0].get("teams", [])

        for team_item in teams_data:
            team = team_item.get("team", {})

            team_id = int(team.get("id", 0))
            if not team_id:
                continue

            # Parse conference and division from groups
            groups = team.get("groups", {})
            conference = "Unknown"
            division = "Unknown"

            # Groups contains parent (conference) and group (division)
            if "parent" in groups:
                conf_id = groups["parent"].get("id", "")
                if "0" in conf_id or "afc" in conf_id.lower():
                    conference = "AFC"
                elif "1" in conf_id or "nfc" in conf_id.lower():
                    conference = "NFC"

            if "name" in groups:
                div_name = groups["name"]
                if "East" in div_name:
                    division = "East"
                elif "West" in div_name:
                    division = "West"
                elif "North" in div_name:
                    division = "North"
                elif "South" in div_name:
                    division = "South"

            abbr = team.get("abbreviation", "")

            # Cache team ID to abbr mapping
            self._team_abbr_to_id[abbr] = team_id

            teams.append(
                {
                    "team_id": team_id,
                    "name": team.get("displayName", ""),
                    "abbr": abbr,
                    "conference": conference,
                    "division": division,
                }
            )

        logger.info(f"Scraped {len(teams)} teams from ESPN")
        return teams

    def get_players(
        self, season: int, team_abbr: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get NFL players from ESPN API.

        Args:
            season: NFL season year
            team_abbr: Optional team abbreviation filter

        Returns:
            List of player dictionaries
        """
        if team_abbr:
            return self._get_team_roster(season, team_abbr)
        else:
            return self._get_all_players(season)

    def _get_all_players(self, season: int) -> List[Dict[str, Any]]:
        """Get all fantasy-relevant players."""
        # ESPN doesn't have a single "all players" endpoint
        # We'll get players from all teams
        teams = self.get_teams(season)

        all_players = []
        logger.info(f"Fetching players from {len(teams)} teams...")

        for idx, team in enumerate(teams, 1):
            try:
                logger.info(f"Fetching roster {idx}/{len(teams)}: {team['abbr']}")
                team_players = self._get_team_roster(season, team["abbr"])
                all_players.extend(team_players)
            except Exception as e:
                logger.warning(f"Failed to get roster for {team['abbr']}: {e}")
                continue

        logger.info(f"Scraped {len(all_players)} total players from ESPN")
        return all_players

    def _get_team_roster(self, season: int, team_abbr: str) -> List[Dict[str, Any]]:
        """Get roster for a specific team."""
        # First, get team ID from abbr
        if team_abbr not in self._team_abbr_to_id:
            # Need to fetch teams first
            self.get_teams(season)

        team_id = self._team_abbr_to_id.get(team_abbr)
        if not team_id:
            logger.warning(f"Could not find team ID for {team_abbr}")
            return []

        url = f"{self.base_url}/teams/{team_id}/roster"
        data = self._fetch(url)

        players = []
        roster_groups = data.get("athletes", [])

        # ESPN groups athletes by position (offense, defense, special teams)
        # Each group has an 'items' array with the actual players
        for position_group in roster_groups:
            athletes_in_group = position_group.get("items", [])

            for athlete in athletes_in_group:
                player_id_str = athlete.get("id", "0")
                try:
                    player_id = int(player_id_str)
                except (ValueError, TypeError):
                    continue

                if not player_id:
                    continue

                # Parse position
                position_data = athlete.get("position", {})
                if isinstance(position_data, dict):
                    position = position_data.get("abbreviation", "Unknown")
                else:
                    position = "Unknown"

                # Only keep offensive skill positions for fantasy
                if position not in ["QB", "RB", "WR", "TE"]:
                    continue

                # Parse physical stats
                height_val = athlete.get("displayHeight", "")
                weight_val = athlete.get("weight", 0)

                height_inches = self._parse_height(height_val)
                try:
                    weight = int(weight_val) if weight_val else None
                except (ValueError, TypeError):
                    weight = None

                # Parse age
                age = athlete.get("age", None)
                if age:
                    try:
                        age = int(age)
                    except (ValueError, TypeError):
                        age = None

                players.append(
                    {
                        "player_id": player_id,
                        "team_id": team_id,
                        "position": position,
                        "name": athlete.get("displayName", ""),
                        "age": age,
                        "height": height_inches,
                        "weight": weight,
                        "rookie_year": None,  # Not directly available
                        "status": "Active",  # ESPN doesn't clearly mark inactive
                    }
                )

        logger.info(f"Scraped {len(players)} players from {team_abbr} roster")
        return players

    def get_schedule(
        self, season: int, week: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get NFL schedule from ESPN API.

        Args:
            season: NFL season year
            week: Optional week number filter

        Returns:
            List of game dictionaries
        """
        games = []

        if week:
            weeks_to_fetch = [week]
        else:
            weeks_to_fetch = range(1, 19)  # 18 regular season weeks

        for w in weeks_to_fetch:
            try:
                week_games = self._get_week_schedule(season, w)
                games.extend(week_games)
            except Exception as e:
                logger.warning(f"Failed to get schedule for week {w}: {e}")
                continue

        logger.info(f"Scraped {len(games)} games from ESPN schedule")
        return games

    def _get_week_schedule(self, season: int, week: int) -> List[Dict[str, Any]]:
        """Get schedule for a specific week."""
        # ESPN uses season type: 2 = regular season, 3 = playoffs
        season_type = 2 if week <= 18 else 3

        url = f"{self.base_url}/scoreboard"
        params = {"dates": season, "seasontype": season_type, "week": week}

        # Build URL with params
        url_with_params = url + "?" + "&".join([f"{k}={v}" for k, v in params.items()])
        data = self._fetch(url_with_params)

        games = []
        events = data.get("events", [])

        for event in events:
            game_id = int(event.get("id", 0))
            if not game_id:
                continue

            # Parse date
            date_str = event.get("date", "")
            kickoff_datetime = self._parse_datetime(date_str)

            # Parse teams
            competitions = event.get("competitions", [])
            if not competitions:
                continue

            competition = competitions[0]
            competitors = competition.get("competitors", [])

            home_team = None
            away_team = None

            for comp in competitors:
                team = comp.get("team", {})
                team_id = int(team.get("id", 0))

                if comp.get("homeAway") == "home":
                    home_team = team_id
                else:
                    away_team = team_id

            if not home_team or not away_team:
                continue

            # Parse venue
            venue_data = competition.get("venue", {})
            venue = venue_data.get("fullName", None)

            # Parse Vegas lines (odds)
            odds_data = self._extract_odds(competition)

            games.append(
                {
                    "game_id": game_id,
                    "season": season,
                    "week": week,
                    "kickoff_datetime": kickoff_datetime,
                    "home_team_id": home_team,
                    "away_team_id": away_team,
                    "venue": venue,
                    "weather_json": None,  # ESPN doesn't provide weather in schedule
                    **odds_data,  # Include spread, over_under, implied totals, and moneylines
                }
            )

        return games

    def _extract_odds(self, competition: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract Vegas lines and odds from ESPN competition data.

        Note: ESPN odds are primarily available in the summary endpoint's 'pickcenter',
        not in the scoreboard endpoint. This method handles odds gracefully when available.

        Args:
            competition: Competition dictionary from ESPN API

        Returns:
            Dictionary with spread, over_under, implied totals, and moneylines
        """
        odds_data = {
            "spread": None,
            "over_under": None,
            "home_implied_total": None,
            "away_implied_total": None,
            "home_moneyline": None,
            "away_moneyline": None,
        }

        # ESPN provides odds in the competition.odds array (rarely populated in scoreboard)
        odds_list = competition.get("odds", [])
        if not odds_list:
            # Odds typically not in scoreboard endpoint - that's OK
            # They can be fetched separately via get_game_odds() method
            return odds_data

        # Use the first odds provider (usually consensus or most popular book)
        odds = odds_list[0]

        # Extract spread (positive = away favored, negative = home favored)
        # ESPN format: "HOU -3.5" means Houston favored by 3.5
        spread_str = odds.get("details", "")
        if spread_str:
            # Parse spread from string like "HOU -3.5" or "EVEN"
            spread_value = self._parse_spread(spread_str)
            odds_data["spread"] = spread_value

        # Extract over/under
        over_under = odds.get("overUnder")
        if over_under:
            try:
                odds_data["over_under"] = float(over_under)
            except (ValueError, TypeError):
                pass

        # Calculate implied team totals if we have both spread and O/U
        if odds_data["spread"] is not None and odds_data["over_under"] is not None:
            spread = odds_data["spread"]
            ou = odds_data["over_under"]
            # Implied totals formula:
            # Home team total = (O/U - spread) / 2
            # Away team total = (O/U + spread) / 2
            # Note: Spread is negative when home favored
            odds_data["home_implied_total"] = round((ou - spread) / 2, 2)
            odds_data["away_implied_total"] = round((ou + spread) / 2, 2)

        # Extract moneylines from competitors
        competitors = competition.get("competitors", [])
        for comp in competitors:
            # ESPN sometimes includes odds in competitor data
            odds_info = comp.get("odds", {})
            if odds_info:
                try:
                    moneyline = int(odds_info.get("moneyLine", 0))
                    if comp.get("homeAway") == "home":
                        odds_data["home_moneyline"] = (
                            moneyline if moneyline != 0 else None
                        )
                    else:
                        odds_data["away_moneyline"] = (
                            moneyline if moneyline != 0 else None
                        )
                except (ValueError, TypeError):
                    pass

        return odds_data

    def get_game_odds(self, game_id: int) -> Dict[str, Any]:
        """
        Get Vegas lines for a specific game from ESPN summary endpoint.

        This is the reliable way to get odds data, as ESPN includes odds
        in the game summary's 'pickcenter' field.

        Args:
            game_id: ESPN game ID

        Returns:
            Dictionary with spread, over_under, implied totals, and moneylines
        """
        odds_data = {
            "spread": None,
            "over_under": None,
            "home_implied_total": None,
            "away_implied_total": None,
            "home_moneyline": None,
            "away_moneyline": None,
        }

        try:
            url = f"{self.base_url}/summary?event={game_id}"
            data = self._fetch(url)

            # Check for pickcenter data
            pickcenter = data.get("pickcenter", [])
            if not pickcenter or not isinstance(pickcenter, list):
                logger.debug(f"No pickcenter data for game {game_id}")
                return odds_data

            # Use first odds provider (usually ESPN BET or consensus)
            odds = pickcenter[0]

            # Extract spread
            spread = odds.get("spread")
            if spread is not None:
                try:
                    # ESPN spread format: positive number = away favored
                    # Convert to our format: negative = home favored
                    odds_data["spread"] = -float(spread)
                except (ValueError, TypeError):
                    pass

            # Extract over/under
            over_under = odds.get("overUnder")
            if over_under is not None:
                try:
                    odds_data["over_under"] = float(over_under)
                except (ValueError, TypeError):
                    pass

            # Extract moneylines
            moneyline = odds.get("moneyline", {})
            if moneyline:
                home_ml = moneyline.get("home", {}).get("close", {}).get("odds")
                away_ml = moneyline.get("away", {}).get("close", {}).get("odds")

                if home_ml:
                    try:
                        # Parse odds string like "+165" or "-195"
                        odds_data["home_moneyline"] = int(home_ml.replace("+", ""))
                    except (ValueError, TypeError, AttributeError):
                        pass

                if away_ml:
                    try:
                        odds_data["away_moneyline"] = int(away_ml.replace("+", ""))
                    except (ValueError, TypeError, AttributeError):
                        pass

            # Calculate implied team totals if we have both spread and O/U
            if odds_data["spread"] is not None and odds_data["over_under"] is not None:
                spread = odds_data["spread"]
                ou = odds_data["over_under"]
                # Implied totals formula:
                # Home team total = (O/U - spread) / 2
                # Away team total = (O/U + spread) / 2
                odds_data["home_implied_total"] = round((ou - spread) / 2, 2)
                odds_data["away_implied_total"] = round((ou + spread) / 2, 2)

            logger.info(
                f"Fetched odds for game {game_id}: Spread={odds_data['spread']}, O/U={odds_data['over_under']}"
            )

        except Exception as e:
            logger.warning(f"Error fetching odds for game {game_id}: {e}")

        return odds_data

    def _parse_spread(self, spread_str: str) -> Optional[float]:
        """
        Parse spread string from ESPN format.

        Args:
            spread_str: String like "HOU -3.5" or "EVEN"

        Returns:
            Float spread value (negative = home favored) or None
        """
        if not spread_str:
            return None

        # Handle "EVEN" or "PK" (pick'em)
        if "EVEN" in spread_str.upper() or "PK" in spread_str.upper():
            return 0.0

        # Extract the number from the string
        # Format is usually "TEAM +/-X.X"
        parts = spread_str.split()
        for part in parts:
            # Look for a part that starts with + or - and contains a number
            if part and (part[0] in ["+", "-"] or part[0].isdigit()):
                try:
                    # Remove any non-numeric characters except +, -, and .
                    clean_part = "".join(
                        c for c in part if c.isdigit() or c in ["+", "-", "."]
                    )
                    value = float(clean_part)
                    # ESPN shows from home team's perspective, so negate it
                    # If it shows "HOU -3.5", home is favored, spread is -3.5
                    return value
                except ValueError:
                    continue

        return None

    def get_team_game_stats(
        self, season: int, week: Optional[int] = None, game_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get team-level game statistics.

        Args:
            season: NFL season year
            week: Optional week number
            game_id: Optional specific game ID

        Returns:
            List of team game stat dictionaries
        """
        if game_id:
            games = [{"game_id": game_id, "season": season, "week": week or 1}]
        else:
            games = self.get_schedule(season, week)

        all_stats = []
        for game in games:
            try:
                stats = self._get_game_team_stats(game["game_id"])
                all_stats.extend(stats)
            except Exception as e:
                logger.warning(
                    f"Failed to get team stats for game {game['game_id']}: {e}"
                )
                continue

        logger.info(f"Scraped team stats for {len(all_stats)} team-games")
        return all_stats

    def _get_game_team_stats(self, game_id: int) -> List[Dict[str, Any]]:
        """Get team statistics for a specific game."""
        url = f"{self.base_url}/summary"
        url_with_params = f"{url}?event={game_id}"

        data = self._fetch(url_with_params)

        stats = []

        # Get basic team info from boxscore
        boxscore = data.get("boxscore", {})
        teams = boxscore.get("teams", [])

        for team in teams:
            team_data = team.get("team", {})
            team_id = int(team_data.get("id", 0))

            if not team_id:
                continue

            # Parse statistics
            statistics = team.get("statistics", [])

            stat_dict = {}
            for stat in statistics:
                name = stat.get("name", "")
                value = stat.get("displayValue", "0")
                stat_dict[name] = value

            # Extract and parse relevant stats
            points = self._safe_int(team_data.get("score", 0))
            total_yards = self._safe_int(stat_dict.get("totalYards", 0))
            pass_yards = self._safe_int(stat_dict.get("passingYards", 0))
            rush_yards = self._safe_int(stat_dict.get("rushingYards", 0))
            turnovers = self._safe_int(stat_dict.get("turnovers", 0))

            # Parse possession time
            possession_str = stat_dict.get("possessionTime", "0:00")
            time_of_possession = self._parse_time_to_seconds(possession_str)

            # Parse third/fourth down
            third_down = stat_dict.get("thirdDownEff", "0-0")
            third_conv, third_att = self._parse_conversion(third_down)

            fourth_down = stat_dict.get("fourthDownEff", "0-0")
            fourth_conv, fourth_att = self._parse_conversion(fourth_down)

            # Parse penalties
            penalties_str = stat_dict.get("totalPenaltiesYards", "0-0")
            penalties, penalty_yards = self._parse_dash_stat(penalties_str)

            # Approximate plays and pace
            # ESPN doesn't give us exact plays, we'll estimate
            plays = self._safe_int(stat_dict.get("totalPlays", 0))
            pace = (
                (plays / (time_of_possession / 60.0)) if time_of_possession > 0 else 0.0
            )

            stats.append(
                {
                    "game_id": game_id,
                    "team_id": team_id,
                    "points": points,
                    "plays": plays,
                    "pass_attempts": None,  # Not directly in summary
                    "rush_attempts": None,
                    "yards": total_yards,
                    "turnovers": turnovers,
                    "pace": round(pace, 2),
                    "pass_rate": None,
                    "red_zone_trips": None,
                    "red_zone_conversions": None,
                    "third_down_attempts": third_att,
                    "third_down_conversions": third_conv,
                    "fourth_down_attempts": fourth_att,
                    "fourth_down_conversions": fourth_conv,
                    "time_of_possession": time_of_possession,
                    "penalties": penalties,
                    "penalty_yards": penalty_yards,
                    "sacks_allowed": None,
                    "fumbles": None,
                    "interceptions_thrown": None,
                }
            )

        return stats

    def get_player_game_stats(
        self,
        season: int,
        week: Optional[int] = None,
        position: Optional[str] = None,
        player_id: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get player-level game statistics.

        Args:
            season: NFL season year
            week: Optional week number
            position: Optional position filter
            player_id: Optional specific player ID

        Returns:
            List of player game stat dictionaries
        """
        if player_id:
            # Get specific player's game log
            return self._get_player_game_log(season, player_id)

        # Get all games for the week
        games = self.get_schedule(season, week)

        all_stats = []
        for game in games:
            try:
                game_stats = self._get_game_player_stats(game["game_id"], position)
                all_stats.extend(game_stats)
            except Exception as e:
                logger.warning(
                    f"Failed to get player stats for game {game['game_id']}: {e}"
                )
                continue

        logger.info(f"Scraped {len(all_stats)} player performances")
        return all_stats

    def _get_game_player_stats(
        self, game_id: int, position_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get player statistics for a specific game."""
        url = f"{self.base_url}/summary"
        url_with_params = f"{url}?event={game_id}"

        data = self._fetch(url_with_params)

        # Use dict to aggregate stats by player_id
        player_stats_by_id = {}

        # Get player stats from boxscore
        boxscore = data.get("boxscore", {})
        players_data = boxscore.get("players", [])

        for team_players in players_data:
            team_data = team_players.get("team", {})
            team_id = int(team_data.get("id", 0))

            # Get statistics by category
            statistics = team_players.get("statistics", [])

            for stat_category in statistics:
                category_name = stat_category.get("name", "")
                athletes = stat_category.get("athletes", [])

                for athlete in athletes:
                    player_id = int(athlete.get("athlete", {}).get("id", 0))
                    if not player_id:
                        continue

                    player_name = athlete.get("athlete", {}).get("displayName", "")

                    # NOTE: ESPN boxscore API doesn't include position data for athletes
                    # So we can't filter by position here - we get all players with stats
                    # Position filtering would need to happen post-fetch using the players table

                    # Parse stats based on category
                    player_stat = self._parse_player_stats_by_category(
                        category_name,
                        athlete.get("stats", []),
                        player_id,
                        game_id,
                        team_id,
                    )

                    if player_stat:
                        # Aggregate stats for this player
                        if player_id not in player_stats_by_id:
                            player_stats_by_id[player_id] = player_stat
                        else:
                            # Merge stats from this category into existing record
                            existing = player_stats_by_id[player_id]
                            for key, value in player_stat.items():
                                if key in ["player_id", "game_id", "team_id"]:
                                    continue  # Skip IDs
                                if key.startswith("fantasy_points"):
                                    continue  # Skip fantasy points, we'll recalculate
                                if value is not None:
                                    existing[key] = value

        # Recalculate fantasy points for all players after aggregation
        final_stats = []
        for player_id, stats in player_stats_by_id.items():
            fantasy_std = self._calculate_fantasy_points(
                pass_yards=stats.get("pass_yards") or 0,
                pass_td=stats.get("pass_td") or 0,
                ints=stats.get("ints") or 0,
                rush_yards=stats.get("rush_yards") or 0,
                rush_td=stats.get("rush_td") or 0,
                rec_yards=stats.get("rec_yards") or 0,
                rec_td=stats.get("rec_td") or 0,
            )
            receptions = stats.get("receptions") or 0
            stats["fantasy_points_standard"] = fantasy_std
            stats["fantasy_points_half_ppr"] = fantasy_std + (receptions * 0.5)
            stats["fantasy_points_ppr"] = fantasy_std + receptions
            final_stats.append(stats)

        return final_stats

    def _parse_player_stats_by_category(
        self,
        category: str,
        stats_list: List[str],
        player_id: int,
        game_id: int,
        team_id: int,
    ) -> Optional[Dict[str, Any]]:
        """Parse player stats based on category (passing, rushing, receiving)."""

        base_stat = {
            "player_id": player_id,
            "game_id": game_id,
            "team_id": team_id,
            "snap_share": None,
            # Passing
            "pass_att": None,
            "pass_cmp": None,
            "pass_yards": None,
            "pass_td": None,
            "ints": None,
            "sacks": None,
            "sack_yards": None,
            "air_yards": None,
            # Rushing
            "carries": None,
            "rush_yards": None,
            "rush_td": None,
            "rush_first_downs": None,
            "rush_fumbles": None,
            "yards_after_contact": None,
            # Receiving
            "routes": None,
            "targets": None,
            "receptions": None,
            "rec_yards": None,
            "rec_td": None,
            "rec_first_downs": None,
            "rec_fumbles": None,
            "yards_after_catch": None,
            # Red zone
            "red_zone_touches": None,
            "red_zone_targets": None,
            "red_zone_carries": None,
        }

        # ESPN provides stats as a list of strings
        # Format varies by category
        if "passing" in category.lower() and len(stats_list) >= 6:
            # Passing format: C/ATT, YDS, AVG, TD, INT, QBR
            comp_att = stats_list[0]
            if "/" in comp_att:
                parts = comp_att.split("/")
                base_stat["pass_cmp"] = self._safe_int(parts[0])
                base_stat["pass_att"] = self._safe_int(parts[1])

            base_stat["pass_yards"] = self._safe_int(stats_list[1])
            base_stat["pass_td"] = self._safe_int(stats_list[3])
            base_stat["ints"] = self._safe_int(stats_list[4])

        elif "rushing" in category.lower() and len(stats_list) >= 4:
            # Rushing format: CAR, YDS, AVG, TD
            base_stat["carries"] = self._safe_int(stats_list[0])
            base_stat["rush_yards"] = self._safe_int(stats_list[1])
            base_stat["rush_td"] = self._safe_int(stats_list[3])

        elif "receiving" in category.lower() and len(stats_list) >= 5:
            # Receiving format: REC, YDS, AVG, TD, TGTS
            base_stat["receptions"] = self._safe_int(stats_list[0])
            base_stat["rec_yards"] = self._safe_int(stats_list[1])
            base_stat["rec_td"] = self._safe_int(stats_list[3])
            if len(stats_list) >= 5:
                base_stat["targets"] = self._safe_int(stats_list[4])

        else:
            return None

        # Calculate fantasy points
        fantasy_std = self._calculate_fantasy_points(
            pass_yards=base_stat["pass_yards"] or 0,
            pass_td=base_stat["pass_td"] or 0,
            ints=base_stat["ints"] or 0,
            rush_yards=base_stat["rush_yards"] or 0,
            rush_td=base_stat["rush_td"] or 0,
            rec_yards=base_stat["rec_yards"] or 0,
            rec_td=base_stat["rec_td"] or 0,
        )

        receptions = base_stat["receptions"] or 0
        base_stat["fantasy_points_standard"] = fantasy_std
        base_stat["fantasy_points_half_ppr"] = fantasy_std + (receptions * 0.5)
        base_stat["fantasy_points_ppr"] = fantasy_std + receptions

        return base_stat

    def _get_player_game_log(self, season: int, player_id: int) -> List[Dict[str, Any]]:
        """Get game log for a specific player."""
        # ESPN's player game log endpoint
        url = f"{self.core_api_url}/seasons/{season}/athletes/{player_id}/eventlog"

        try:
            data = self._fetch(url)
        except:
            logger.warning(f"Could not fetch game log for player {player_id}")
            return []

        # Parse game log
        # This endpoint structure is different and would need more work
        logger.info("Player game log parsing not fully implemented")
        return []

    # Helper methods

    def _parse_height(self, height_str: str) -> Optional[int]:
        """Parse height string to inches."""
        if not height_str:
            return None

        # ESPN format: "6' 2\"" or "6-2"
        if "'" in height_str:
            parts = height_str.replace('"', "").split("'")
            if len(parts) == 2:
                feet = self._safe_int(parts[0])
                inches = self._safe_int(parts[1])
                return (feet * 12) + inches
        elif "-" in height_str:
            parts = height_str.split("-")
            if len(parts) == 2:
                feet = self._safe_int(parts[0])
                inches = self._safe_int(parts[1])
                return (feet * 12) + inches

        return None

    def _parse_datetime(self, date_str: str) -> datetime:
        """Parse ESPN datetime string."""
        if not date_str:
            return datetime.now()

        try:
            # ESPN format: "2024-09-05T20:20Z"
            return datetime.strptime(date_str, "%Y-%m-%dT%H:%MZ")
        except ValueError:
            try:
                # Try ISO format
                return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            except:
                return datetime.now()

    def _parse_time_to_seconds(self, time_str: str) -> int:
        """Convert time string to seconds."""
        if not time_str or ":" not in time_str:
            return 0

        parts = time_str.split(":")
        if len(parts) == 2:
            minutes = self._safe_int(parts[0])
            seconds = self._safe_int(parts[1])
            return (minutes * 60) + seconds
        return 0

    def _parse_conversion(self, stat_str: str) -> tuple:
        """Parse conversion stat like '5-12'."""
        if not stat_str or "-" not in stat_str:
            return (0, 0)

        parts = stat_str.split("-")
        if len(parts) == 2:
            conversions = self._safe_int(parts[0])
            attempts = self._safe_int(parts[1])
            return (conversions, attempts)
        return (0, 0)

    def _parse_dash_stat(self, stat_str: str) -> tuple:
        """Parse dash-separated stat."""
        if not stat_str or "-" not in stat_str:
            return (0, 0)

        parts = stat_str.split("-")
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
            value = value.replace(",", "").strip()
            if not value:
                return default
            try:
                return int(float(value))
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
    ) -> float:
        """Calculate standard fantasy points."""
        points = (
            (pass_yards * 0.04)
            + (pass_td * 4)
            - (ints * 2)
            + (rush_yards * 0.1)
            + (rush_td * 6)
            + (rec_yards * 0.1)
            + (rec_td * 6)
        )
        return round(points, 1)

    @property
    def provider_name(self) -> str:
        """Return provider name."""
        return "ESPN Hidden API"

    @property
    def supports_real_time(self) -> bool:
        """ESPN API supports near real-time data."""
        return True

    @property
    def requires_authentication(self) -> bool:
        """ESPN API does not require authentication."""
        return False
