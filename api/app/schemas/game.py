"""Game schemas."""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class GameBase(BaseModel):
    """Base game schema."""
    game_id: int
    season: int
    week: int
    kickoff_datetime: datetime
    home_team_id: int
    away_team_id: int
    venue: Optional[str] = None


class Game(GameBase):
    """Game with team information."""
    home_team_abbr: str
    home_team_name: str
    away_team_abbr: str
    away_team_name: str
    
    class Config:
        from_attributes = True


class GameListResponse(BaseModel):
    """Paginated list of games."""
    items: list[Game]
    total: int
    page: int
    page_size: int
    has_next: bool
    has_prev: bool

