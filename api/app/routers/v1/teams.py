"""Team endpoints."""
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import get_db
from app.schemas.team import TeamListResponse, TeamWithStats, TeamDetail
from app.utils.cache import cache_response

router = APIRouter(prefix="/v1/teams", tags=["teams"])


@router.get("", response_model=TeamListResponse)
@cache_response("teams_list", ttl=600)
async def list_teams(
    season: int = Query(2024, description="Season year"),
    conference: Optional[str] = Query(None, description="Filter by conference (AFC/NFC)"),
    division: Optional[str] = Query(None, description="Filter by division"),
    db: Session = Depends(get_db)
):
    """
    List all teams with stats and rankings for a given season.
    
    - **season**: Season year (default: 2024)
    - **conference**: Filter by conference (AFC or NFC)
    - **division**: Filter by division (North, South, East, West)
    
    Returns teams with:
    - Basic team info (name, abbreviation, conference, division)
    - Pace metrics (plays per game, pass rate, points per game)
    - Defensive rankings (DVP by position)
    - Overall offensive and defensive rankings
    """
    # Build the query to get teams with stats
    query = """
        WITH team_stats AS (
            SELECT 
                tgs.team_id,
                AVG(tgs.pace) as avg_pace,
                AVG(tgs.pass_rate) as avg_pass_rate,
                AVG(tgs.plays) as avg_plays_per_game,
                AVG(tgs.points) as avg_points_per_game,
                SUM(tgs.points) as total_points,
                COUNT(*) as games_played
            FROM team_game_stats tgs
            JOIN games g ON tgs.game_id = g.game_id
            WHERE g.season = :season
            GROUP BY tgs.team_id
        ),
        offensive_ranks AS (
            SELECT 
                tgs.team_id,
                AVG(tgs.yards) as avg_yards,
                RANK() OVER (ORDER BY AVG(tgs.yards) DESC) as off_rank
            FROM team_game_stats tgs
            JOIN games g ON tgs.game_id = g.game_id
            WHERE g.season = :season
            GROUP BY tgs.team_id
        ),
        defensive_ranks AS (
            SELECT 
                tgs.team_id,
                AVG(opponent_stats.yards) as avg_yards_allowed,
                RANK() OVER (ORDER BY AVG(opponent_stats.yards) ASC) as def_rank
            FROM team_game_stats tgs
            JOIN games g ON tgs.game_id = g.game_id
            JOIN team_game_stats opponent_stats ON g.game_id = opponent_stats.game_id 
                AND opponent_stats.team_id != tgs.team_id
            WHERE g.season = :season
            GROUP BY tgs.team_id
        ),
        defense_allowed AS (
            SELECT 
                CASE 
                    WHEN pgs.team_id = g.home_team_id THEN g.away_team_id
                    ELSE g.home_team_id
                END as defense_team_id,
                p.position,
                AVG(pgs.fantasy_points_ppr) as avg_fantasy_allowed,
                COUNT(*) as games
            FROM player_game_stats pgs
            JOIN players p ON pgs.player_id = p.player_id
            JOIN games g ON pgs.game_id = g.game_id
            WHERE p.position IN ('QB', 'RB', 'WR', 'TE') AND g.season = :season
            GROUP BY defense_team_id, p.position
        ),
        defense_with_ranks AS (
            SELECT 
                defense_team_id,
                position,
                RANK() OVER (PARTITION BY position ORDER BY avg_fantasy_allowed ASC) as dvp_rank
            FROM defense_allowed
        ),
        dvp_ranks AS (
            SELECT 
                defense_team_id as team_id,
                MAX(CASE WHEN position = 'QB' THEN dvp_rank END) as dvp_qb_rank,
                MAX(CASE WHEN position = 'RB' THEN dvp_rank END) as dvp_rb_rank,
                MAX(CASE WHEN position = 'WR' THEN dvp_rank END) as dvp_wr_rank,
                MAX(CASE WHEN position = 'TE' THEN dvp_rank END) as dvp_te_rank
            FROM defense_with_ranks
            GROUP BY defense_team_id
        )
        SELECT 
            t.team_id,
            t.name,
            t.abbr,
            t.conference,
            t.division,
            ts.avg_pace,
            ts.avg_pass_rate,
            ts.avg_plays_per_game,
            ts.avg_points_per_game,
            dvp.dvp_qb_rank,
            dvp.dvp_rb_rank,
            dvp.dvp_wr_rank,
            dvp.dvp_te_rank,
            ofr.off_rank,
            dr.def_rank
        FROM teams t
        LEFT JOIN team_stats ts ON t.team_id = ts.team_id
        LEFT JOIN offensive_ranks ofr ON t.team_id = ofr.team_id
        LEFT JOIN defensive_ranks dr ON t.team_id = dr.team_id
        LEFT JOIN dvp_ranks dvp ON t.team_id = dvp.team_id
        WHERE 1=1
    """
    
    params = {"season": season}
    
    if conference:
        query += " AND t.conference = :conference"
        params["conference"] = conference.upper()
    
    if division:
        query += " AND t.division = :division"
        params["division"] = division
    
    query += " ORDER BY t.conference, t.division, t.abbr"
    
    result = db.execute(text(query), params).fetchall()
    
    # Convert to response model
    teams = []
    for row in result:
        teams.append(TeamWithStats(
            team_id=row.team_id,
            name=row.name,
            abbr=row.abbr,
            conference=row.conference,
            division=row.division,
            avg_pace=row.avg_pace,
            avg_pass_rate=row.avg_pass_rate,
            avg_plays_per_game=row.avg_plays_per_game,
            avg_points_per_game=row.avg_points_per_game,
            dvp_qb_rank=row.dvp_qb_rank,
            dvp_rb_rank=row.dvp_rb_rank,
            dvp_wr_rank=row.dvp_wr_rank,
            dvp_te_rank=row.dvp_te_rank,
            off_rank=row.off_rank,
            def_rank=row.def_rank,
        ))
    
    return TeamListResponse(
        items=teams,
        total=len(teams),
        season=season
    )


@router.get("/{team_id}", response_model=TeamDetail)
@cache_response("team_detail", ttl=600)
async def get_team(
    team_id: int,
    season: int = Query(2024, description="Season year"),
    db: Session = Depends(get_db)
):
    """
    Get detailed team information including full stats.
    
    Returns:
    - Basic team info
    - Pace and offensive metrics
    - Defensive metrics
    - Rankings
    """
    query = """
        WITH team_off_stats AS (
            SELECT 
                tgs.team_id,
                AVG(tgs.pace) as avg_pace,
                AVG(tgs.pass_rate) as avg_pass_rate,
                AVG(tgs.plays) as avg_plays_per_game,
                AVG(tgs.points) as avg_points_per_game,
                SUM(tgs.points) as total_points,
                SUM(tgs.yards) as total_yards,
                SUM(tgs.pass_attempts) as total_pass_attempts,
                SUM(tgs.rush_attempts) as total_rush_attempts,
                COUNT(*) as games_played
            FROM team_game_stats tgs
            JOIN games g ON tgs.game_id = g.game_id
            WHERE g.season = :season AND tgs.team_id = :team_id
            GROUP BY tgs.team_id
        ),
        team_def_stats AS (
            SELECT 
                tgs.team_id,
                SUM(opponent_stats.points) as total_points_allowed,
                SUM(opponent_stats.yards) as total_yards_allowed,
                AVG(opponent_stats.turnovers) as avg_turnovers_forced
            FROM team_game_stats tgs
            JOIN games g ON tgs.game_id = g.game_id
            JOIN team_game_stats opponent_stats ON g.game_id = opponent_stats.game_id 
                AND opponent_stats.team_id != tgs.team_id
            WHERE g.season = :season AND tgs.team_id = :team_id
            GROUP BY tgs.team_id
        ),
        offensive_ranks AS (
            SELECT 
                tgs.team_id,
                RANK() OVER (ORDER BY AVG(tgs.points) DESC) as off_rank
            FROM team_game_stats tgs
            JOIN games g ON tgs.game_id = g.game_id
            WHERE g.season = :season
            GROUP BY tgs.team_id
        ),
        defensive_ranks AS (
            SELECT 
                tgs.team_id,
                RANK() OVER (ORDER BY AVG(opponent_stats.points) ASC) as def_rank
            FROM team_game_stats tgs
            JOIN games g ON tgs.game_id = g.game_id
            JOIN team_game_stats opponent_stats ON g.game_id = opponent_stats.game_id 
                AND opponent_stats.team_id != tgs.team_id
            WHERE g.season = :season
            GROUP BY tgs.team_id
        ),
        defense_allowed AS (
            SELECT 
                CASE 
                    WHEN pgs.team_id = g.home_team_id THEN g.away_team_id
                    ELSE g.home_team_id
                END as defense_team_id,
                p.position,
                AVG(pgs.fantasy_points_ppr) as avg_fantasy_allowed,
                COUNT(*) as games
            FROM player_game_stats pgs
            JOIN players p ON pgs.player_id = p.player_id
            JOIN games g ON pgs.game_id = g.game_id
            WHERE p.position IN ('QB', 'RB', 'WR', 'TE') 
                AND g.season = :season
                AND (CASE 
                    WHEN pgs.team_id = g.home_team_id THEN g.away_team_id
                    ELSE g.home_team_id
                END) = :team_id
            GROUP BY defense_team_id, p.position
        ),
        defense_with_ranks AS (
            SELECT 
                defense_team_id,
                position,
                RANK() OVER (PARTITION BY position ORDER BY avg_fantasy_allowed ASC) as dvp_rank
            FROM defense_allowed
        ),
        dvp_ranks AS (
            SELECT 
                defense_team_id as team_id,
                MAX(CASE WHEN position = 'QB' THEN dvp_rank END) as dvp_qb_rank,
                MAX(CASE WHEN position = 'RB' THEN dvp_rank END) as dvp_rb_rank,
                MAX(CASE WHEN position = 'WR' THEN dvp_rank END) as dvp_wr_rank,
                MAX(CASE WHEN position = 'TE' THEN dvp_rank END) as dvp_te_rank
            FROM defense_with_ranks
            GROUP BY defense_team_id
        )
        SELECT 
            t.team_id,
            t.name,
            t.abbr,
            t.conference,
            t.division,
            tos.avg_pace,
            tos.avg_pass_rate,
            tos.avg_plays_per_game,
            tos.avg_points_per_game,
            tos.total_points,
            tos.total_yards,
            tos.total_pass_attempts,
            tos.total_rush_attempts,
            tos.games_played,
            tds.total_points_allowed,
            tds.total_yards_allowed,
            tds.avg_turnovers_forced,
            dvp.dvp_qb_rank,
            dvp.dvp_rb_rank,
            dvp.dvp_wr_rank,
            dvp.dvp_te_rank,
            ofr.off_rank,
            dr.def_rank
        FROM teams t
        LEFT JOIN team_off_stats tos ON t.team_id = tos.team_id
        LEFT JOIN team_def_stats tds ON t.team_id = tds.team_id
        LEFT JOIN offensive_ranks ofr ON t.team_id = ofr.team_id
        LEFT JOIN defensive_ranks dr ON t.team_id = dr.team_id
        LEFT JOIN dvp_ranks dvp ON t.team_id = dvp.team_id
        WHERE t.team_id = :team_id
    """
    
    result = db.execute(text(query), {"team_id": team_id, "season": season}).fetchone()
    
    if not result:
        raise HTTPException(status_code=404, detail="Team not found")
    
    return TeamDetail(
        team_id=result.team_id,
        name=result.name,
        abbr=result.abbr,
        conference=result.conference,
        division=result.division,
        avg_pace=result.avg_pace,
        avg_pass_rate=result.avg_pass_rate,
        avg_plays_per_game=result.avg_plays_per_game,
        avg_points_per_game=result.avg_points_per_game,
        total_points=result.total_points,
        total_yards=result.total_yards,
        total_pass_attempts=result.total_pass_attempts,
        total_rush_attempts=result.total_rush_attempts,
        games_played=result.games_played,
        total_points_allowed=result.total_points_allowed,
        total_yards_allowed=result.total_yards_allowed,
        avg_turnovers_forced=result.avg_turnovers_forced,
        dvp_qb_rank=result.dvp_qb_rank,
        dvp_rb_rank=result.dvp_rb_rank,
        dvp_wr_rank=result.dvp_wr_rank,
        dvp_te_rank=result.dvp_te_rank,
        off_rank=result.off_rank,
        def_rank=result.def_rank,
        season=season
    )

