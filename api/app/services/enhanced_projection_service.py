"""Enhanced service for generating ML-based projections with real models."""

import json
import pickle
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

# Add worker path for ML models and features
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "worker"))

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.game import Game
from app.models.player import Player
from app.models.team import Team

# Try to import feature engineering and filtering
try:
    sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "worker" / "ml"))
    from enhanced_filtering import UsageFilter, filter_projections_by_usage
    from feature_engineering import build_features_for_game

    FEATURES_AVAILABLE = True
    FILTERING_AVAILABLE = True
except ImportError as e:
    FEATURES_AVAILABLE = False
    FILTERING_AVAILABLE = False
    print(f"Warning: Feature engineering not available: {e}")


class EnhancedProjectionService:
    """Service for ML-based projections using real trained models."""

    def __init__(self, db: Session):
        self.db = db
        self.model_cache = {}
        self.model_dir = Path(__file__).parent.parent.parent.parent / "worker" / "ml" / "models"
        self.feature_service_available = FEATURES_AVAILABLE

    def _load_model(self, position: str, model_type: str = "xgboost"):
        """Load a trained model from disk."""
        model_id = f"{position}_yards_{model_type}"

        if model_id in self.model_cache:
            return self.model_cache[model_id]

        try:
            # Load metadata
            meta_path = self.model_dir / f"{model_id}_metadata.json"
            if not meta_path.exists():
                return None

            with open(meta_path, "r") as f:
                metadata = json.load(f)

            # Load model
            model_path = self.model_dir / f"{model_id}_model.pkl"
            with open(model_path, "rb") as f:
                model = pickle.load(f)

            # Load scaler
            scaler_path = self.model_dir / f"{model_id}_scaler.pkl"
            with open(scaler_path, "rb") as f:
                scaler = pickle.load(f)

            self.model_cache[model_id] = {"model": model, "scaler": scaler, "metadata": metadata}

            return self.model_cache[model_id]

        except Exception as e:
            print(f"Error loading model {model_id}: {e}")
            return None

    def get_projections(
        self,
        week: int,
        season: int = 2024,
        position: Optional[str] = None,
        model_type: str = "xgboost",
    ) -> List[Dict[str, Any]]:
        """
        Get projections for players in a given week using real ML models.

        Args:
            week: Week number
            season: Season year
            position: Filter by position
            model_type: 'ridge', 'xgboost', 'lightgbm', or 'ensemble'

        Returns:
            List of projection dictionaries
        """
        # Get all games for the week
        query = text("""
            SELECT 
                p.player_id,
                p.name as player_name,
                p.position,
                p.team_id,
                t.abbr as team_abbr,
                g.game_id,
                g.week,
                g.home_team_id,
                g.away_team_id,
                CASE WHEN p.team_id = g.home_team_id THEN 1 ELSE 0 END as is_home
            FROM players p
            JOIN teams t ON p.team_id = t.team_id
            CROSS JOIN games g
            WHERE g.season = :season
                AND g.week = :week
                AND p.status = 'Active'
                AND (p.team_id = g.home_team_id OR p.team_id = g.away_team_id)
                AND (:position IS NULL OR p.position = :position)
            ORDER BY p.position, p.name
            LIMIT 100
        """)

        results = self.db.execute(
            query, {"season": season, "week": week, "position": position}
        ).fetchall()

        projections = []

        for row in results:
            try:
                # Get opponent
                opponent_id = row.away_team_id if row.is_home else row.home_team_id
                opponent = self.db.query(Team).filter(Team.team_id == opponent_id).first()

                # Try to use real model, fall back to mock
                projection_result = self._generate_projection_with_model(
                    row.player_id, row.position, row.game_id, model_type
                )

                if projection_result:
                    # Get game environment data
                    game_env = self._get_game_environment(row.game_id, row.team_id)

                    projections.append(
                        {
                            "player_id": row.player_id,
                            "game_id": row.game_id,  # Add for filtering
                            "player_name": row.player_name,
                            "position": row.position,
                            "team_abbr": row.team_abbr,
                            "opponent_abbr": opponent.abbr if opponent else "UNK",
                            "is_home": bool(row.is_home),
                            "projected_yards": projection_result["prediction"],
                            "confidence_interval_lower": projection_result["lower_bound"],
                            "confidence_interval_upper": projection_result["upper_bound"],
                            "model_type": model_type,
                            "model_version": projection_result.get("model_version", "v1.0"),
                            "recent_form": self._get_recent_form(row.player_id),
                            "matchup_context": projection_result.get("matchup_context", {}),
                            "game_environment": game_env,
                            "prediction_quality": projection_result.get("quality", "mock"),
                        }
                    )
            except Exception as e:
                print(f"Error generating projection for player {row.player_id}: {e}")
                continue

        # Apply usage-based filtering to remove low-snap players
        if FILTERING_AVAILABLE and projections:
            try:
                projections = filter_projections_by_usage(projections, self.db)
            except Exception as e:
                print(f"Warning: Could not apply usage filtering: {e}")

        return projections

    def _get_game_environment(self, game_id: int, team_id: int) -> Optional[Dict[str, Any]]:
        """Get Vegas lines and weather data for a game."""
        try:
            query = text("""
                SELECT 
                    home_team_id,
                    away_team_id,
                    spread,
                    over_under,
                    home_implied_total,
                    away_implied_total,
                    temperature,
                    wind_speed,
                    is_dome,
                    precipitation,
                    weather_description
                FROM games
                WHERE game_id = :game_id
            """)

            result = self.db.execute(query, {"game_id": game_id}).fetchone()

            if not result:
                return None

            # Determine perspective
            is_home = team_id == result.home_team_id

            return {
                "spread": result.spread if is_home else (-result.spread if result.spread else None),
                "over_under": result.over_under,
                "implied_total": result.home_implied_total
                if is_home
                else result.away_implied_total,
                "opponent_implied_total": result.away_implied_total
                if is_home
                else result.home_implied_total,
                "temperature": result.temperature,
                "wind_speed": result.wind_speed if not result.is_dome else 0,
                "is_dome": result.is_dome,
                "precipitation": result.precipitation if not result.is_dome else "none",
                "weather_description": result.weather_description
                if not result.is_dome
                else "Indoor (Dome)",
            }

        except Exception as e:
            print(f"Error getting game environment for game {game_id}: {e}")
            return None

    def _generate_projection_with_model(
        self, player_id: int, position: str, game_id: int, model_type: str = "xgboost"
    ) -> Optional[Dict[str, Any]]:
        """Generate projection using real ML model if available."""
        # Load model
        model_data = self._load_model(position, model_type)

        if not model_data or not self.feature_service_available:
            # Fall back to mock projection
            return self._generate_mock_projection(player_id, position, game_id)

        try:
            # Build features for this player-game
            features = build_features_for_game(player_id, game_id, self.db)

            if not features:
                return self._generate_mock_projection(player_id, position, game_id)

            # Prepare feature vector
            feature_columns = model_data["metadata"]["feature_columns"]
            feature_vector = []

            for col in feature_columns:
                val = features.get(col)
                if val is None or (isinstance(val, float) and np.isnan(val)):
                    # Use median for missing values
                    val = 0  # Default to 0 for safety
                feature_vector.append(val)

            # Make prediction
            X = np.array(feature_vector).reshape(1, -1)
            X_scaled = model_data["scaler"].transform(X)

            if model_type == "ensemble":
                # Average predictions from ensemble
                prediction = 0
                for m in model_data["model"].values():
                    prediction += m.predict(X_scaled)[0]
                prediction /= len(model_data["model"])
            else:
                prediction = model_data["model"].predict(X_scaled)[0]

            # Clip negative
            prediction = max(0, prediction)

            # Calculate confidence intervals based on model residuals
            # Use 80% confidence interval (± 1.28 std)
            residual_std = model_data["metadata"].get("train_rmse", prediction * 0.3)
            lower_bound = max(0, prediction - 1.28 * residual_std)
            upper_bound = prediction + 1.28 * residual_std

            return {
                "prediction": float(prediction),
                "lower_bound": float(lower_bound),
                "upper_bound": float(upper_bound),
                "model_version": model_data["metadata"].get("trained_at", "unknown"),
                "quality": "ml_model",
                "matchup_context": {
                    "opponent_dvp": features.get("opponent_dvp_yards"),
                    "team_pace": features.get("team_pace"),
                    "implied_plays": features.get("implied_plays"),
                },
            }

        except Exception as e:
            print(f"Error using ML model for player {player_id}: {e}")
            return self._generate_mock_projection(player_id, position, game_id)

    def _generate_mock_projection(
        self, player_id: int, position: str, game_id: int
    ) -> Optional[Dict[str, Any]]:
        """Generate mock projection based on recent performance."""
        # Get recent average
        query = text("""
            SELECT 
                AVG(CASE 
                    WHEN :position IN ('WR', 'TE') THEN pgs.rec_yards
                    WHEN :position = 'RB' THEN pgs.rush_yards
                    WHEN :position = 'QB' THEN pgs.pass_yards
                    ELSE NULL
                END) as avg_yards
            FROM player_game_stats pgs
            JOIN games g ON pgs.game_id = g.game_id
            WHERE pgs.player_id = :player_id
                AND g.kickoff_datetime < (
                    SELECT kickoff_datetime FROM games WHERE game_id = :game_id
                )
            ORDER BY g.kickoff_datetime DESC
            LIMIT 3
        """)

        result = self.db.execute(
            query, {"player_id": player_id, "position": position, "game_id": game_id}
        ).fetchone()

        if result and result.avg_yards:
            # Add some variance
            import random

            prediction = float(result.avg_yards * random.uniform(0.9, 1.1))
            return {
                "prediction": prediction,
                "lower_bound": prediction * 0.7,
                "upper_bound": prediction * 1.3,
                "quality": "mock",
                "model_version": "fallback",
            }

        return None

    def _get_recent_form(self, player_id: int) -> Dict[str, float]:
        """Get recent performance stats."""
        query = text("""
            SELECT 
                AVG(pgs.fantasy_points_ppr) as avg_fantasy,
                AVG(pgs.targets) as avg_targets,
                AVG(pgs.rec_yards) as avg_rec_yards,
                AVG(pgs.rush_yards) as avg_rush_yards
            FROM player_game_stats pgs
            JOIN games g ON pgs.game_id = g.game_id
            WHERE pgs.player_id = :player_id
            ORDER BY g.kickoff_datetime DESC
            LIMIT 3
        """)

        result = self.db.execute(query, {"player_id": player_id}).fetchone()

        if result:
            return {
                "avg_fantasy_l3": float(result.avg_fantasy or 0),
                "avg_targets_l3": float(result.avg_targets or 0),
                "avg_rec_yards_l3": float(result.avg_rec_yards or 0),
                "avg_rush_yards_l3": float(result.avg_rush_yards or 0),
            }

        return {}

    def get_model_performance(self) -> List[Dict[str, Any]]:
        """Get performance metrics for all trained models."""
        model_performances = []

        # Check for backtest results
        backtest_dir = (
            Path(__file__).parent.parent.parent.parent / "worker" / "ml" / "backtest_results"
        )

        # Find all model metadata files
        if self.model_dir.exists():
            for meta_file in self.model_dir.glob("*_metadata.json"):
                try:
                    with open(meta_file, "r") as f:
                        metadata = json.load(f)

                    model_id = meta_file.stem.replace("_metadata", "")

                    perf = {
                        "model_id": model_id,
                        "position": metadata["position"],
                        "model_type": metadata["model_type"],
                        "target": metadata["target"],
                        "train_mae": metadata.get("train_mae"),
                        "train_rmse": metadata.get("train_rmse"),
                        "train_r2": metadata.get("train_r2"),
                        "cv_mae": metadata.get("cv_mae"),
                        "cv_rmse": metadata.get("cv_rmse"),
                        "n_train_samples": metadata.get("n_train_samples"),
                        "trained_at": metadata.get("trained_at"),
                        "n_features": len(metadata.get("feature_columns", [])),
                    }

                    # Check for backtest results
                    backtest_file = backtest_dir / f"{model_id}_backtest.json"
                    if backtest_file.exists():
                        with open(backtest_file, "r") as f:
                            backtest = json.load(f)

                        perf.update(
                            {
                                "test_mae": backtest.get("mae"),
                                "test_rmse": backtest.get("rmse"),
                                "test_r2": backtest.get("r2"),
                                "n_test_samples": backtest.get("n_samples"),
                            }
                        )

                    model_performances.append(perf)

                except Exception as e:
                    print(f"Error loading model metadata: {e}")
                    continue

        return model_performances
