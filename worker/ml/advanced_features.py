"""Advanced feature engineering for stronger ML models."""

import sys
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

# Add API path
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import text
from sqlalchemy.orm import Session


def add_advanced_features(
    features: Dict[str, Any], player_id: int, game_id: int, session: Session
) -> Dict[str, Any]:
    """
    Add advanced features to improve model performance.

    Features added:
    - EWMA (Exponentially Weighted Moving Average) for recency bias
    - Variance/volatility metrics
    - Consistency scores
    - Momentum indicators (trending up/down)
    - Matchup history
    - Rest days
    - Home/away splits
    - Division/conference opponent flags
    - Recent target/touch trends
    """
    # Get detailed game history
    game_history = _get_detailed_game_history(player_id, game_id, session)

    if not game_history or len(game_history) < 3:
        return features

    position = features.get("position")

    # 1. EWMA features (recent games weighted more heavily)
    ewma_features = _calculate_ewma_features(game_history, position)
    features.update(ewma_features)

    # 2. Variance and consistency metrics
    variance_features = _calculate_variance_features(game_history, position)
    features.update(variance_features)

    # 3. Momentum indicators
    momentum_features = _calculate_momentum_features(game_history, position)
    features.update(momentum_features)

    # 4. Rest days
    rest_days = _calculate_rest_days(player_id, game_id, session)
    features["rest_days"] = rest_days
    features["rest_days_squared"] = rest_days**2 if rest_days else None

    # 5. Home/away performance splits
    split_features = _calculate_home_away_splits(player_id, game_id, session, position)
    features.update(split_features)

    # 6. Matchup history
    matchup_features = _calculate_matchup_history(player_id, game_id, session, position)
    features.update(matchup_features)

    # 7. Team context features
    team_features = _calculate_team_context(player_id, game_id, session)
    features.update(team_features)

    # 8. Ceiling and floor metrics
    ceiling_floor = _calculate_ceiling_floor(game_history, position)
    features.update(ceiling_floor)

    return features


def _get_detailed_game_history(
    player_id: int, game_id: int, session: Session, n_games: int = 10
) -> pd.DataFrame:
    """Get detailed game history for player."""
    query = text("""
        SELECT 
            pgs.targets,
            pgs.receptions,
            pgs.rec_yards,
            pgs.rec_td,
            pgs.carries,
            pgs.rush_yards,
            pgs.rush_td,
            pgs.pass_att,
            pgs.pass_cmp,
            pgs.pass_yards,
            pgs.pass_td,
            pgs.fantasy_points_ppr as fantasy_points,
            pgs.snap_share,
            pgs.red_zone_touches,
            g.kickoff_datetime,
            CASE WHEN p.team_id = g.home_team_id THEN 1 ELSE 0 END as is_home,
            CASE WHEN g.home_team_id = p.team_id THEN g.away_team_id ELSE g.home_team_id END as opponent_id
        FROM player_game_stats pgs
        JOIN games g ON pgs.game_id = g.game_id
        JOIN players p ON pgs.player_id = p.player_id
        WHERE pgs.player_id = :player_id
            AND g.kickoff_datetime < (
                SELECT kickoff_datetime FROM games WHERE game_id = :game_id
            )
        ORDER BY g.kickoff_datetime DESC
        LIMIT :n_games
    """)

    result = session.execute(
        query, {"player_id": player_id, "game_id": game_id, "n_games": n_games}
    ).fetchall()

    if not result:
        return pd.DataFrame()

    # Convert to dataframe
    df = pd.DataFrame([dict(row._mapping) for row in result])
    return df


def _calculate_ewma_features(df: pd.DataFrame, position: str) -> Dict[str, float]:
    """Calculate exponentially weighted moving averages."""
    if len(df) < 3:
        return {}

    features = {}
    alpha = 0.3  # Decay factor (higher = more weight on recent)

    if position in ["WR", "TE"]:
        features["ewma_targets"] = (
            df["targets"].ewm(alpha=alpha).mean().iloc[0]
            if not df["targets"].isna().all()
            else None
        )
        features["ewma_receptions"] = (
            df["receptions"].ewm(alpha=alpha).mean().iloc[0]
            if not df["receptions"].isna().all()
            else None
        )
        features["ewma_rec_yards"] = (
            df["rec_yards"].ewm(alpha=alpha).mean().iloc[0]
            if not df["rec_yards"].isna().all()
            else None
        )
        features["ewma_rec_td"] = (
            df["rec_td"].ewm(alpha=alpha).mean().iloc[0]
            if not df["rec_td"].isna().all()
            else None
        )

    if position in ["RB", "QB"]:
        features["ewma_carries"] = (
            df["carries"].ewm(alpha=alpha).mean().iloc[0]
            if not df["carries"].isna().all()
            else None
        )
        features["ewma_rush_yards"] = (
            df["rush_yards"].ewm(alpha=alpha).mean().iloc[0]
            if not df["rush_yards"].isna().all()
            else None
        )

    if position == "QB":
        features["ewma_pass_att"] = (
            df["pass_att"].ewm(alpha=alpha).mean().iloc[0]
            if not df["pass_att"].isna().all()
            else None
        )
        features["ewma_pass_yards"] = (
            df["pass_yards"].ewm(alpha=alpha).mean().iloc[0]
            if not df["pass_yards"].isna().all()
            else None
        )
        features["ewma_pass_td"] = (
            df["pass_td"].ewm(alpha=alpha).mean().iloc[0]
            if not df["pass_td"].isna().all()
            else None
        )

    features["ewma_fantasy"] = (
        df["fantasy_points"].ewm(alpha=alpha).mean().iloc[0]
        if not df["fantasy_points"].isna().all()
        else None
    )
    features["ewma_snap_share"] = (
        df["snap_share"].ewm(alpha=alpha).mean().iloc[0]
        if not df["snap_share"].isna().all()
        else None
    )

    return features


def _calculate_variance_features(df: pd.DataFrame, position: str) -> Dict[str, float]:
    """Calculate variance and consistency metrics."""
    if len(df) < 3:
        return {}

    features = {}

    # Fantasy point variance
    features["fantasy_std"] = (
        float(df["fantasy_points"].std())
        if not df["fantasy_points"].isna().all()
        else None
    )
    features["fantasy_cv"] = (
        float(df["fantasy_points"].std() / df["fantasy_points"].mean())
        if not df["fantasy_points"].isna().all() and df["fantasy_points"].mean() > 0
        else None
    )

    # Position-specific variance
    if position in ["WR", "TE"]:
        features["targets_std"] = (
            float(df["targets"].std()) if not df["targets"].isna().all() else None
        )
        features["rec_yards_std"] = (
            float(df["rec_yards"].std()) if not df["rec_yards"].isna().all() else None
        )

    if position in ["RB", "QB"]:
        features["rush_yards_std"] = (
            float(df["rush_yards"].std()) if not df["rush_yards"].isna().all() else None
        )

    if position == "QB":
        features["pass_yards_std"] = (
            float(df["pass_yards"].std()) if not df["pass_yards"].isna().all() else None
        )

    # Snap share consistency
    features["snap_share_std"] = (
        float(df["snap_share"].std()) if not df["snap_share"].isna().all() else None
    )

    return features


def _calculate_momentum_features(df: pd.DataFrame, position: str) -> Dict[str, float]:
    """Calculate momentum/trend indicators."""
    if len(df) < 4:
        return {}

    features = {}

    # Fantasy points trend (recent 3 vs previous 3)
    if len(df) >= 6:
        recent_3 = df["fantasy_points"].iloc[:3].mean()
        previous_3 = df["fantasy_points"].iloc[3:6].mean()

        if previous_3 > 0:
            features["fantasy_momentum"] = float((recent_3 - previous_3) / previous_3)
        else:
            features["fantasy_momentum"] = None
    else:
        features["fantasy_momentum"] = None

    # Position-specific trends
    if position in ["WR", "TE"]:
        if len(df) >= 6:
            recent_targets = df["targets"].iloc[:3].mean()
            previous_targets = df["targets"].iloc[3:6].mean()

            if previous_targets > 0:
                features["targets_momentum"] = float(
                    (recent_targets - previous_targets) / previous_targets
                )
            else:
                features["targets_momentum"] = None
        else:
            features["targets_momentum"] = None

        # Trend line slope for yards
        if not df["rec_yards"].isna().all() and len(df) >= 5:
            x = np.arange(len(df[:5]))
            y = df["rec_yards"].iloc[:5].fillna(df["rec_yards"].mean()).values
            slope = np.polyfit(x, y, 1)[0]
            features["rec_yards_trend"] = float(slope)
        else:
            features["rec_yards_trend"] = None

    if position in ["RB", "QB"]:
        if not df["rush_yards"].isna().all() and len(df) >= 5:
            x = np.arange(len(df[:5]))
            y = df["rush_yards"].iloc[:5].fillna(df["rush_yards"].mean()).values
            slope = np.polyfit(x, y, 1)[0]
            features["rush_yards_trend"] = float(slope)
        else:
            features["rush_yards_trend"] = None

    return features


def _calculate_rest_days(
    player_id: int, game_id: int, session: Session
) -> Optional[int]:
    """Calculate days of rest since last game."""
    query = text("""
        WITH current_game AS (
            SELECT kickoff_datetime
            FROM games
            WHERE game_id = :game_id
        ),
        previous_game AS (
            SELECT g.kickoff_datetime
            FROM player_game_stats pgs
            JOIN games g ON pgs.game_id = g.game_id
            WHERE pgs.player_id = :player_id
                AND g.kickoff_datetime < (SELECT kickoff_datetime FROM current_game)
            ORDER BY g.kickoff_datetime DESC
            LIMIT 1
        )
        SELECT 
            CAST((julianday((SELECT kickoff_datetime FROM current_game)) - 
                  julianday((SELECT kickoff_datetime FROM previous_game))) AS INTEGER) as rest_days
    """)

    result = session.execute(
        query, {"player_id": player_id, "game_id": game_id}
    ).fetchone()

    if result and result.rest_days:
        return int(result.rest_days)

    return None


def _calculate_home_away_splits(
    player_id: int, game_id: int, session: Session, position: str
) -> Dict[str, float]:
    """Calculate home vs away performance splits."""
    query = text("""
        SELECT 
            CASE WHEN p.team_id = g.home_team_id THEN 1 ELSE 0 END as is_home,
            AVG(pgs.fantasy_points_ppr) as avg_fantasy,
            AVG(CASE WHEN :position IN ('WR', 'TE') THEN pgs.rec_yards ELSE pgs.rush_yards END) as avg_yards
        FROM player_game_stats pgs
        JOIN games g ON pgs.game_id = g.game_id
        JOIN players p ON pgs.player_id = p.player_id
        WHERE pgs.player_id = :player_id
            AND g.kickoff_datetime < (
                SELECT kickoff_datetime FROM games WHERE game_id = :game_id
            )
        GROUP BY is_home
    """)

    result = session.execute(
        query, {"player_id": player_id, "game_id": game_id, "position": position}
    ).fetchall()

    features = {}
    home_stats = None
    away_stats = None

    for row in result:
        if row.is_home:
            home_stats = {"fantasy": row.avg_fantasy, "yards": row.avg_yards}
        else:
            away_stats = {"fantasy": row.avg_fantasy, "yards": row.avg_yards}

    if home_stats and away_stats:
        features["home_away_fantasy_diff"] = float(
            home_stats["fantasy"] - away_stats["fantasy"]
        )
        features["home_away_yards_diff"] = float(
            home_stats["yards"] - away_stats["yards"]
        )
    else:
        features["home_away_fantasy_diff"] = None
        features["home_away_yards_diff"] = None

    return features


def _calculate_matchup_history(
    player_id: int, game_id: int, session: Session, position: str
) -> Dict[str, float]:
    """Calculate historical performance against opponent."""
    query = text("""
        SELECT 
            AVG(pgs.fantasy_points_ppr) as avg_fantasy_vs_opp,
            AVG(CASE WHEN :position IN ('WR', 'TE') THEN pgs.rec_yards ELSE pgs.rush_yards END) as avg_yards_vs_opp,
            COUNT(*) as games_vs_opp
        FROM player_game_stats pgs
        JOIN games g ON pgs.game_id = g.game_id
        JOIN players p ON pgs.player_id = p.player_id
        WHERE pgs.player_id = :player_id
            AND g.kickoff_datetime < (
                SELECT kickoff_datetime FROM games WHERE game_id = :game_id
            )
            AND (
                CASE 
                    WHEN p.team_id = g.home_team_id THEN g.away_team_id
                    ELSE g.home_team_id
                END = (
                    SELECT CASE 
                        WHEN p2.team_id = g2.home_team_id THEN g2.away_team_id
                        ELSE g2.home_team_id
                    END
                    FROM games g2
                    JOIN players p2 ON p2.player_id = :player_id
                    WHERE g2.game_id = :game_id
                )
            )
    """)

    result = session.execute(
        query, {"player_id": player_id, "game_id": game_id, "position": position}
    ).fetchone()

    features = {}
    if result and result.games_vs_opp and result.games_vs_opp > 0:
        features["avg_fantasy_vs_opp"] = float(result.avg_fantasy_vs_opp or 0)
        features["avg_yards_vs_opp"] = float(result.avg_yards_vs_opp or 0)
        features["games_vs_opp"] = int(result.games_vs_opp)
    else:
        features["avg_fantasy_vs_opp"] = None
        features["avg_yards_vs_opp"] = None
        features["games_vs_opp"] = 0

    return features


def _calculate_team_context(
    player_id: int, game_id: int, session: Session
) -> Dict[str, float]:
    """Calculate team context features."""
    query = text("""
        WITH recent_team_games AS (
            SELECT 
                tgs.points as team_points,
                tgs.offensive_rating,
                g.kickoff_datetime
            FROM team_game_stats tgs
            JOIN games g ON tgs.game_id = g.game_id
            JOIN players p ON tgs.team_id = p.team_id
            WHERE p.player_id = :player_id
                AND g.kickoff_datetime < (
                    SELECT kickoff_datetime FROM games WHERE game_id = :game_id
                )
            ORDER BY g.kickoff_datetime DESC
            LIMIT 3
        )
        SELECT 
            AVG(team_points) as avg_team_points,
            AVG(offensive_rating) as avg_offensive_rating
        FROM recent_team_games
    """)

    result = session.execute(
        query, {"player_id": player_id, "game_id": game_id}
    ).fetchone()

    features = {}
    if result:
        features["recent_team_points_avg"] = (
            float(result.avg_team_points or 0) if result.avg_team_points else None
        )
        features["recent_offensive_rating"] = (
            float(result.avg_offensive_rating or 0)
            if result.avg_offensive_rating
            else None
        )
    else:
        features["recent_team_points_avg"] = None
        features["recent_offensive_rating"] = None

    return features


def _calculate_ceiling_floor(df: pd.DataFrame, position: str) -> Dict[str, float]:
    """Calculate ceiling (90th percentile) and floor (10th percentile) metrics."""
    if len(df) < 5:
        return {}

    features = {}

    # Fantasy points ceiling and floor
    features["fantasy_ceiling_p90"] = (
        float(df["fantasy_points"].quantile(0.9))
        if not df["fantasy_points"].isna().all()
        else None
    )
    features["fantasy_floor_p10"] = (
        float(df["fantasy_points"].quantile(0.1))
        if not df["fantasy_points"].isna().all()
        else None
    )

    # Yards ceiling and floor
    if position in ["WR", "TE"]:
        features["yards_ceiling_p90"] = (
            float(df["rec_yards"].quantile(0.9))
            if not df["rec_yards"].isna().all()
            else None
        )
        features["yards_floor_p10"] = (
            float(df["rec_yards"].quantile(0.1))
            if not df["rec_yards"].isna().all()
            else None
        )
    elif position == "RB":
        features["yards_ceiling_p90"] = (
            float(df["rush_yards"].quantile(0.9))
            if not df["rush_yards"].isna().all()
            else None
        )
        features["yards_floor_p10"] = (
            float(df["rush_yards"].quantile(0.1))
            if not df["rush_yards"].isna().all()
            else None
        )
    elif position == "QB":
        features["yards_ceiling_p90"] = (
            float(df["pass_yards"].quantile(0.9))
            if not df["pass_yards"].isna().all()
            else None
        )
        features["yards_floor_p10"] = (
            float(df["pass_yards"].quantile(0.1))
            if not df["pass_yards"].isna().all()
            else None
        )

    # Boom/bust rate (games > 90th percentile or < 10th percentile)
    if not df["fantasy_points"].isna().all():
        ceiling = features["fantasy_ceiling_p90"]
        floor = features["fantasy_floor_p10"]

        if ceiling and floor:
            boom_games = (df["fantasy_points"] >= ceiling).sum()
            bust_games = (df["fantasy_points"] <= floor).sum()
            total_games = len(df)

            features["boom_rate"] = float(boom_games / total_games)
            features["bust_rate"] = float(bust_games / total_games)
        else:
            features["boom_rate"] = None
            features["bust_rate"] = None
    else:
        features["boom_rate"] = None
        features["bust_rate"] = None

    return features
