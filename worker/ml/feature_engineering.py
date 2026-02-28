"""Feature engineering for ML predictions."""

import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

# Add API path
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import text
from sqlalchemy.orm import Session

# Import advanced features
try:
    from advanced_features import add_advanced_features

    ADVANCED_FEATURES_AVAILABLE = True
except ImportError:
    ADVANCED_FEATURES_AVAILABLE = False
    print("Warning: Advanced features module not available")


def build_features_for_game(
    player_id: int, game_id: int, session: Session
) -> Optional[Dict[str, Any]]:
    """
    Build feature vector for a player-game combination.

    Features include:
    - Rolling means (3-game, 5-game)
    - Opponent DVP (defense vs position)
    - Team pace and pass rate
    - Player usage (target share, carry share)
    - Home/away
    - Implied plays (team pace × opponent pace)

    Args:
        player_id: Player ID
        game_id: Game ID
        session: Database session

    Returns:
        Dictionary with features, or None if insufficient data
    """
    # Get game and player info
    game_query = text("""
        SELECT 
            g.game_id,
            g.season,
            g.week,
            g.home_team_id,
            g.away_team_id,
            g.kickoff_datetime,
            p.player_id,
            p.position,
            p.team_id,
            t.abbr as team_abbr
        FROM games g
        CROSS JOIN players p
        LEFT JOIN teams t ON p.team_id = t.team_id
        WHERE g.game_id = :game_id
            AND p.player_id = :player_id
    """)

    game_info = session.execute(
        game_query, {"game_id": game_id, "player_id": player_id}
    ).fetchone()

    if not game_info:
        return None

    is_home = game_info.team_id == game_info.home_team_id
    opponent_team_id = game_info.away_team_id if is_home else game_info.home_team_id

    features = {
        "player_id": player_id,
        "game_id": game_id,
        "position": game_info.position,
        "season": game_info.season,
        "week": game_info.week,
        "is_home": 1 if is_home else 0,
    }

    # 1. Rolling statistics (3-game and 5-game)
    rolling_stats = _get_rolling_stats(player_id, game_id, session)
    features.update(rolling_stats)

    # 2. Opponent DVP (defense vs position)
    opponent_dvp = _get_opponent_dvp(
        opponent_team_id, game_info.position, game_info.season, game_info.week, session
    )
    features.update(opponent_dvp)

    # 3. Team pace and pass rate
    team_metrics = _get_team_metrics(
        game_info.team_id, game_info.season, game_info.week, session
    )
    features.update(team_metrics)

    # 4. Opponent team metrics (for implied plays)
    opponent_metrics = _get_team_metrics(
        opponent_team_id, game_info.season, game_info.week, session
    )
    # Prefix with 'opp_'
    features.update({f"opp_{k}": v for k, v in opponent_metrics.items()})

    # 5. Implied plays calculation
    if features.get("team_pace") and features.get("opp_team_pace"):
        features["implied_plays"] = (
            features["team_pace"] * features["opp_team_pace"] / 60.0
        )
    else:
        features["implied_plays"] = None

    # 6. Player usage metrics
    usage_metrics = _get_player_usage(player_id, game_id, session)
    features.update(usage_metrics)

    # 7. Game environment (Vegas lines & weather)
    game_env = _get_game_environment(game_id, is_home, session)
    features.update(game_env)

    # 8. Advanced features (if available)
    if ADVANCED_FEATURES_AVAILABLE:
        try:
            features = add_advanced_features(features, player_id, game_id, session)
        except Exception as e:
            print(f"Warning: Could not add advanced features: {e}")

    return features


def _get_rolling_stats(
    player_id: int, game_id: int, session: Session
) -> Dict[str, float]:
    """Get rolling statistics for player."""
    query = text("""
        WITH previous_games AS (
            SELECT 
                pgs.targets,
                pgs.receptions,
                pgs.rec_yards,
                pgs.rec_td,
                pgs.carries,
                pgs.rush_yards,
                pgs.rush_td,
                pgs.fantasy_points_ppr as fantasy_points,
                g.kickoff_datetime,
                ROW_NUMBER() OVER (ORDER BY g.kickoff_datetime DESC) as game_number
            FROM player_game_stats pgs
            JOIN games g ON pgs.game_id = g.game_id
            WHERE pgs.player_id = :player_id
                AND g.kickoff_datetime < (
                    SELECT kickoff_datetime FROM games WHERE game_id = :game_id
                )
            ORDER BY g.kickoff_datetime DESC
            LIMIT 5
        )
        SELECT 
            -- 3-game stats
            AVG(CASE WHEN game_number <= 3 THEN targets END) as rolling_3_targets_mean,
            AVG(CASE WHEN game_number <= 3 THEN receptions END) as rolling_3_receptions_mean,
            AVG(CASE WHEN game_number <= 3 THEN rec_yards END) as rolling_3_rec_yards_mean,
            AVG(CASE WHEN game_number <= 3 THEN rec_td END) as rolling_3_rec_td_mean,
            AVG(CASE WHEN game_number <= 3 THEN carries END) as rolling_3_carries_mean,
            AVG(CASE WHEN game_number <= 3 THEN rush_yards END) as rolling_3_rush_yards_mean,
            AVG(CASE WHEN game_number <= 3 THEN rush_td END) as rolling_3_rush_td_mean,
            AVG(CASE WHEN game_number <= 3 THEN fantasy_points END) as rolling_3_fantasy_mean,
            -- 5-game stats
            AVG(targets) as rolling_5_targets_mean,
            AVG(receptions) as rolling_5_receptions_mean,
            AVG(rec_yards) as rolling_5_rec_yards_mean,
            AVG(rec_td) as rolling_5_rec_td_mean,
            AVG(carries) as rolling_5_carries_mean,
            AVG(rush_yards) as rolling_5_rush_yards_mean,
            AVG(rush_td) as rolling_5_rush_td_mean,
            AVG(fantasy_points) as rolling_5_fantasy_mean
        FROM previous_games
    """)

    result = session.execute(
        query, {"player_id": player_id, "game_id": game_id}
    ).fetchone()

    if not result:
        return {}

    return {
        "rolling_3_targets_mean": result.rolling_3_targets_mean,
        "rolling_3_receptions_mean": result.rolling_3_receptions_mean,
        "rolling_3_rec_yards_mean": result.rolling_3_rec_yards_mean,
        "rolling_3_rec_td_mean": result.rolling_3_rec_td_mean,
        "rolling_3_carries_mean": result.rolling_3_carries_mean,
        "rolling_3_rush_yards_mean": result.rolling_3_rush_yards_mean,
        "rolling_3_rush_td_mean": result.rolling_3_rush_td_mean,
        "rolling_3_fantasy_mean": result.rolling_3_fantasy_mean,
        "rolling_5_targets_mean": result.rolling_5_targets_mean,
        "rolling_5_receptions_mean": result.rolling_5_receptions_mean,
        "rolling_5_rec_yards_mean": result.rolling_5_rec_yards_mean,
        "rolling_5_rec_td_mean": result.rolling_5_rec_td_mean,
        "rolling_5_carries_mean": result.rolling_5_carries_mean,
        "rolling_5_rush_yards_mean": result.rolling_5_rush_yards_mean,
        "rolling_5_rush_td_mean": result.rolling_5_rush_td_mean,
        "rolling_5_fantasy_mean": result.rolling_5_fantasy_mean,
    }


def _get_opponent_dvp(
    opponent_team_id: int, position: str, season: int, week: int, session: Session
) -> Dict[str, float]:
    """Get opponent defense vs position ranking."""
    query = text("""
        WITH defense_stats AS (
            SELECT 
                CASE 
                    WHEN g.home_team_id = :opp_team_id THEN g.away_team_id
                    ELSE g.home_team_id
                END as offense_team_id,
                AVG(pgs.rec_yards + COALESCE(pgs.rush_yards, 0)) as yards_allowed,
                AVG(pgs.fantasy_points_ppr) as fantasy_allowed
            FROM player_game_stats pgs
            JOIN games g ON pgs.game_id = g.game_id
            JOIN players p ON pgs.player_id = p.player_id
            WHERE (g.home_team_id = :opp_team_id OR g.away_team_id = :opp_team_id)
                AND g.season = :season
                AND g.week < :week
                AND p.position = :position
            GROUP BY offense_team_id
        )
        SELECT 
            AVG(yards_allowed) as avg_yards_allowed,
            AVG(fantasy_allowed) as avg_fantasy_allowed
        FROM defense_stats
    """)

    result = session.execute(
        query,
        {
            "opp_team_id": opponent_team_id,
            "season": season,
            "week": week,
            "position": position,
        },
    ).fetchone()

    if not result or result.avg_yards_allowed is None:
        return {"opponent_dvp_yards": None, "opponent_dvp_fantasy": None}

    return {
        "opponent_dvp_yards": float(result.avg_yards_allowed or 0),
        "opponent_dvp_fantasy": float(result.avg_fantasy_allowed or 0),
    }


def _get_team_metrics(
    team_id: int, season: int, week: int, session: Session
) -> Dict[str, float]:
    """Get team pace and pass rate."""
    query = text("""
        WITH team_games AS (
            SELECT 
                tgs.plays,
                tgs.pass_rate,
                tgs.pace,
                g.week
            FROM team_game_stats tgs
            JOIN games g ON tgs.game_id = g.game_id
            WHERE tgs.team_id = :team_id
                AND g.season = :season
                AND g.week < :week
            ORDER BY g.week DESC
            LIMIT 3
        )
        SELECT 
            AVG(plays) as avg_pace,
            AVG(pass_rate) as avg_pass_rate,
            AVG(pace) as avg_pace_neutral
        FROM team_games
    """)

    result = session.execute(
        query, {"team_id": team_id, "season": season, "week": week}
    ).fetchone()

    if not result or result.avg_pace is None:
        return {"team_pace": None, "team_pass_rate": None, "team_pace_neutral": None}

    return {
        "team_pace": float(result.avg_pace or 0),
        "team_pass_rate": float(result.avg_pass_rate or 0),
        "team_pace_neutral": float(result.avg_pace_neutral or 0),
    }


def _get_game_environment(
    game_id: int, is_home: bool, session: Session
) -> Dict[str, float]:
    """
    Get Vegas lines and weather data for a game.

    Args:
        game_id: Game ID
        is_home: Whether player's team is home
        session: Database session

    Returns:
        Dictionary with Vegas and weather features
    """
    query = text("""
        SELECT 
            spread,
            over_under,
            home_implied_total,
            away_implied_total,
            home_moneyline,
            away_moneyline,
            wind_speed,
            temperature,
            is_dome,
            precipitation
        FROM games
        WHERE game_id = :game_id
    """)

    result = session.execute(query, {"game_id": game_id}).fetchone()

    if not result:
        return {
            "spread": None,
            "over_under": None,
            "implied_total": None,
            "opponent_implied_total": None,
            "moneyline": None,
            "wind_speed": None,
            "temperature": None,
            "is_dome": 0,
            "is_precipitation": 0,
        }

    # Adjust spread and totals based on home/away
    spread = result.spread if is_home else (-result.spread if result.spread else None)
    implied_total = result.home_implied_total if is_home else result.away_implied_total
    opponent_total = result.away_implied_total if is_home else result.home_implied_total
    moneyline = result.home_moneyline if is_home else result.away_moneyline

    # Weather features
    is_dome = 1 if result.is_dome else 0
    wind_speed = result.wind_speed if not result.is_dome else 0
    temperature = result.temperature

    # Precipitation indicator
    is_precip = 0
    if not result.is_dome and result.precipitation:
        if result.precipitation.lower() in ["rain", "snow"]:
            is_precip = 1

    return {
        "spread": spread,
        "over_under": result.over_under,
        "implied_total": implied_total,
        "opponent_implied_total": opponent_total,
        "moneyline": moneyline,
        "wind_speed": wind_speed,
        "temperature": temperature,
        "is_dome": is_dome,
        "is_precipitation": is_precip,
    }


def _get_player_usage(
    player_id: int, game_id: int, session: Session
) -> Dict[str, float]:
    """Get player usage metrics (snap share only - other metrics not available)."""
    # Note: target_share and route_participation are computed features
    # that don't exist in the base schema. We'll just use snap_share.
    query = text("""
        WITH previous_games AS (
            SELECT 
                pgs.snap_share,
                g.kickoff_datetime
            FROM player_game_stats pgs
            JOIN games g ON pgs.game_id = g.game_id
            WHERE pgs.player_id = :player_id
                AND g.kickoff_datetime < (
                    SELECT kickoff_datetime FROM games WHERE game_id = :game_id
                )
            ORDER BY g.kickoff_datetime DESC
            LIMIT 3
        )
        SELECT 
            AVG(snap_share) as avg_snap_share
        FROM previous_games
    """)

    result = session.execute(
        query, {"player_id": player_id, "game_id": game_id}
    ).fetchone()

    # Return snap_share if available, None for computed metrics
    return {
        "avg_target_share": None,  # Would need to be computed
        "avg_snap_share": result.avg_snap_share if result else None,
        "avg_route_participation": None,  # Would need to be computed
    }


def build_training_dataset(
    season: int, min_week: int, max_week: int, position: str, session: Session
) -> pd.DataFrame:
    """
    Build training dataset for a position and season.

    Args:
        season: Season year
        min_week: Minimum week (need historical data before this)
        max_week: Maximum week
        position: Position (QB, RB, WR, TE)
        session: Database session

    Returns:
        DataFrame with features and targets
    """
    # Get all player-game combinations
    query = text("""
        SELECT DISTINCT
            pgs.player_id,
            pgs.game_id,
            pgs.rec_yards as receiving_yards,
            pgs.rush_yards as rushing_yards,
            pgs.pass_yards as passing_yards,
            pgs.fantasy_points_ppr as fantasy_points,
            p.position
        FROM player_game_stats pgs
        JOIN games g ON pgs.game_id = g.game_id
        JOIN players p ON pgs.player_id = p.player_id
        WHERE g.season = :season
            AND g.week >= :min_week
            AND g.week <= :max_week
            AND p.position = :position
        ORDER BY g.week, pgs.player_id
    """)

    results = session.execute(
        query,
        {
            "season": season,
            "min_week": min_week,
            "max_week": max_week,
            "position": position,
        },
    ).fetchall()

    # Build features for each game
    dataset = []
    for row in results:
        features = build_features_for_game(row.player_id, row.game_id, session)

        if features and all(
            v is not None
            for v in [
                features.get("rolling_3_targets_mean"),
                features.get("rolling_3_rec_yards_mean"),
                features.get("team_pace"),
            ]
        ):
            # Add target variables
            if position in ["WR", "TE"]:
                features["target_yards"] = row.receiving_yards or 0
            elif position == "RB":
                features["target_yards"] = row.rushing_yards or 0
            elif position == "QB":
                features["target_yards"] = row.passing_yards or 0

            features["target_fantasy"] = row.fantasy_points or 0

            dataset.append(features)

    return pd.DataFrame(dataset)
