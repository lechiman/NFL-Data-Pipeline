"""Betting statistics endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.utils.cache import cache_response

router = APIRouter(prefix="/v1/betting", tags=["betting"])


class PlayerBettingStats(BaseModel):
    """Betting statistics for a player."""

    player_id: int
    player_name: str
    position: str
    team_abbr: Optional[str]
    season: int
    games_played: int

    # Passing props
    pass_yards_over_150: Optional[float] = None
    pass_yards_over_200: Optional[float] = None
    pass_yards_over_220: Optional[float] = None
    pass_yards_over_250: Optional[float] = None
    pass_yards_over_300: Optional[float] = None
    pass_td_1_plus: Optional[float] = None
    pass_td_2_plus: Optional[float] = None
    pass_td_3_plus: Optional[float] = None
    pass_cmp_15_plus: Optional[float] = None
    pass_cmp_20_plus: Optional[float] = None
    pass_cmp_25_plus: Optional[float] = None
    ints_0_5_plus: Optional[float] = None
    ints_1_plus: Optional[float] = None

    # Rushing props
    rush_yards_over_25: Optional[float] = None
    rush_yards_over_50: Optional[float] = None
    rush_yards_over_60: Optional[float] = None
    rush_yards_over_75: Optional[float] = None
    rush_yards_over_100: Optional[float] = None

    # Receiving props
    rec_yards_over_25: Optional[float] = None
    rec_yards_over_50: Optional[float] = None
    rec_yards_over_60: Optional[float] = None
    rec_yards_over_75: Optional[float] = None
    rec_yards_over_100: Optional[float] = None
    receptions_over_3: Optional[float] = None
    receptions_over_4: Optional[float] = None
    receptions_over_5: Optional[float] = None
    receptions_over_6: Optional[float] = None
    receptions_over_7: Optional[float] = None

    # TD props
    anytime_td_rate: Optional[float] = None
    two_plus_td_rate: Optional[float] = None

    # Combo props
    rush_rec_yards_combined: Optional[float] = None
    pass_rush_yards_combined: Optional[float] = None
    total_td_rate: Optional[float] = None

    # Fantasy props
    fantasy_over_10_rate: Optional[float] = None
    fantasy_over_15_rate: Optional[float] = None
    fantasy_over_20_rate: Optional[float] = None

    # Averages
    avg_rec_yards: Optional[float] = None
    avg_receptions: Optional[float] = None
    avg_rush_yards: Optional[float] = None
    avg_rush_attempts: Optional[float] = None
    avg_fantasy_ppr: Optional[float] = None
    avg_pass_yards: Optional[float] = None
    avg_pass_completions: Optional[float] = None
    avg_pass_td: Optional[float] = None
    avg_interceptions: Optional[float] = None

    # Consistency
    consistency_score: Optional[float] = None
    boom_rate: Optional[float] = None
    bust_rate: Optional[float] = None

    # NextGen Stats
    avg_air_yards: Optional[float] = None
    avg_yards_after_catch: Optional[float] = None

    # Usage Metrics
    avg_targets: Optional[float] = None
    avg_routes: Optional[float] = None
    avg_snap_share: Optional[float] = None
    avg_target_share: Optional[float] = None
    avg_red_zone_touches: Optional[float] = None
    total_games: Optional[int] = None


class BettingLeaderboard(BaseModel):
    """Leaderboard entry for betting props."""

    player_id: int
    player_name: str
    position: str
    team_abbr: Optional[str]
    season: int
    value: float
    games_played: int


@router.get("/player/{player_id}", response_model=PlayerBettingStats)
@cache_response("betting_player", ttl=300)
async def get_player_betting_stats(
    player_id: int,
    season: Optional[int] = Query(2025, description="Season (default: 2025)"),
    db: Session = Depends(get_db),
):
    """
    Get comprehensive betting statistics for a player.

    Returns prop hit rates, consistency metrics, and averages for:
    - Passing props (yards, TDs, completions, interceptions)
    - Rushing props (yards, attempts, TDs)
    - Receiving props (yards, receptions, TDs)
    - Combo props (pass+rush, rush+rec)
    """
    query = text("""
        WITH player_averages AS (
            SELECT 
                pgs.player_id,
                g.season,
                AVG(pgs.air_yards) as avg_air_yards,
                AVG(pgs.yards_after_catch) as avg_yards_after_catch,
                AVG(pgs.targets) as avg_targets,
                AVG(pgs.routes) as avg_routes,
                AVG(pgs.snap_share) as avg_snap_share,
                AVG(pgs.red_zone_touches) as avg_red_zone_touches,
                -- Target Share: average of per-game target shares
                AVG(
                    CAST(pgs.targets AS FLOAT) / NULLIF(
                        (SELECT SUM(pgs2.targets) 
                         FROM player_game_stats pgs2 
                         WHERE pgs2.game_id = pgs.game_id 
                         AND pgs2.team_id = pgs.team_id), 0
                    )
                ) as avg_target_share,
                COUNT(DISTINCT pgs.game_id) as total_games
            FROM player_game_stats pgs
            JOIN games g ON pgs.game_id = g.game_id
            WHERE pgs.player_id = :player_id
                AND g.season = :season
            GROUP BY pgs.player_id, g.season
        )
        SELECT 
            bs.*,
            p.name as player_name,
            p.position,
            t.abbr as team_abbr,
            pa.avg_air_yards,
            pa.avg_yards_after_catch,
            pa.avg_targets,
            pa.avg_routes,
            pa.avg_snap_share,
            pa.avg_target_share,
            pa.avg_red_zone_touches,
            pa.total_games
        FROM player_betting_stats bs
        JOIN players p ON bs.player_id = p.player_id
        LEFT JOIN teams t ON p.team_id = t.team_id
        LEFT JOIN player_averages pa ON pa.player_id = bs.player_id AND pa.season = bs.season
        WHERE bs.player_id = :player_id
            AND bs.season = :season
    """)

    result = db.execute(query, {"player_id": player_id, "season": season}).fetchone()

    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"No betting statistics found for player {player_id} in season {season}",
        )

    return PlayerBettingStats(**dict(result._mapping))


@router.get("/leaderboard/consistency", response_model=List[PlayerBettingStats])
@cache_response("betting_consistency_leaders", ttl=600)
async def get_consistency_leaders(
    season: int = Query(2025, description="Season"),
    position: Optional[str] = Query(None, description="Filter by position (QB/RB/WR/TE)"),
    limit: int = Query(20, ge=1, le=100, description="Number of results"),
    db: Session = Depends(get_db),
):
    """
    Get players with highest consistency scores.

    Perfect for finding reliable prop bets.
    Requires minimum 4 games played.
    """
    position_filter = "AND p.position = :position" if position else ""

    query = text(f"""
        SELECT 
            bs.*,
            p.name as player_name,
            p.position,
            t.abbr as team_abbr
        FROM player_betting_stats bs
        JOIN players p ON bs.player_id = p.player_id
        LEFT JOIN teams t ON p.team_id = t.team_id
        WHERE bs.season = :season
            AND bs.games_played >= 4
            AND bs.consistency_score IS NOT NULL
            {position_filter}
        ORDER BY bs.consistency_score DESC
        LIMIT :limit
    """)

    params = {"season": season, "limit": limit}
    if position:
        params["position"] = position

    results = db.execute(query, params).fetchall()

    return [PlayerBettingStats(**dict(r._mapping)) for r in results]


@router.get("/leaderboard/featured-players", response_model=List[PlayerBettingStats])
@cache_response("betting_featured_players", ttl=600)
async def get_featured_players(
    season: int = Query(2025, description="Season"),
    limit: int = Query(20, ge=1, le=100, description="Number of results"),
    db: Session = Depends(get_db),
):
    """
    Get featured players combining high fantasy performance with strong prop hit rates.

    Filters for:
    - Minimum 4 games played
    - High fantasy PPR average (12+)
    - Good prop hit rates (50%+ on key props)

    Returns a mix of QBs, RBs, WRs, and TEs.
    """
    query = text("""
        WITH ranked_players AS (
            SELECT 
                bs.*,
                p.name as player_name,
                p.position,
                t.abbr as team_abbr,
                -- Calculate a composite score
                (
                    (bs.avg_fantasy_ppr / 30.0) * 40 +  -- Fantasy points (40% weight)
                    COALESCE(
                        CASE p.position
                            WHEN 'QB' THEN COALESCE(bs.pass_yards_over_220, 0) + COALESCE(bs.pass_td_2_plus, 0)
                            WHEN 'RB' THEN COALESCE(bs.rush_yards_over_50, 0) + COALESCE(bs.anytime_td_rate, 0)
                            WHEN 'WR' THEN COALESCE(bs.rec_yards_over_75, 0) + COALESCE(bs.anytime_td_rate, 0)
                            WHEN 'TE' THEN COALESCE(bs.rec_yards_over_50, 0) + COALESCE(bs.anytime_td_rate, 0)
                            ELSE 0
                        END, 0
                    ) * 0.3 +  -- Prop hit rates (30% weight)
                    (bs.games_played / 10.0) * 30  -- Games played (30% weight)
                ) as composite_score,
                ROW_NUMBER() OVER (
                    PARTITION BY p.position 
                    ORDER BY bs.avg_fantasy_ppr DESC
                ) as position_rank
            FROM player_betting_stats bs
            JOIN players p ON bs.player_id = p.player_id
            LEFT JOIN teams t ON p.team_id = t.team_id
            WHERE bs.season = :season
                AND bs.games_played >= 4
                AND bs.avg_fantasy_ppr >= 12.0
                AND p.position IN ('QB', 'RB', 'WR', 'TE')
        )
        SELECT 
            player_id, player_name, position, team_abbr, season, games_played,
            pass_yards_over_150, pass_yards_over_200, pass_yards_over_220,
            pass_yards_over_250, pass_yards_over_300, pass_td_1_plus,
            pass_td_2_plus, pass_td_3_plus, pass_cmp_15_plus,
            pass_cmp_20_plus, pass_cmp_25_plus, ints_0_5_plus, ints_1_plus,
            rush_yards_over_25, rush_yards_over_50, rush_yards_over_60,
            rush_yards_over_75, rush_yards_over_100, rec_yards_over_25,
            rec_yards_over_50, rec_yards_over_60, rec_yards_over_75,
            rec_yards_over_100, receptions_over_3, receptions_over_4,
            receptions_over_5, receptions_over_6, receptions_over_7,
            anytime_td_rate, two_plus_td_rate, rush_rec_yards_combined,
            pass_rush_yards_combined, total_td_rate, fantasy_over_10_rate,
            fantasy_over_15_rate, fantasy_over_20_rate, avg_rec_yards,
            avg_receptions, avg_rush_yards, avg_rush_attempts, avg_fantasy_ppr,
            avg_pass_yards, avg_pass_completions, avg_pass_td, avg_interceptions,
            consistency_score, boom_rate, bust_rate
        FROM ranked_players
        WHERE position_rank <= 3  -- Top 3 per position
        ORDER BY composite_score DESC
        LIMIT :limit
    """)

    results = db.execute(query, {"season": season, "limit": limit}).fetchall()

    return [PlayerBettingStats(**dict(r._mapping)) for r in results]


@router.get("/leaderboard/rec-yards-over-75", response_model=List[PlayerBettingStats])
@cache_response("betting_rec_yards_leaders", ttl=600)
async def get_rec_yards_over_75_leaders(
    season: int = Query(2025, description="Season"),
    limit: int = Query(20, ge=1, le=100, description="Number of results"),
    db: Session = Depends(get_db),
):
    """
    Players most likely to hit rec yards over 75.
    """
    query = text("""
        SELECT 
            bs.*,
            p.name as player_name,
            p.position,
            t.abbr as team_abbr
        FROM player_betting_stats bs
        JOIN players p ON bs.player_id = p.player_id
        LEFT JOIN teams t ON p.team_id = t.team_id
        WHERE bs.season = :season
            AND bs.games_played >= 4
            AND p.position IN ('WR', 'TE')
            AND bs.rec_yards_over_75 > 0
        ORDER BY bs.rec_yards_over_75 DESC
        LIMIT :limit
    """)

    results = db.execute(query, {"season": season, "limit": limit}).fetchall()

    return [PlayerBettingStats(**dict(r._mapping)) for r in results]


@router.get("/leaderboard/anytime-td", response_model=List[PlayerBettingStats])
@cache_response("betting_td_leaders", ttl=600)
async def get_anytime_td_leaders(
    season: int = Query(2025, description="Season"),
    position: Optional[str] = Query(None, description="Filter by position"),
    limit: int = Query(20, ge=1, le=100, description="Number of results"),
    db: Session = Depends(get_db),
):
    """
    Players most likely to score a TD.
    """
    position_filter = "AND p.position = :position" if position else ""

    query = text(f"""
        SELECT 
            bs.*,
            p.name as player_name,
            p.position,
            t.abbr as team_abbr
        FROM player_betting_stats bs
        JOIN players p ON bs.player_id = p.player_id
        LEFT JOIN teams t ON p.team_id = t.team_id
        WHERE bs.season = :season
            AND bs.games_played >= 4
            AND bs.anytime_td_rate > 0
            {position_filter}
        ORDER BY bs.anytime_td_rate DESC
        LIMIT :limit
    """)

    params = {"season": season, "limit": limit}
    if position:
        params["position"] = position

    results = db.execute(query, params).fetchall()

    return [PlayerBettingStats(**dict(r._mapping)) for r in results]


@router.get("/leaderboard/boom-rate", response_model=List[PlayerBettingStats])
@cache_response("betting_boom_leaders", ttl=600)
async def get_boom_rate_leaders(
    season: int = Query(2025, description="Season"),
    position: Optional[str] = Query(None, description="Filter by position"),
    limit: int = Query(20, ge=1, le=100, description="Number of results"),
    db: Session = Depends(get_db),
):
    """
    Players with highest boom rate (20+ fantasy points).

    Great for DFS tournaments and parlay legs.
    """
    position_filter = "AND p.position = :position" if position else ""

    query = text(f"""
        SELECT 
            bs.*,
            p.name as player_name,
            p.position,
            t.abbr as team_abbr
        FROM player_betting_stats bs
        JOIN players p ON bs.player_id = p.player_id
        LEFT JOIN teams t ON p.team_id = t.team_id
        WHERE bs.season = :season
            AND bs.games_played >= 4
            AND bs.boom_rate > 0
            {position_filter}
        ORDER BY bs.boom_rate DESC
        LIMIT :limit
    """)

    params = {"season": season, "limit": limit}
    if position:
        params["position"] = position

    results = db.execute(query, params).fetchall()

    return [PlayerBettingStats(**dict(r._mapping)) for r in results]


@router.get("/top-props", response_model=List[PlayerBettingStats])
@cache_response("betting_top_props", ttl=600)
async def get_top_props(
    season: int = Query(2025, description="Season"),
    prop_type: str = Query("fantasy_over_15_rate", description="Prop type to rank by"),
    position: Optional[str] = Query(None, description="Filter by position"),
    min_games: int = Query(4, description="Minimum games played"),
    limit: int = Query(20, ge=1, le=100, description="Number of results"),
    db: Session = Depends(get_db),
):
    """
    Get top players for a specific prop type.

    Available prop types:
    - Passing: pass_yards_over_150/200/250/300, pass_td_1/2/3_plus, pass_cmp_15/20/25_plus, ints_0_5/1_plus
    - Rushing: rush_yards_over_25/50/75/100
    - Receiving: rec_yards_over_25/50/75/100, receptions_over_3/4/5/6/7
    - Combo: rush_rec_yards_combined, pass_rush_yards_combined, total_td_rate
    - TD: anytime_td_rate, two_plus_td_rate
    - Fantasy: fantasy_over_10/15/20_rate, consistency_score, boom_rate
    """
    # Validate prop type
    valid_props = [
        # Passing
        "pass_yards_over_150",
        "pass_yards_over_200",
        "pass_yards_over_220",
        "pass_yards_over_250",
        "pass_yards_over_300",
        "pass_td_1_plus",
        "pass_td_2_plus",
        "pass_td_3_plus",
        "pass_cmp_15_plus",
        "pass_cmp_20_plus",
        "pass_cmp_25_plus",
        "ints_0_5_plus",
        "ints_1_plus",
        # Rushing
        "rush_yards_over_25",
        "rush_yards_over_50",
        "rush_yards_over_60",
        "rush_yards_over_75",
        "rush_yards_over_100",
        # Receiving
        "rec_yards_over_25",
        "rec_yards_over_50",
        "rec_yards_over_60",
        "rec_yards_over_75",
        "rec_yards_over_100",
        "receptions_over_3",
        "receptions_over_4",
        "receptions_over_5",
        "receptions_over_6",
        "receptions_over_7",
        # Combo
        "rush_rec_yards_combined",
        "pass_rush_yards_combined",
        "total_td_rate",
        # TD
        "anytime_td_rate",
        "two_plus_td_rate",
        # Fantasy
        "fantasy_over_10_rate",
        "fantasy_over_15_rate",
        "fantasy_over_20_rate",
        "consistency_score",
        "boom_rate",
    ]

    if prop_type not in valid_props:
        raise HTTPException(
            status_code=400, detail=f"Invalid prop_type. Must be one of: {', '.join(valid_props)}"
        )

    position_filter = "AND p.position = :position" if position else ""

    query = text(f"""
        SELECT 
            bs.*,
            p.name as player_name,
            p.position,
            t.abbr as team_abbr
        FROM player_betting_stats bs
        JOIN players p ON bs.player_id = p.player_id
        LEFT JOIN teams t ON p.team_id = t.team_id
        WHERE bs.season = :season
            AND bs.games_played >= :min_games
            AND bs.{prop_type} IS NOT NULL
            AND bs.{prop_type} > 0
            {position_filter}
        ORDER BY bs.{prop_type} DESC
        LIMIT :limit
    """)

    params = {"season": season, "min_games": min_games, "limit": limit}
    if position:
        params["position"] = position

    results = db.execute(query, params).fetchall()

    return [PlayerBettingStats(**dict(r._mapping)) for r in results]


# ===== NEW LEADERBOARDS FOR SPECIFIC PROPS =====


@router.get("/leaderboard/pass-yards-220", response_model=List[BettingLeaderboard])
@cache_response("betting_pass_yards_220_leaders", ttl=600)
async def get_pass_yards_220_leaders(
    season: int = Query(2025, description="Season"),
    limit: int = Query(20, ge=1, le=100, description="Number of results"),
    db: Session = Depends(get_db),
):
    """QBs most likely to hit 220+ passing yards."""
    query = text("""
        SELECT 
            bs.player_id,
            p.name as player_name,
            p.position,
            t.abbr as team_abbr,
            bs.season,
            bs.pass_yards_over_220 as value,
            bs.games_played
        FROM player_betting_stats bs
        JOIN players p ON bs.player_id = p.player_id
        LEFT JOIN teams t ON p.team_id = t.team_id
        WHERE bs.season = :season
            AND bs.games_played >= 4
            AND p.position = 'QB'
            AND bs.pass_yards_over_220 > 0
        ORDER BY bs.pass_yards_over_220 DESC
        LIMIT :limit
    """)
    results = db.execute(query, {"season": season, "limit": limit}).fetchall()
    return [BettingLeaderboard(**dict(r._mapping)) for r in results]


@router.get("/leaderboard/pass-td-2-plus", response_model=List[BettingLeaderboard])
@cache_response("betting_pass_td_2_leaders", ttl=600)
async def get_pass_td_2_plus_leaders(
    season: int = Query(2025, description="Season"),
    limit: int = Query(20, ge=1, le=100, description="Number of results"),
    db: Session = Depends(get_db),
):
    """QBs most likely to throw 2+ TDs."""
    query = text("""
        SELECT 
            bs.player_id,
            p.name as player_name,
            p.position,
            t.abbr as team_abbr,
            bs.season,
            bs.pass_td_2_plus as value,
            bs.games_played
        FROM player_betting_stats bs
        JOIN players p ON bs.player_id = p.player_id
        LEFT JOIN teams t ON p.team_id = t.team_id
        WHERE bs.season = :season
            AND bs.games_played >= 4
            AND p.position = 'QB'
            AND bs.pass_td_2_plus > 0
        ORDER BY bs.pass_td_2_plus DESC
        LIMIT :limit
    """)
    results = db.execute(query, {"season": season, "limit": limit}).fetchall()
    return [BettingLeaderboard(**dict(r._mapping)) for r in results]


@router.get("/leaderboard/rush-yards-50", response_model=List[BettingLeaderboard])
@cache_response("betting_rush_yards_50_leaders", ttl=600)
async def get_rush_yards_50_leaders(
    season: int = Query(2025, description="Season"),
    position: Optional[str] = Query(None, description="Filter by position"),
    limit: int = Query(20, ge=1, le=100, description="Number of results"),
    db: Session = Depends(get_db),
):
    """Players most likely to hit 50+ rushing yards."""
    position_filter = "AND p.position = :position" if position else ""

    query = text(f"""
        SELECT 
            bs.player_id,
            p.name as player_name,
            p.position,
            t.abbr as team_abbr,
            bs.season,
            bs.rush_yards_over_50 as value,
            bs.games_played
        FROM player_betting_stats bs
        JOIN players p ON bs.player_id = p.player_id
        LEFT JOIN teams t ON p.team_id = t.team_id
        WHERE bs.season = :season
            AND bs.games_played >= 4
            AND bs.rush_yards_over_50 > 0
            {position_filter}
        ORDER BY bs.rush_yards_over_50 DESC
        LIMIT :limit
    """)
    params = {"season": season, "limit": limit}
    if position:
        params["position"] = position
    results = db.execute(query, params).fetchall()
    return [BettingLeaderboard(**dict(r._mapping)) for r in results]


@router.get("/leaderboard/receptions-5", response_model=List[PlayerBettingStats])
@cache_response("betting_receptions_5_leaders", ttl=600)
async def get_receptions_5_leaders(
    season: int = Query(2025, description="Season"),
    limit: int = Query(20, ge=1, le=100, description="Number of results"),
    db: Session = Depends(get_db),
):
    """WR/TE most likely to catch 5+ passes."""
    query = text("""
        SELECT 
            bs.*,
            p.name as player_name,
            p.position,
            t.abbr as team_abbr
        FROM player_betting_stats bs
        JOIN players p ON bs.player_id = p.player_id
        LEFT JOIN teams t ON p.team_id = t.team_id
        WHERE bs.season = :season
            AND bs.games_played >= 4
            AND p.position IN ('WR', 'TE', 'RB')
            AND bs.receptions_over_5 > 0
        ORDER BY bs.receptions_over_5 DESC
        LIMIT :limit
    """)
    results = db.execute(query, {"season": season, "limit": limit}).fetchall()
    return [PlayerBettingStats(**dict(r._mapping)) for r in results]
