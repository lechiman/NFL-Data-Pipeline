"""Player statistics schemas."""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class PlayerGameStat(BaseModel):
    """Player game statistics."""
    game_id: int
    player_id: int
    player_name: str
    team_id: int
    season: int
    week: int
    kickoff_datetime: datetime
    
    # General
    snap_share: Optional[float] = None
    
    # Receiving
    routes: Optional[int] = None
    targets: Optional[int] = None
    receptions: Optional[int] = None
    rec_yards: Optional[int] = None
    rec_td: Optional[int] = None
    yards_after_catch: Optional[int] = None
    
    # Rushing
    carries: Optional[int] = None
    rush_yards: Optional[int] = None
    rush_td: Optional[int] = None
    
    # Passing (for QBs)
    pass_att: Optional[int] = None
    pass_cmp: Optional[int] = None
    pass_yards: Optional[int] = None
    pass_td: Optional[int] = None
    ints: Optional[int] = None
    
    # Red zone
    red_zone_touches: Optional[int] = None
    
    # Fantasy
    fantasy_points_ppr: Optional[float] = None
    fantasy_points_half_ppr: Optional[float] = None
    fantasy_points_standard: Optional[float] = None
    
    class Config:
        from_attributes = True


class PlayerGameStatListResponse(BaseModel):
    """Paginated list of player game stats."""
    items: list[PlayerGameStat]
    total: int
    page: int
    page_size: int
    has_next: bool
    has_prev: bool


class Matchup(BaseModel):
    """Matchup analysis."""
    game_id: int
    season: int
    week: int
    kickoff_datetime: datetime
    player_id: int
    player_name: str
    position: str
    player_team_id: int
    player_team_abbr: str
    opponent_team_id: int
    opponent_team_abbr: str
    is_home: int
    
    # Player stats
    avg_fantasy_3g: Optional[float] = None
    avg_fantasy_5g: Optional[float] = None
    target_share: Optional[float] = None
    
    # Opponent
    opp_dvp_rank: Optional[int] = None
    
    # Team context
    team_pace: Optional[float] = None
    team_pass_rate: Optional[float] = None
    
    # Trend
    fantasy_trend: Optional[float] = None
    volatility: Optional[float] = None
    
    class Config:
        from_attributes = True


class MatchupListResponse(BaseModel):
    """List of matchups."""
    items: list[Matchup]
    total: int


class PlayerComparison(BaseModel):
    """Player comparison data."""
    player_id: int
    player_name: str
    position: str
    metrics: dict[str, Optional[float]]


class PlayerComparisonResponse(BaseModel):
    """Player comparison response."""
    players: list[PlayerComparison]
    metric_names: list[str]


class TrendData(BaseModel):
    """Trend analysis data."""
    player_id: int
    player_name: str
    position: str
    
    # Trend slopes
    trend_slope_fantasy_3g: Optional[float] = None
    trend_slope_fantasy_5g: Optional[float] = None
    trend_slope_yards_5g: Optional[float] = None
    trend_slope_targets_5g: Optional[float] = None
    
    # Volatility
    volatility_fantasy_5g: Optional[float] = None
    volatility_yards_5g: Optional[float] = None
    
    # Flags
    is_improving: Optional[int] = None
    is_declining: Optional[int] = None
    is_stable: Optional[int] = None
    trend_status: Optional[str] = None
    
    # Recent games (for charting)
    recent_games: list[dict] = []
    
    class Config:
        from_attributes = True

