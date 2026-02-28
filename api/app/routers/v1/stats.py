"""Player statistics endpoints."""
from typing import Optional, List, Any
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import get_db
from app.schemas.stats import PlayerGameStatListResponse, PlayerGameStat
from app.utils.cache import cache_response

router = APIRouter(prefix="/v1/player-game-stats", tags=["stats"])

# Create a second router for season stats
stats_router = APIRouter(prefix="/v1/stats", tags=["season-stats"])


@router.get("", response_model=PlayerGameStatListResponse)
@cache_response("player_game_stats", ttl=300)
async def list_player_game_stats(
    player_id: Optional[int] = Query(None, description="Filter by player ID"),
    season: Optional[int] = Query(None, description="Filter by season"),
    week: Optional[int] = Query(None, description="Filter by week"),
    position: Optional[str] = Query(None, description="Filter by position"),
    limit: int = Query(50, ge=1, le=100),
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db)
):
    """
    Get player game statistics with filters.
    
    - **player_id**: Specific player
    - **season**: Season year
    - **week**: Week number
    - **position**: Position filter
    - **limit**: Results per page
    - **page**: Page number
    """
    query_str = """
        SELECT 
            pgs.game_id,
            pgs.player_id,
            p.name as player_name,
            pgs.team_id,
            g.season,
            g.week,
            g.kickoff_datetime,
            pgs.snap_share,
            pgs.routes,
            pgs.targets,
            pgs.receptions,
            pgs.rec_yards,
            pgs.rec_td,
            pgs.yards_after_catch,
            pgs.carries,
            pgs.rush_yards,
            pgs.rush_td,
            pgs.pass_att,
            pgs.pass_cmp,
            pgs.pass_yards,
            pgs.pass_td,
            pgs.ints,
            pgs.red_zone_touches,
            pgs.fantasy_points_ppr,
            pgs.fantasy_points_half_ppr,
            pgs.fantasy_points_standard
        FROM player_game_stats pgs
        JOIN players p ON pgs.player_id = p.player_id
        JOIN games g ON pgs.game_id = g.game_id
        WHERE 1=1
    """
    
    params = {}
    
    if player_id:
        query_str += " AND pgs.player_id = :player_id"
        params["player_id"] = player_id
    
    if season:
        query_str += " AND g.season = :season"
        params["season"] = season
    
    if week:
        query_str += " AND g.week = :week"
        params["week"] = week
    
    if position:
        query_str += " AND p.position = :position"
        params["position"] = position.upper()
    
    query_str += " ORDER BY g.kickoff_datetime DESC, pgs.fantasy_points_ppr DESC"
    
    # Get total count
    count_query = f"SELECT COUNT(*) FROM ({query_str}) as subq"
    total = db.execute(text(count_query), params).scalar()
    
    # Add pagination
    offset = (page - 1) * limit
    query_str += f" LIMIT {limit} OFFSET {offset}"
    
    result = db.execute(text(query_str), params).fetchall()
    
    items = [PlayerGameStat(**dict(row._mapping)) for row in result]
    
    has_next = offset + limit < total
    has_prev = page > 1
    
    return PlayerGameStatListResponse(
        items=items,
        total=total,
        page=page,
        page_size=limit,
        has_next=has_next,
        has_prev=has_prev
    )


@stats_router.get("")
@cache_response("season_stats", ttl=600)
async def get_season_stats(
    position: Optional[str] = Query(None, description="Filter by position"),
    team: Optional[str] = Query(None, description="Filter by team abbreviation"),
    season: Optional[str] = Query("2024", description="Season year"),
    sort_by: Optional[str] = Query("avg_fantasy_ppr", description="Sort field"),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    """
    Get aggregated season statistics for players.
    
    Returns NFL statistics including:
    - Fantasy points averages
    - Receiving stats (targets, receptions, yards, TDs)
    - Rushing stats (carries, yards, TDs)
    - Snap share
    """
    # Build query from materialized view
    query_str = """
        SELECT 
            pss.player_id,
            pss.name as player_name,
            pss.position,
            t.abbr as team,
            pss.games_played,
            pss.total_targets,
            pss.total_receptions,
            pss.total_rec_yards,
            pss.total_rec_td,
            pss.total_carries,
            pss.total_rush_yards,
            pss.total_rush_td,
            pss.avg_fantasy_ppr,
            pss.avg_snap_share,
            pss.max_fantasy_ppr,
            pss.min_fantasy_ppr
        FROM player_season_stats pss
        JOIN teams t ON pss.team_id = t.team_id
        WHERE pss.season = :season
    """
    
    params = {"season": int(season)}
    
    if position:
        query_str += " AND pss.position = :position"
        params["position"] = position.upper()
    
    if team:
        query_str += " AND t.abbr = :team"
        params["team"] = team.upper()
    
    # Add sorting
    allowed_sort_fields = [
        "avg_fantasy_ppr", "games_played", "total_rec_yards", 
        "total_rush_yards", "total_targets", "total_carries"
    ]
    if sort_by and sort_by in allowed_sort_fields:
        query_str += f" ORDER BY pss.{sort_by} DESC NULLS LAST"
    else:
        query_str += " ORDER BY pss.avg_fantasy_ppr DESC NULLS LAST"
    
    query_str += f" LIMIT {limit}"
    
    try:
        result = db.execute(text(query_str), params).fetchall()
        
        items = []
        for row in result:
            items.append({
                "player_id": row.player_id,
                "player_name": row.player_name,
                "position": row.position,
                "team": row.team,
                "games_played": row.games_played,
                "total_targets": row.total_targets or 0,
                "total_receptions": row.total_receptions or 0,
                "total_rec_yards": row.total_rec_yards or 0,
                "total_rec_td": row.total_rec_td or 0,
                "total_carries": row.total_carries or 0,
                "total_rush_yards": row.total_rush_yards or 0,
                "total_rush_td": row.total_rush_td or 0,
                "avg_fantasy_ppr": float(row.avg_fantasy_ppr) if row.avg_fantasy_ppr else 0.0,
                "avg_snap_share": float(row.avg_snap_share) if row.avg_snap_share else 0.0,
                "max_fantasy_ppr": float(row.max_fantasy_ppr) if row.max_fantasy_ppr else 0.0,
                "min_fantasy_ppr": float(row.min_fantasy_ppr) if row.min_fantasy_ppr else 0.0,
            })
        
        return {
            "items": items,
            "total": len(items),
            "season": season
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching season stats: {str(e)}")

