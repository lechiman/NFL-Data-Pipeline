"""Base provider interface for pluggable data sources."""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime


class BaseProvider(ABC):
    """
    Base interface for data providers.
    
    This allows easy swapping between free sources (like Pro Football Reference)
    and paid APIs (like SportRadar, ESPN API, etc.) without changing ETL code.
    """
    
    @abstractmethod
    def get_teams(self, season: int) -> List[Dict[str, Any]]:
        """
        Fetch team data for a season.
        
        Returns:
            List of team dictionaries with keys:
            - team_id, name, abbr, conference, division
        """
        pass
    
    @abstractmethod
    def get_players(self, season: int, team_abbr: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Fetch player data for a season.
        
        Args:
            season: NFL season year
            team_abbr: Optional team abbreviation to filter
        
        Returns:
            List of player dictionaries with keys:
            - player_id, team_id, position, name, age, height, weight, etc.
        """
        pass
    
    @abstractmethod
    def get_schedule(self, season: int, week: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Fetch game schedule for a season.
        
        Args:
            season: NFL season year
            week: Optional week number to filter
        
        Returns:
            List of game dictionaries with keys:
            - game_id, season, week, kickoff_datetime, home_team_id, away_team_id, venue
        """
        pass
    
    @abstractmethod
    def get_team_game_stats(
        self,
        season: int,
        week: Optional[int] = None,
        game_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Fetch team-level game statistics.
        
        Returns:
            List of stat dictionaries with team game stats
        """
        pass
    
    @abstractmethod
    def get_player_game_stats(
        self,
        season: int,
        week: Optional[int] = None,
        position: Optional[str] = None,
        player_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Fetch player-level game statistics.
        
        Args:
            season: NFL season year
            week: Optional week number
            position: Optional position filter (QB, RB, WR, TE)
            player_id: Optional specific player
        
        Returns:
            List of stat dictionaries with player game stats
        """
        pass
    
    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the name of this provider."""
        pass
    
    @property
    def supports_real_time(self) -> bool:
        """Whether this provider supports real-time/live data."""
        return False
    
    @property
    def requires_authentication(self) -> bool:
        """Whether this provider requires API authentication."""
        return False

