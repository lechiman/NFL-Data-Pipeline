"""Player endpoints."""
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select, func, text

from app.db.session import get_db
from app.models.player import Player
from app.models.team import Team
from app.schemas.player import PlayerListResponse, PlayerDetail, PlayerWithTeam
from app.utils.pagination import paginate
from app.utils.cache import cache_response

router = APIRouter(prefix="/v1/players", tags=["players"])


@router.get("", response_model=PlayerListResponse)
@cache_response("players_list", ttl=300)
async def list_players(
    position: Optional[str] = Query(None, description="Filter by position (QB, RB, WR, TE)"),
    team: Optional[str] = Query(None, description="Filter by team abbreviation"),
    name: Optional[str] = Query(None, description="Search by player name (partial match)"),
    status: str = Query("Active", description="Filter by status"),
    limit: int = Query(50, ge=1, le=100, description="Number of results per page"),
    page: int = Query(1, ge=1, description="Page number"),
    db: Session = Depends(get_db)
):
    """
    List players with optional filters.
    
    - **position**: Filter by position (QB, RB, WR, TE)
    - **team**: Filter by team abbreviation (e.g., KC, SF)
    - **name**: Search by player name (partial match, case-insensitive)
    - **status**: Filter by status (default: Active)
    - **limit**: Results per page (max 100)
    - **page**: Page number (1-indexed)
    """
    # Build query
    query = (
        db.query(
            Player.player_id,
            Player.name,
            Player.position,
            Player.age,
            Player.height,
            Player.weight,
            Player.rookie_year,
            Player.status,
            Player.team_id,
            Team.abbr.label("team_abbr"),
            Team.name.label("team_name")
        )
        .outerjoin(Team, Player.team_id == Team.team_id)
    )
    
    # Apply filters
    if position:
        query = query.filter(Player.position == position.upper())
    
    if team:
        query = query.filter(Team.abbr == team.upper())
    
    if name:
        query = query.filter(Player.name.ilike(f"%{name}%"))
    
    if status:
        query = query.filter(Player.status == status)
    
    # Order by name
    query = query.order_by(Player.name)
    
    # Paginate
    result = paginate(query, page=page, page_size=limit)
    
    # Convert to response model
    items = [PlayerWithTeam(**{
        "player_id": row.player_id,
        "name": row.name,
        "position": row.position,
        "age": row.age,
        "height": row.height,
        "weight": row.weight,
        "rookie_year": row.rookie_year,
        "status": row.status,
        "team_id": row.team_id,
        "team_abbr": row.team_abbr,
        "team_name": row.team_name,
    }) for row in result["items"]]
    
    return PlayerListResponse(
        items=items,
        total=result["total"],
        page=result["page"],
        page_size=result["page_size"],
        has_next=result["has_next"],
        has_prev=result["has_prev"]
    )


@router.get("/{player_id}", response_model=PlayerDetail)
@cache_response("player_detail", ttl=300)
async def get_player(
    player_id: int,
    db: Session = Depends(get_db)
):
    """
    Get detailed player information including latest stats and trends.
    
    Returns:
    - Basic player info
    - Team information
    - Latest game stats
    - Rolling averages (3-game, 5-game)
    - Usage metrics
    - Trend status
    """
    # Query player with stats from player_latest_stats view
    query = """
        SELECT 
            p.player_id,
            p.name,
            p.position,
            p.age,
            p.height,
            p.weight,
            p.rookie_year,
            p.status,
            p.team_id,
            p.created_at,
            p.updated_at,
            t.abbr as team_abbr,
            t.name as team_name,
            pls.last_game_fantasy,
            pls.avg_3_game_fantasy,
            pls.avg_5_game_fantasy,
            pls.fantasy_trend,
            pls.target_share,
            pls.route_participation,
            pls.carry_share
        FROM players p
        LEFT JOIN teams t ON p.team_id = t.team_id
        LEFT JOIN player_latest_stats pls ON p.player_id = pls.player_id
        WHERE p.player_id = :player_id
    """
    
    result = db.execute(text(query), {"player_id": player_id}).fetchone()
    
    if not result:
        raise HTTPException(status_code=404, detail="Player not found")
    
    # Determine trend status
    trend_status = "Unknown"
    if result.fantasy_trend:
        if result.fantasy_trend > 1.0:
            trend_status = "Improving"
        elif result.fantasy_trend < -1.0:
            trend_status = "Declining"
        else:
            trend_status = "Stable"
    
    return PlayerDetail(
        player_id=result.player_id,
        name=result.name,
        position=result.position,
        age=result.age,
        height=result.height,
        weight=result.weight,
        rookie_year=result.rookie_year,
        status=result.status,
        team_id=result.team_id,
        team_abbr=result.team_abbr,
        team_name=result.team_name,
        created_at=result.created_at,
        updated_at=result.updated_at,
        last_game_fantasy=result.last_game_fantasy,
        avg_3_game_fantasy=result.avg_3_game_fantasy,
        avg_5_game_fantasy=result.avg_5_game_fantasy,
        fantasy_trend=result.fantasy_trend,
        target_share=result.target_share,
        route_participation=result.route_participation,
        carry_share=result.carry_share,
        trend_status=trend_status
    )


@router.get("/{player_id}/stats")
@cache_response("player_stats", ttl=300)
async def get_player_stats(
    player_id: int,
    last_n_games: int = Query(10, ge=1, le=20, description="Number of recent games to return"),
    db: Session = Depends(get_db)
):
    """
    Get player's recent game statistics.
    
    Returns recent game-by-game performance including:
    - Fantasy points
    - Receiving stats (targets, receptions, yards, TDs)
    - Rushing stats (carries, yards, TDs)
    - Passing stats (attempts, completions, yards, TDs, INTs) for QBs
    - Snap share and usage metrics
    """
    query = """
        SELECT 
            pgs.game_id,
            g.season,
            g.week,
            g.kickoff_datetime,
            pgs.snap_share,
            pgs.targets,
            pgs.receptions,
            pgs.rec_yards,
            pgs.rec_td,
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
        JOIN games g ON pgs.game_id = g.game_id
        WHERE pgs.player_id = :player_id
        ORDER BY g.kickoff_datetime DESC
        LIMIT :limit
    """
    
    result = db.execute(text(query), {"player_id": player_id, "limit": last_n_games}).fetchall()
    
    items = []
    for row in result:
        items.append({
            "game_id": row.game_id,
            "season": row.season,
            "week": row.week,
            "kickoff_datetime": str(row.kickoff_datetime) if row.kickoff_datetime else None,
            "snap_share": float(row.snap_share) if row.snap_share else None,
            "targets": row.targets,
            "receptions": row.receptions,
            "rec_yards": row.rec_yards,
            "rec_td": row.rec_td,
            "carries": row.carries,
            "rush_yards": row.rush_yards,
            "rush_td": row.rush_td,
            "pass_att": row.pass_att,
            "pass_cmp": row.pass_cmp,
            "pass_yards": row.pass_yards,
            "pass_td": row.pass_td,
            "ints": row.ints,
            "red_zone_touches": row.red_zone_touches,
            "fantasy_points_ppr": float(row.fantasy_points_ppr) if row.fantasy_points_ppr else None,
            "fantasy_points_half_ppr": float(row.fantasy_points_half_ppr) if row.fantasy_points_half_ppr else None,
            "fantasy_points_standard": float(row.fantasy_points_standard) if row.fantasy_points_standard else None,
        })
    
    return {
        "player_id": player_id,
        "items": items,
        "total_games": len(items)
    }

