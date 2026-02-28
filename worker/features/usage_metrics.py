"""Compute usage metrics (target share, route participation, carry share)."""
import sys
from pathlib import Path
from typing import Dict, Optional

# Add API path
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import text
from sqlalchemy.orm import Session


def compute_usage_metrics(
    player_id: int,
    game_id: int,
    session: Session
) -> Dict[str, float]:
    """
    Compute usage metrics for a player in a game.
    
    Metrics:
    - target_share: Player targets / Team total targets
    - route_participation: Player routes / Team total pass plays
    - carry_share: Player carries / Team total carries
    - touch_share: Player touches / Team total touches
    - red_zone_share: Player RZ touches / Team RZ touches
    
    Args:
        player_id: Player ID
        game_id: Game ID
        session: Database session
    
    Returns:
        Dictionary with usage metrics
    """
    query = text("""
        WITH player_stats AS (
            SELECT 
                pgs.targets,
                pgs.routes,
                pgs.carries,
                (COALESCE(pgs.targets, 0) + COALESCE(pgs.carries, 0)) as touches,
                pgs.red_zone_touches,
                pgs.team_id
            FROM player_game_stats pgs
            WHERE pgs.player_id = :player_id
                AND pgs.game_id = :game_id
        ),
        team_stats AS (
            SELECT 
                SUM(pgs.targets) as team_targets,
                SUM(pgs.routes) as team_routes,
                SUM(pgs.carries) as team_carries,
                SUM(COALESCE(pgs.targets, 0) + COALESCE(pgs.carries, 0)) as team_touches,
                SUM(pgs.red_zone_touches) as team_rz_touches,
                tgs.pass_attempts as team_pass_attempts
            FROM player_game_stats pgs
            JOIN team_game_stats tgs ON pgs.game_id = tgs.game_id AND pgs.team_id = tgs.team_id
            WHERE pgs.game_id = :game_id
                AND pgs.team_id = (SELECT team_id FROM player_stats)
            GROUP BY tgs.pass_attempts
        )
        SELECT 
            ps.targets,
            ps.routes,
            ps.carries,
            ps.touches,
            ps.red_zone_touches,
            ts.team_targets,
            ts.team_routes,
            ts.team_carries,
            ts.team_touches,
            ts.team_rz_touches,
            ts.team_pass_attempts
        FROM player_stats ps
        CROSS JOIN team_stats ts
    """)
    
    result = session.execute(query, {"player_id": player_id, "game_id": game_id}).fetchone()
    
    if not result:
        return {}
    
    # Calculate shares (handle division by zero)
    def safe_divide(num: Optional[float], denom: Optional[float]) -> Optional[float]:
        if num is None or denom is None or denom == 0:
            return None
        return num / denom
    
    return {
        "target_share": safe_divide(result.targets, result.team_targets),
        "route_participation": safe_divide(result.routes, result.team_pass_attempts),
        "carry_share": safe_divide(result.carries, result.team_carries),
        "touch_share": safe_divide(result.touches, result.team_touches),
        "red_zone_share": safe_divide(result.red_zone_touches, result.team_rz_touches),
    }


def compute_season_usage_metrics(
    player_id: int,
    season: int,
    session: Session
) -> Dict[str, float]:
    """
    Compute season-average usage metrics.
    
    Args:
        player_id: Player ID
        season: Season year
        session: Database session
    
    Returns:
        Dictionary with season average usage metrics
    """
    query = text("""
        WITH game_shares AS (
            SELECT 
                pgs.game_id,
                pgs.targets::float / NULLIF(team_totals.team_targets, 0) as target_share,
                pgs.routes::float / NULLIF(team_totals.team_pass_att, 0) as route_participation,
                pgs.carries::float / NULLIF(team_totals.team_carries, 0) as carry_share
            FROM player_game_stats pgs
            JOIN games g ON pgs.game_id = g.game_id
            JOIN (
                SELECT 
                    pgs2.game_id,
                    pgs2.team_id,
                    SUM(pgs2.targets) as team_targets,
                    SUM(pgs2.carries) as team_carries,
                    MAX(tgs.pass_attempts) as team_pass_att
                FROM player_game_stats pgs2
                JOIN team_game_stats tgs ON pgs2.game_id = tgs.game_id AND pgs2.team_id = tgs.team_id
                GROUP BY pgs2.game_id, pgs2.team_id
            ) team_totals ON pgs.game_id = team_totals.game_id AND pgs.team_id = team_totals.team_id
            WHERE pgs.player_id = :player_id
                AND g.season = :season
        )
        SELECT 
            AVG(target_share) as avg_target_share,
            AVG(route_participation) as avg_route_participation,
            AVG(carry_share) as avg_carry_share
        FROM game_shares
    """)
    
    result = session.execute(query, {"player_id": player_id, "season": season}).fetchone()
    
    if not result:
        return {}
    
    return {
        "season_avg_target_share": result.avg_target_share,
        "season_avg_route_participation": result.avg_route_participation,
        "season_avg_carry_share": result.avg_carry_share,
    }

