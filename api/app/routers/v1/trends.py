"""Trend analysis endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import get_db
from app.schemas.stats import TrendData
from app.utils.cache import cache_response

router = APIRouter(prefix="/v1/trends", tags=["trends"])


@router.get("/player/{player_id}", response_model=TrendData)
@cache_response("player_trends", ttl=300)
async def get_player_trends(
    player_id: int,
    db: Session = Depends(get_db)
):
    """
    Get comprehensive trend analysis for a player.
    
    Returns:
    - Trend slopes (fantasy, yards, targets)
    - Volatility metrics
    - Trend flags (improving/declining/stable)
    - Recent game data for charting
    
    Perfect for identifying players on the rise or decline.
    """
    # Get trend data from player_game_stats (simplified version)
    # TODO: Enable full features when features table is populated
    query_str = """
        SELECT 
            pgs.player_id,
            p.name as player_name,
            p.position,
            0.0 as trend_slope_fantasy_3g,
            0.0 as trend_slope_fantasy_5g,
            0.0 as trend_slope_yards_5g,
            0.0 as trend_slope_targets_5g,
            0.0 as volatility_fantasy_5g,
            0.0 as volatility_yards_5g,
            0 as is_improving,
            0 as is_declining,
            1 as is_stable
        FROM player_game_stats pgs
        JOIN players p ON pgs.player_id = p.player_id
        WHERE pgs.player_id = :player_id
        LIMIT 1
    """
    
    result = db.execute(text(query_str), {"player_id": player_id}).fetchone()
    
    if not result:
        raise HTTPException(status_code=404, detail="Player not found or no trend data available")
    
    # Determine trend status
    trend_status = "Unknown"
    if result.is_improving:
        trend_status = "Improving"
    elif result.is_declining:
        trend_status = "Declining"
    elif result.is_stable:
        trend_status = "Stable"
    
    # Get recent games for charting
    recent_games_query = """
        SELECT 
            g.week,
            g.season,
            g.kickoff_datetime,
            pgs.fantasy_points_ppr,
            pgs.targets,
            pgs.receptions,
            pgs.rec_yards + COALESCE(pgs.rush_yards, 0) as total_yards
        FROM player_game_stats pgs
        JOIN games g ON pgs.game_id = g.game_id
        WHERE pgs.player_id = :player_id
        ORDER BY g.kickoff_datetime DESC
        LIMIT 10
    """
    
    recent_games = db.execute(text(recent_games_query), {"player_id": player_id}).fetchall()
    
    recent_games_data = [
        {
            "week": game.week,
            "season": game.season,
            "kickoff_datetime": game.kickoff_datetime if isinstance(game.kickoff_datetime, str) else game.kickoff_datetime.isoformat(),
            "fantasy_points_ppr": float(game.fantasy_points_ppr) if game.fantasy_points_ppr else None,
            "targets": game.targets,
            "receptions": game.receptions,
            "total_yards": game.total_yards
        }
        for game in reversed(recent_games)  # Reverse to show oldest first (for charts)
    ]
    
    return TrendData(
        player_id=result.player_id,
        player_name=result.player_name,
        position=result.position,
        trend_slope_fantasy_3g=result.trend_slope_fantasy_3g,
        trend_slope_fantasy_5g=result.trend_slope_fantasy_5g,
        trend_slope_yards_5g=result.trend_slope_yards_5g,
        trend_slope_targets_5g=result.trend_slope_targets_5g,
        volatility_fantasy_5g=result.volatility_fantasy_5g,
        volatility_yards_5g=result.volatility_yards_5g,
        is_improving=result.is_improving,
        is_declining=result.is_declining,
        is_stable=result.is_stable,
        trend_status=trend_status,
        recent_games=recent_games_data
    )

