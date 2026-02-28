"""Compute trend analysis (improving/declining, volatility)."""
import sys
from pathlib import Path
from typing import Dict, List, Optional
import statistics

# Add API path
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import text
from sqlalchemy.orm import Session


def compute_linear_slope(x_values: List[float], y_values: List[float]) -> Optional[float]:
    """
    Compute slope of linear regression line.
    
    Positive slope = improving trend
    Negative slope = declining trend
    """
    if len(x_values) < 2 or len(y_values) < 2:
        return None
    
    n = len(x_values)
    x_mean = statistics.mean(x_values)
    y_mean = statistics.mean(y_values)
    
    numerator = sum((x_values[i] - x_mean) * (y_values[i] - y_mean) for i in range(n))
    denominator = sum((x_values[i] - x_mean) ** 2 for i in range(n))
    
    if denominator == 0:
        return None
    
    return numerator / denominator


def compute_trend_metrics(
    player_id: int,
    game_id: int,
    window: int,
    session: Session
) -> Dict[str, float]:
    """
    Compute trend metrics for a player.
    
    Metrics:
    - trend_slope_fantasy: Slope of fantasy points over last N games
    - trend_slope_yards: Slope of total yards
    - trend_slope_targets: Slope of targets
    - volatility_fantasy: Standard deviation of fantasy points
    - volatility_yards: Standard deviation of yards
    
    Args:
        player_id: Player ID
        game_id: Current game ID
        window: Number of previous games to analyze
        session: Database session
    
    Returns:
        Dictionary with trend metrics
    """
    query = text("""
        SELECT 
            pgs.fantasy_points_ppr,
            (COALESCE(pgs.rec_yards, 0) + COALESCE(pgs.rush_yards, 0)) as total_yards,
            pgs.targets,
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
    
    result = session.execute(query, {"player_id": player_id, "game_id": game_id, "window": window})
    rows = result.fetchall()
    
    if len(rows) < 2:
        return {}
    
    # Extract data (reversed so oldest is first for trend calculation)
    rows = list(reversed(rows))
    fantasy_points = [r.fantasy_points_ppr for r in rows if r.fantasy_points_ppr is not None]
    total_yards = [r.total_yards for r in rows if r.total_yards is not None]
    targets = [r.targets for r in rows if r.targets is not None]
    
    # X values (game indices)
    x_values = list(range(len(rows)))
    
    # Compute slopes
    fantasy_slope = None
    yards_slope = None
    targets_slope = None
    
    if fantasy_points:
        fantasy_slope = compute_linear_slope(x_values[:len(fantasy_points)], fantasy_points)
    if total_yards:
        yards_slope = compute_linear_slope(x_values[:len(total_yards)], total_yards)
    if targets:
        targets_slope = compute_linear_slope(x_values[:len(targets)], targets)
    
    # Compute volatility (standard deviation)
    fantasy_volatility = None
    yards_volatility = None
    
    if len(fantasy_points) >= 2:
        fantasy_volatility = statistics.stdev(fantasy_points)
    if len(total_yards) >= 2:
        yards_volatility = statistics.stdev(total_yards)
    
    return {
        f"trend_slope_fantasy_{window}g": fantasy_slope,
        f"trend_slope_yards_{window}g": yards_slope,
        f"trend_slope_targets_{window}g": targets_slope,
        f"volatility_fantasy_{window}g": fantasy_volatility,
        f"volatility_yards_{window}g": yards_volatility,
    }


def compute_all_trend_metrics(
    player_id: int,
    game_id: int,
    session: Session
) -> Dict[str, float]:
    """Compute trend metrics for both 3-game and 5-game windows."""
    trends_3 = compute_trend_metrics(player_id, game_id, 3, session)
    trends_5 = compute_trend_metrics(player_id, game_id, 5, session)
    
    # Add trend flags
    result = {**trends_3, **trends_5}
    
    # Add flags for improving/declining
    if result.get("trend_slope_fantasy_5g"):
        if result["trend_slope_fantasy_5g"] > 1.0:
            result["is_improving"] = 1
        elif result["trend_slope_fantasy_5g"] < -1.0:
            result["is_declining"] = 1
        else:
            result["is_stable"] = 1
    
    return result

