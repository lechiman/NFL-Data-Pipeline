"""Player schemas."""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field


class PlayerBase(BaseModel):
    """Base player schema."""
    player_id: int
    name: str
    position: str
    age: Optional[int] = None
    height: Optional[int] = None
    weight: Optional[int] = None
    rookie_year: Optional[int] = None
    status: Optional[str] = None


class PlayerWithTeam(PlayerBase):
    """Player with team information."""
    team_id: Optional[int] = None
    team_abbr: Optional[str] = None
    team_name: Optional[str] = None


class PlayerDetail(PlayerWithTeam):
    """Detailed player information with stats."""
    created_at: datetime
    updated_at: datetime
    
    # Latest game stats
    last_game_fantasy: Optional[float] = None
    
    # Rolling averages
    avg_3_game_fantasy: Optional[float] = None
    avg_5_game_fantasy: Optional[float] = None
    
    # Usage
    target_share: Optional[float] = None
    route_participation: Optional[float] = None
    carry_share: Optional[float] = None
    
    # Trend
    fantasy_trend: Optional[float] = None
    trend_status: Optional[str] = None
    
    class Config:
        from_attributes = True


class PlayerListResponse(BaseModel):
    """Paginated list of players."""
    items: list[PlayerWithTeam]
    total: int
    page: int
    page_size: int
    has_next: bool
    has_prev: bool

