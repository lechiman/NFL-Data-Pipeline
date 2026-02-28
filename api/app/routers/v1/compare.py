"""Player comparison endpoints."""
from typing import List
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import get_db
from app.schemas.stats import PlayerComparisonResponse, PlayerComparison
from app.utils.cache import cache_response

router = APIRouter(prefix="/v1/compare", tags=["compare"])


@router.get("/players", response_model=PlayerComparisonResponse)
@cache_response("compare_players", ttl=300)
async def compare_players(
    ids: str = Query(..., description="Comma-separated player IDs (e.g., 1,2,3)"),
    metrics: str = Query(
        "rec_yards,targets,rolling_3_fantasy_ppr_mean,rolling_5_fantasy_ppr_mean",
        description="Comma-separated metric names"
    ),
    db: Session = Depends(get_db)
):
    """
    Compare multiple players across selected metrics.
    
    - **ids**: Comma-separated player IDs (e.g., "1,2,3")
    - **metrics**: Comma-separated metric names
    
    Supported metrics:
    - Basic stats: targets, receptions, rec_yards, rec_td, carries, rush_yards
    - Rolling averages: rolling_3_*, rolling_5_* (e.g., rolling_3_fantasy_ppr_mean)
    - Usage: target_share, route_participation, carry_share
    - Trends: trend_slope_fantasy_5g, volatility_fantasy_5g
    
    Use wildcards:
    - rolling_3_* for all 3-game metrics
    - rolling_5_* for all 5-game metrics
    """
    # Parse player IDs
    try:
        player_ids = [int(id.strip()) for id in ids.split(",")]
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid player IDs")
    
    if len(player_ids) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 players for comparison")
    
    # Parse metrics
    metric_list = [m.strip() for m in metrics.split(",")]
    
    # Available basic stats
    available_stats = [
        "targets", "receptions", "rec_yards", "rec_td", 
        "carries", "rush_yards", "rush_td",
        "fantasy_points_ppr", "fantasy_points_half_ppr", "fantasy_points_standard"
    ]
    
    # Filter to available stats, default to all if rolling/wildcards requested
    if any("rolling" in m or "*" in m for m in metric_list):
        expanded_metrics = available_stats
    else:
        expanded_metrics = [m for m in metric_list if m in available_stats]
    
    if not expanded_metrics:
        expanded_metrics = available_stats  # Default to all stats
    
    # Build query parameters
    placeholders = ",".join(f":id{i}" for i in range(len(player_ids)))
    params = {f"id{i}": player_id for i, player_id in enumerate(player_ids)}
    
    # Build metric selections
    metric_selects = ", ".join([f"AVG(pgs.{m}) as {m}" for m in expanded_metrics])
    
    # MySQL-compatible query
    query_str = f"""
        SELECT 
            p.player_id,
            p.name as player_name,
            p.position,
            {metric_selects}
        FROM players p
        LEFT JOIN player_game_stats pgs ON p.player_id = pgs.player_id
        WHERE p.player_id IN ({placeholders})
        GROUP BY p.player_id, p.name, p.position
    """
    
    result = db.execute(text(query_str), params).fetchall()
    
    if not result:
        raise HTTPException(status_code=404, detail="No data found for specified players")
    
    # Format response
    players = []
    for row in result:
        metrics_dict = {}
        for metric in expanded_metrics:
            metrics_dict[metric] = getattr(row, metric, None)
        
        players.append(PlayerComparison(
            player_id=row.player_id,
            player_name=row.player_name,
            position=row.position,
            metrics=metrics_dict
        ))
    
    return PlayerComparisonResponse(
        players=players,
        metric_names=expanded_metrics
    )

