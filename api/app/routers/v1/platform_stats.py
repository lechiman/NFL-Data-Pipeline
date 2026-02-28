"""Platform statistics endpoint for homepage."""

from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.utils.cache import cache_response

router = APIRouter(prefix="/v1/platform-stats", tags=["platform"])


class PlatformStats(BaseModel):
    """Platform-wide statistics."""

    total_games: int
    total_players: int
    total_stats: int
    total_betting_records: int
    nextgen_enriched: int
    latest_game_date: Optional[str] = None
    current_season: int = 2025
    current_week: Optional[int] = None


@router.get("", response_model=PlatformStats)
@cache_response("platform_stats", ttl=300)
async def get_platform_stats(db: Session = Depends(get_db)):
    """
    Get overall platform statistics.

    Returns counts of games, players, stats, and data freshness info.
    Cached for 5 minutes for performance.
    """
    query = text("""
        WITH stats AS (
            SELECT 
                (SELECT COUNT(*) FROM games WHERE season = 2025) as total_games,
                (SELECT COUNT(DISTINCT player_id) 
                 FROM player_game_stats pgs 
                 JOIN games g ON pgs.game_id = g.game_id 
                 WHERE g.season = 2025) as total_players,
                (SELECT COUNT(*) 
                 FROM player_game_stats pgs 
                 JOIN games g ON pgs.game_id = g.game_id 
                 WHERE g.season = 2025) as total_stats,
                (SELECT COUNT(*) 
                 FROM player_betting_stats 
                 WHERE season = 2025) as total_betting_records,
                (SELECT COUNT(*) 
                 FROM player_game_stats 
                 WHERE air_yards IS NOT NULL 
                 AND yards_after_catch IS NOT NULL) as nextgen_enriched,
                (SELECT MAX(kickoff_datetime) 
                 FROM games 
                 WHERE season = 2025) as latest_game_date,
                (SELECT MAX(week) 
                 FROM games 
                 WHERE season = 2025 
                 AND kickoff_datetime <= datetime('now')) as current_week
        )
        SELECT * FROM stats
    """)

    result = db.execute(query).fetchone()

    if not result:
        # Return defaults if no data
        return PlatformStats(
            total_games=0,
            total_players=0,
            total_stats=0,
            total_betting_records=0,
            nextgen_enriched=0,
            current_season=2025,
        )

    return PlatformStats(
        total_games=result.total_games or 0,
        total_players=result.total_players or 0,
        total_stats=result.total_stats or 0,
        total_betting_records=result.total_betting_records or 0,
        nextgen_enriched=result.nextgen_enriched or 0,
        latest_game_date=str(result.latest_game_date) if result.latest_game_date else None,
        current_season=2025,
        current_week=result.current_week,
    )





