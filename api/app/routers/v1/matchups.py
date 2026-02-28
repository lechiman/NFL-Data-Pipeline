"""Matchup analysis endpoints."""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import get_db
from app.schemas.stats import MatchupListResponse, Matchup
from app.utils.cache import cache_response

router = APIRouter(prefix="/v1/matchups", tags=["matchups"])


@router.get("", response_model=MatchupListResponse)
@cache_response("matchups", ttl=300)
async def get_matchups(
    week: int = Query(..., description="Week number"),
    season: int = Query(2024, description="Season year"),
    position: Optional[str] = Query(None, description="Filter by position"),
    player_id: Optional[int] = Query(None, description="Filter by player"),
    db: Session = Depends(get_db)
):
    """
    Get matchup analysis combining player stats with opponent DVP, pace, and pass rate.
    
    Returns comprehensive matchup data including:
    - Player rolling averages
    - Opponent defense rankings (DVP)
    - Team pace and pass rate
    - Trend indicators
    - Volatility metrics
    
    Perfect for identifying favorable/unfavorable matchups.
    """
    query_str = """
        SELECT 
            game_id,
            season,
            week,
            kickoff_datetime,
            player_id,
            player_name,
            position,
            player_team_id,
            player_team_abbr,
            opponent_team_id,
            opponent_team_abbr,
            is_home,
            avg_fantasy_3g,
            avg_fantasy_5g,
            opp_dvp_rank,
            target_share,
            team_pace,
            team_pass_rate,
            fantasy_trend,
            volatility_fantasy_5g as volatility
        FROM matchup_analyzer
        WHERE season = :season AND week = :week
    """
    
    params = {"season": season, "week": week}
    
    if position:
        query_str += " AND position = :position"
        params["position"] = position.upper()
    
    if player_id:
        query_str += " AND player_id = :player_id"
        params["player_id"] = player_id
    
    query_str += " ORDER BY avg_fantasy_5g DESC NULLS LAST"
    
    result = db.execute(text(query_str), params).fetchall()
    
    items = [Matchup(**dict(row._mapping)) for row in result]
    
    return MatchupListResponse(
        items=items,
        total=len(items)
    )

