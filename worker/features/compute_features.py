"""Main feature computation pipeline."""

import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

# Add API path
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import text
from sqlalchemy.orm import Session

from worker.features.opponent_strength import get_opponent_dvp
from worker.features.rolling_stats import compute_all_rolling_stats
from worker.features.team_metrics import (
    compute_game_environment,
    compute_team_pace_and_pass_rate,
    compute_weather_impact,
)
from worker.features.trend_analysis import compute_all_trend_metrics
from worker.features.usage_metrics import (
    compute_season_usage_metrics,
    compute_usage_metrics,
)
from worker.utils.logging_utils import setup_logger

logger = setup_logger("compute_features")


def compute_player_game_features(
    player_id: int, game_id: int, session: Session
) -> Dict[str, Any]:
    """
    Compute all features for a player-game combination.

    Args:
        player_id: Player ID
        game_id: Game ID
        session: Database session

    Returns:
        Dictionary with all computed features
    """
    # Get player info
    player_info = session.execute(
        text("""
            SELECT p.position, p.team_id, g.season, g.week
            FROM players p
            JOIN player_game_stats pgs ON p.player_id = pgs.player_id
            JOIN games g ON pgs.game_id = g.game_id
            WHERE p.player_id = :player_id AND g.game_id = :game_id
            LIMIT 1
        """),
        {"player_id": player_id, "game_id": game_id},
    ).fetchone()

    if not player_info:
        logger.warning(f"No info found for player {player_id}, game {game_id}")
        return {}

    position = player_info.position
    team_id = player_info.team_id
    season = player_info.season
    week = player_info.week

    # Compute all feature sets
    features = {
        "player_id": player_id,
        "game_id": game_id,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }

    # 1. Rolling statistics (3-game and 5-game)
    try:
        rolling_stats = compute_all_rolling_stats(player_id, game_id, session)
        features.update(rolling_stats)
    except Exception as e:
        logger.error(f"Error computing rolling stats: {e}")

    # 2. Opponent strength (DVP)
    try:
        dvp = get_opponent_dvp(game_id, team_id, position, season, week, session)
        features.update(dvp)
    except Exception as e:
        logger.error(f"Error computing DVP: {e}")

    # 3. Usage metrics
    try:
        usage = compute_usage_metrics(player_id, game_id, session)
        features.update(usage)

        season_usage = compute_season_usage_metrics(player_id, season, session)
        features.update(season_usage)
    except Exception as e:
        logger.error(f"Error computing usage metrics: {e}")

    # 4. Team metrics (pace, pass rate)
    try:
        team_metrics = compute_team_pace_and_pass_rate(team_id, season, week, session)
        features.update(team_metrics)

        game_env = compute_game_environment(game_id, team_id, session)
        features.update(game_env)

        # Weather impact
        weather = compute_weather_impact(game_id, session)
        features.update(weather)
    except Exception as e:
        logger.error(f"Error computing team metrics: {e}")

    # 5. Trend analysis
    try:
        trends = compute_all_trend_metrics(player_id, game_id, session)
        features.update(trends)
    except Exception as e:
        logger.error(f"Error computing trends: {e}")

    return features


def bulk_compute_features(season: int, week: int, session: Session) -> int:
    """
    Compute features for all player-game combinations in a week.

    Args:
        season: Season year
        week: Week number
        session: Database session

    Returns:
        Number of feature records computed
    """
    # Get all player-game combinations for the week
    query = text("""
        SELECT DISTINCT pgs.player_id, pgs.game_id
        FROM player_game_stats pgs
        JOIN games g ON pgs.game_id = g.game_id
        WHERE g.season = :season AND g.week = :week
        ORDER BY pgs.player_id, pgs.game_id
    """)

    result = session.execute(query, {"season": season, "week": week})
    combinations = result.fetchall()

    logger.info(f"Computing features for {len(combinations)} player-game combinations")

    computed = 0
    for row in combinations:
        try:
            features = compute_player_game_features(row.player_id, row.game_id, session)

            if features:
                # Upsert to features_player_game table
                upsert_features(features, session)
                computed += 1

                if computed % 100 == 0:
                    logger.info(f"Computed {computed}/{len(combinations)} features")

        except Exception as e:
            logger.error(
                f"Error computing features for player {row.player_id}, game {row.game_id}: {e}"
            )

    session.commit()
    logger.info(f"Successfully computed {computed} feature records")

    return computed


def upsert_features(features: Dict[str, Any], session: Session):
    """Upsert features to features_player_game table."""
    # Build column lists
    columns = list(features.keys())
    placeholders = [f":{col}" for col in columns]

    # Build UPDATE SET clause (exclude keys used in conflict)
    update_cols = [col for col in columns if col not in ["player_id", "game_id"]]
    update_set = ", ".join([f"{col} = EXCLUDED.{col}" for col in update_cols])

    sql = f"""
        INSERT INTO features_player_game ({", ".join(columns)})
        VALUES ({", ".join(placeholders)})
        ON CONFLICT (player_id, game_id)
        DO UPDATE SET {update_set}
    """

    session.execute(text(sql), features)
