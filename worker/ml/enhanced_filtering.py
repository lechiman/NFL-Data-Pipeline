"""Enhanced filtering for projection quality improvement.

This module adds usage-based filtering to exclude low-snap players
and adjust confidence intervals based on player usage metrics.
"""

import sys
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

# Add API path
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import text
from sqlalchemy.orm import Session


class UsageFilter:
    """Filter and adjust predictions based on player usage metrics."""

    # Minimum usage thresholds by position
    MIN_SNAP_SHARE = {
        "QB": 0.50,  # Starting QBs typically >70%, backups <30%
        "RB": 0.30,  # RB1/RB2 typically >40%, RB3+ <25%
        "WR": 0.40,  # WR1/WR2 typically >60%, WR3+ <30%
        "TE": 0.35,  # Starting TEs typically >55%, backups <20%
    }

    MIN_GAMES_PLAYED = 3  # Minimum games to have reliable usage data

    @staticmethod
    def get_player_usage_metrics(
        player_id: int, game_id: int, session: Session
    ) -> Optional[Dict]:
        """
        Get player's recent usage metrics.

        Returns:
            Dict with snap_share_avg, games_played, recent_targets, etc.
        """
        query = text("""
            WITH recent_games AS (
                SELECT 
                    pgs.snap_share,
                    pgs.targets,
                    pgs.carries,
                    pgs.routes,
                    g.kickoff_datetime,
                    ROW_NUMBER() OVER (ORDER BY g.kickoff_datetime DESC) as game_num
                FROM player_game_stats pgs
                JOIN games g ON pgs.game_id = g.game_id
                WHERE pgs.player_id = :player_id
                    AND g.kickoff_datetime < (
                        SELECT kickoff_datetime FROM games WHERE game_id = :game_id
                    )
                    AND pgs.snap_share IS NOT NULL
                ORDER BY g.kickoff_datetime DESC
                LIMIT 5
            )
            SELECT 
                AVG(snap_share) as avg_snap_share,
                COUNT(*) as games_played,
                AVG(targets) as avg_targets,
                AVG(carries) as avg_carries,
                AVG(routes) as avg_routes,
                MAX(snap_share) as max_snap_share,
                MIN(snap_share) as min_snap_share,
                -- Consistency metric (lower is more consistent)
                (MAX(snap_share) - MIN(snap_share)) as snap_share_variance
            FROM recent_games
        """)

        result = session.execute(
            query, {"player_id": player_id, "game_id": game_id}
        ).fetchone()

        if not result or result.games_played == 0:
            return None

        return {
            "avg_snap_share": result.avg_snap_share or 0,
            "games_played": result.games_played,
            "avg_targets": result.avg_targets or 0,
            "avg_carries": result.avg_carries or 0,
            "avg_routes": result.avg_routes or 0,
            "max_snap_share": result.max_snap_share or 0,
            "min_snap_share": result.min_snap_share or 0,
            "snap_share_variance": result.snap_share_variance or 0,
        }

    @staticmethod
    def should_include_player(
        player_id: int,
        game_id: int,
        position: str,
        session: Session,
        strict_mode: bool = True,
    ) -> tuple[bool, str]:
        """
        Determine if player should be included in projections.

        Args:
            strict_mode: If False, allows players without sufficient usage data
                        (useful for early season or future projections)

        Returns:
            (should_include: bool, reason: str)
        """
        usage = UsageFilter.get_player_usage_metrics(player_id, game_id, session)

        if usage is None:
            # In non-strict mode, allow players without usage data
            if not strict_mode:
                return True, "No usage data (non-strict mode)"
            return False, "No usage data available"

        # Check minimum games played
        if usage["games_played"] < UsageFilter.MIN_GAMES_PLAYED:
            # In non-strict mode, allow with fewer games
            if not strict_mode:
                return True, f"Limited games ({usage['games_played']}, non-strict mode)"
            return (
                False,
                f"Insufficient games ({usage['games_played']} < {UsageFilter.MIN_GAMES_PLAYED})",
            )

        # Check minimum snap share
        min_snap = UsageFilter.MIN_SNAP_SHARE.get(position, 0.3)
        if usage["avg_snap_share"] < min_snap:
            return (
                False,
                f"Low snap share ({usage['avg_snap_share']:.1%} < {min_snap:.1%})",
            )

        # Check for backup/inactive status (very low targets/carries)
        if position in ["WR", "TE"]:
            if usage["avg_targets"] < 2:  # Less than 2 targets per game avg
                return (
                    False,
                    f"Low target share ({usage['avg_targets']:.1f} targets/game)",
                )
        elif position == "RB":
            total_touches = usage["avg_targets"] + usage["avg_carries"]
            if total_touches < 5:  # Less than 5 touches per game
                return False, f"Low touch count ({total_touches:.1f} touches/game)"

        return True, "Meets usage criteria"

    @staticmethod
    def adjust_prediction_confidence(
        prediction: float, usage: Dict, position: str
    ) -> tuple[float, float]:
        """
        Adjust prediction and confidence interval based on usage.

        Lower usage = wider confidence intervals
        High variance in usage = wider confidence intervals

        Returns:
            (adjusted_lower_bound, adjusted_upper_bound)
        """
        # Base confidence interval (±20%)
        base_ci = 0.20

        # Adjust based on snap share
        # Lower snap share = wider intervals
        snap_adjustment = 1.0
        if usage["avg_snap_share"] < 0.5:
            snap_adjustment = 1.5  # 50% wider interval
        elif usage["avg_snap_share"] < 0.7:
            snap_adjustment = 1.2  # 20% wider interval

        # Adjust based on snap share variance
        # High variance = less predictable = wider interval
        variance_adjustment = 1.0
        if usage["snap_share_variance"] > 0.3:  # >30% variance
            variance_adjustment = 1.4
        elif usage["snap_share_variance"] > 0.2:  # >20% variance
            variance_adjustment = 1.2

        # Combined adjustment
        total_adjustment = base_ci * snap_adjustment * variance_adjustment

        lower_bound = prediction * (1 - total_adjustment)
        upper_bound = prediction * (1 + total_adjustment)

        return max(0, lower_bound), upper_bound

    @staticmethod
    def add_usage_features(features: Dict, usage: Dict) -> Dict:
        """Add usage-based features to feature dictionary."""
        features["avg_snap_share"] = usage.get("avg_snap_share", 0)
        features["snap_share_variance"] = usage.get("snap_share_variance", 0)
        features["usage_consistency"] = 1.0 / (
            1.0 + usage.get("snap_share_variance", 1.0)
        )
        features["games_sample_size"] = usage.get("games_played", 0)

        # Usage tier (1 = starter, 0.5 = rotation, 0 = backup)
        snap_share = usage.get("avg_snap_share", 0)
        if snap_share > 0.7:
            features["usage_tier"] = 1.0
        elif snap_share > 0.4:
            features["usage_tier"] = 0.5
        else:
            features["usage_tier"] = 0.25

        return features


def filter_projections_by_usage(
    projections: List[Dict], session: Session, strict_mode: bool = None
) -> List[Dict]:
    """
    Filter projections to only include high-usage players.

    Args:
        projections: List of projection dictionaries
        session: Database session
        strict_mode: If None, auto-detect based on data availability
                    If True, enforce strict filtering
                    If False, allow all players (lenient mode)

    Returns:
        Filtered list of projections
    """
    # Auto-detect strict mode if not specified
    if strict_mode is None:
        # Sample first 10 projections to check data availability
        sample_size = min(10, len(projections))
        data_available = 0
        for i in range(sample_size):
            usage = UsageFilter.get_player_usage_metrics(
                projections[i]["player_id"], projections[i]["game_id"], session
            )
            if usage and usage.get("games_played", 0) >= 3:
                data_available += 1

        # If less than 30% of sample has sufficient data, use non-strict mode
        strict_mode = (data_available / sample_size) >= 0.3
        mode_str = "STRICT" if strict_mode else "LENIENT"
        print(
            f"Auto-detected filtering mode: {mode_str} ({data_available}/{sample_size} have usage data)"
        )

    filtered = []
    excluded_count = {"low_snap": 0, "low_usage": 0, "insufficient_data": 0}

    for proj in projections:
        should_include, reason = UsageFilter.should_include_player(
            proj["player_id"], proj["game_id"], proj["position"], session, strict_mode
        )

        if should_include:
            # Get usage for confidence adjustment
            usage = UsageFilter.get_player_usage_metrics(
                proj["player_id"], proj["game_id"], session
            )

            if usage:
                # Adjust confidence intervals
                lower, upper = UsageFilter.adjust_prediction_confidence(
                    proj["projected_yards"], usage, proj["position"]
                )
                proj["confidence_interval_lower"] = lower
                proj["confidence_interval_upper"] = upper
                proj["usage_metrics"] = usage

            filtered.append(proj)
        else:
            # Track exclusion reasons
            if "snap share" in reason.lower():
                excluded_count["low_snap"] += 1
            elif "target" in reason.lower() or "touch" in reason.lower():
                excluded_count["low_usage"] += 1
            else:
                excluded_count["insufficient_data"] += 1

    print(f"Filtered projections: {len(filtered)}/{len(projections)} included")
    print(
        f"Excluded: {excluded_count['low_snap']} low snap share, "
        f"{excluded_count['low_usage']} low usage, "
        f"{excluded_count['insufficient_data']} insufficient data"
    )

    return filtered
