"""Game endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.game import Game, GameListResponse
from app.utils.cache import cache_response
from app.utils.pagination import paginate

router = APIRouter(prefix="/v1/games", tags=["games"])


@router.get("", response_model=GameListResponse)
@cache_response("games_list", ttl=600)
async def list_games(
    season: Optional[int] = Query(None, description="Filter by season"),
    week: Optional[int] = Query(None, description="Filter by week"),
    team: Optional[str] = Query(None, description="Filter by team abbreviation"),
    date: Optional[str] = Query(None, description="Filter by date (YYYY-MM-DD)"),
    limit: int = Query(50, ge=1, le=100),
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db),
):
    """
    List games with optional filters.

    - **season**: Filter by season year
    - **week**: Filter by week number
    - **team**: Filter by team abbreviation (home or away)
    - **date**: Filter by game date (YYYY-MM-DD format)
    - **limit**: Results per page
    - **page**: Page number
    """
    # Build query
    query_str = """
        SELECT 
            g.game_id,
            g.season,
            g.week,
            g.kickoff_datetime,
            g.home_team_id,
            g.away_team_id,
            g.venue,
            ht.abbr as home_team_abbr,
            ht.name as home_team_name,
            at.abbr as away_team_abbr,
            at.name as away_team_name
        FROM games g
        JOIN teams ht ON g.home_team_id = ht.team_id
        JOIN teams at ON g.away_team_id = at.team_id
        WHERE 1=1
    """

    params = {}

    if season:
        query_str += " AND g.season = :season"
        params["season"] = season

    if week:
        query_str += " AND g.week = :week"
        params["week"] = week

    if team:
        query_str += " AND (ht.abbr = :team OR at.abbr = :team)"
        params["team"] = team.upper()

    if date:
        # Filter games where kickoff_datetime is on the specified date
        query_str += " AND DATE(g.kickoff_datetime) = :date"
        params["date"] = date

    query_str += " ORDER BY g.kickoff_datetime DESC"

    # Calculate pagination
    count_query = f"SELECT COUNT(*) as total FROM ({query_str}) as subq"
    total = db.execute(text(count_query), params).scalar()

    # Add pagination
    offset = (page - 1) * limit
    query_str += f" LIMIT {limit} OFFSET {offset}"

    result = db.execute(text(query_str), params).fetchall()

    items = [
        Game(
            game_id=row.game_id,
            season=row.season,
            week=row.week,
            kickoff_datetime=row.kickoff_datetime,
            home_team_id=row.home_team_id,
            away_team_id=row.away_team_id,
            venue=row.venue,
            home_team_abbr=row.home_team_abbr,
            home_team_name=row.home_team_name,
            away_team_abbr=row.away_team_abbr,
            away_team_name=row.away_team_name,
        )
        for row in result
    ]

    has_next = offset + limit < total
    has_prev = page > 1

    return GameListResponse(
        items=items, total=total, page=page, page_size=limit, has_next=has_next, has_prev=has_prev
    )
