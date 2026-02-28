"""Compute rolling window statistics."""
import sys
from pathlib import Path
from typing import List, Dict, Any
import statistics

# Add API path for models
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import text
from sqlalchemy.orm import Session


def compute_rolling_stats(
    player_id: int,
    game_id: int,
    window: int,
    session: Session
) -> Dict[str, float]:
    """
    Compute rolling statistics for a player up to (but not including) a specific game.
    
    Args:
        player_id: Player ID
        game_id: Current game ID
        window: Number of previous games (3 or 5)
        session: Database session
    
    Returns:
        Dictionary with rolling stats (targets, yards, TDs, snap_share, etc.)
    """
    # Get previous games for this player
    query = text("""
        SELECT 
            pgs.targets,
            pgs.receptions,
            pgs.rec_yards,
            pgs.rec_td,
            pgs.carries,
            pgs.rush_yards,
            pgs.rush_td,
            pgs.snap_share,
            pgs.red_zone_touches,
            pgs.fantasy_points_ppr,
            g.kickoff_datetime
        FROM player_game_stats pgs
        JOIN games g ON pgs.game_id = g.game_id
        WHERE pgs.player_id = :player_id
            AND g.kickoff_datetime < (
                SELECT kickoff_datetime 
                FROM games 
                WHERE game_id = :game_id
            )
        ORDER BY g.kickoff_datetime DESC
        LIMIT :window
    """)
    
    result = session.execute(
        query,
        {"player_id": player_id, "game_id": game_id, "window": window}
    )
    rows = result.fetchall()
    
    if not rows:
        return {}
    
    # Extract data
    targets = [r.targets for r in rows if r.targets is not None]
    receptions = [r.receptions for r in rows if r.receptions is not None]
    rec_yards = [r.rec_yards for r in rows if r.rec_yards is not None]
    rec_td = [r.rec_td for r in rows if r.rec_td is not None]
    carries = [r.carries for r in rows if r.carries is not None]
    rush_yards = [r.rush_yards for r in rows if r.rush_yards is not None]
    rush_td = [r.rush_td for r in rows if r.rush_td is not None]
    snap_share = [r.snap_share for r in rows if r.snap_share is not None]
    red_zone = [r.red_zone_touches for r in rows if r.red_zone_touches is not None]
    fantasy = [r.fantasy_points_ppr for r in rows if r.fantasy_points_ppr is not None]
    
    # Helper to compute mean safely
    def safe_mean(values: List[float]) -> float:
        return statistics.mean(values) if values else None
    
    def safe_median(values: List[float]) -> float:
        return statistics.median(values) if values else None
    
    return {
        f"rolling_{window}_targets_mean": safe_mean(targets),
        f"rolling_{window}_targets_median": safe_median(targets),
        f"rolling_{window}_receptions_mean": safe_mean(receptions),
        f"rolling_{window}_receptions_median": safe_median(receptions),
        f"rolling_{window}_rec_yards_mean": safe_mean(rec_yards),
        f"rolling_{window}_rec_yards_median": safe_median(rec_yards),
        f"rolling_{window}_rec_td_mean": safe_mean(rec_td),
        f"rolling_{window}_carries_mean": safe_mean(carries),
        f"rolling_{window}_carries_median": safe_median(carries),
        f"rolling_{window}_rush_yards_mean": safe_mean(rush_yards),
        f"rolling_{window}_rush_yards_median": safe_median(rush_yards),
        f"rolling_{window}_rush_td_mean": safe_mean(rush_td),
        f"rolling_{window}_snap_share_mean": safe_mean(snap_share),
        f"rolling_{window}_snap_share_median": safe_median(snap_share),
        f"rolling_{window}_red_zone_touches_mean": safe_mean(red_zone),
        f"rolling_{window}_fantasy_ppr_mean": safe_mean(fantasy),
        f"rolling_{window}_fantasy_ppr_median": safe_median(fantasy),
    }


def compute_all_rolling_stats(
    player_id: int,
    game_id: int,
    session: Session
) -> Dict[str, float]:
    """
    Compute both 3-game and 5-game rolling statistics.
    
    Returns:
        Combined dictionary with all rolling stats
    """
    stats_3 = compute_rolling_stats(player_id, game_id, 3, session)
    stats_5 = compute_rolling_stats(player_id, game_id, 5, session)
    
    return {**stats_3, **stats_5}

