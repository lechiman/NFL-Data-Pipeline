"""Main extractor class that coordinates data extraction."""
from typing import List, Dict, Any, Optional
import logging
from worker.providers.base import BaseProvider
from worker.utils.rate_limiter import RateLimiter
from worker.utils.logging_utils import setup_logger


class Extractor:
    """
    Extractor orchestrates data extraction from providers.
    Handles rate limiting, retries, and error recovery.
    """
    
    def __init__(
        self,
        provider: BaseProvider,
        rate_limiter: Optional[RateLimiter] = None
    ):
        self.provider = provider
        self.rate_limiter = rate_limiter or RateLimiter()
        self.logger = setup_logger(f"extractor.{provider.provider_name}")
    
    def extract_teams(self, season: int) -> List[Dict[str, Any]]:
        """Extract team data for a season."""
        self.logger.info(f"Extracting teams for season {season}")
        self.rate_limiter.wait_if_needed()
        
        try:
            teams = self.provider.get_teams(season)
            self.logger.info(f"Extracted {len(teams)} teams")
            return teams
        except Exception as e:
            self.logger.error(f"Error extracting teams: {e}")
            raise
    
    def extract_players(
        self,
        season: int,
        team_abbr: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Extract player data for a season."""
        self.logger.info(f"Extracting players for season {season}")
        self.rate_limiter.wait_if_needed()
        
        try:
            players = self.provider.get_players(season, team_abbr)
            self.logger.info(f"Extracted {len(players)} players")
            return players
        except Exception as e:
            self.logger.error(f"Error extracting players: {e}")
            raise
    
    def extract_schedule(
        self,
        season: int,
        week: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Extract schedule data."""
        week_str = f"week {week}" if week else "full season"
        self.logger.info(f"Extracting schedule for season {season}, {week_str}")
        self.rate_limiter.wait_if_needed()
        
        try:
            games = self.provider.get_schedule(season, week)
            self.logger.info(f"Extracted {len(games)} games")
            return games
        except Exception as e:
            self.logger.error(f"Error extracting schedule: {e}")
            raise
    
    def extract_team_game_stats(
        self,
        season: int,
        week: Optional[int] = None,
        game_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Extract team-level game statistics."""
        self.logger.info(f"Extracting team game stats for season {season}")
        self.rate_limiter.wait_if_needed()
        
        try:
            stats = self.provider.get_team_game_stats(season, week, game_id)
            self.logger.info(f"Extracted {len(stats)} team game stats")
            return stats
        except Exception as e:
            self.logger.error(f"Error extracting team game stats: {e}")
            raise
    
    def extract_player_game_stats(
        self,
        season: int,
        week: Optional[int] = None,
        position: Optional[str] = None,
        player_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Extract player-level game statistics."""
        filters = []
        if week:
            filters.append(f"week {week}")
        if position:
            filters.append(f"position {position}")
        filter_str = ", ".join(filters) if filters else "all"
        
        self.logger.info(f"Extracting player game stats for season {season} ({filter_str})")
        self.rate_limiter.wait_if_needed()
        
        try:
            stats = self.provider.get_player_game_stats(season, week, position, player_id)
            self.logger.info(f"Extracted {len(stats)} player game stats")
            return stats
        except Exception as e:
            self.logger.error(f"Error extracting player game stats: {e}")
            raise

