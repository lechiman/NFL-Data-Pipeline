"""Team schemas."""
from typing import Optional
from pydantic import BaseModel


class TeamBase(BaseModel):
    """Base team schema."""
    team_id: int
    name: str
    abbr: str
    conference: Optional[str] = None
    division: Optional[str] = None


class TeamWithStats(TeamBase):
    """Team with aggregated statistics."""
    # Pace metrics
    avg_pace: Optional[float] = None
    avg_pass_rate: Optional[float] = None
    avg_plays_per_game: Optional[float] = None
    avg_points_per_game: Optional[float] = None
    
    # Defensive rankings (DVP)
    dvp_qb_rank: Optional[int] = None
    dvp_rb_rank: Optional[int] = None
    dvp_wr_rank: Optional[int] = None
    dvp_te_rank: Optional[int] = None
    
    # Overall ranking metrics
    off_rank: Optional[int] = None  # Offensive ranking by points
    def_rank: Optional[int] = None  # Defensive ranking by points allowed
    
    class Config:
        from_attributes = True


class TeamDetail(TeamWithStats):
    """Detailed team information with full stats."""
    # Additional offensive stats
    total_points: Optional[int] = None
    total_yards: Optional[int] = None
    total_pass_attempts: Optional[int] = None
    total_rush_attempts: Optional[int] = None
    
    # Additional defensive stats
    total_points_allowed: Optional[int] = None
    total_yards_allowed: Optional[int] = None
    avg_turnovers_forced: Optional[float] = None
    
    # Season info
    season: Optional[int] = None
    games_played: Optional[int] = None


class TeamListResponse(BaseModel):
    """Paginated list of teams."""
    items: list[TeamWithStats]
    total: int
    season: int


class TeamStandings(BaseModel):
    """Team standings with record."""
    team_id: int
    name: str
    abbr: str
    conference: str
    division: str
    wins: int
    losses: int
    ties: int
    win_pct: float
    points_for: int
    points_against: int
    point_diff: int
    
    class Config:
        from_attributes = True

