"""Service for generating and serving projections."""

import json
import pickle
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# Add worker path for ML models
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "worker"))

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.game import Game
from app.models.player import Player
from app.models.team import Team


class ProjectionService:
    """Service for ML-based projections."""

    def __init__(self, db: Session):
        self.db = db
        self.model_cache = {}
        self.model_dir = Path(__file__).parent.parent.parent.parent / "worker" / "ml" / "models"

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
        Get projections for players in a given week.

        Args:
            week: Week number
            season: Season year
            position: Filter by position
            model_type: 'ridge' or 'xgboost'

        Returns:
            List of projection dictionaries
        """
        # For now, return mock projections
        # In production, this would:
        # 1. Get all games for the week
        # 2. For each game, get relevant players
        # 3. Build features using feature_engineering module
        # 4. Load model and make predictions
        # 5. Calculate confidence intervals
        # 6. Add context (recent form, matchup factors)

        query = text("""
            SELECT 
                p.player_id,
                p.name as player_name,
                p.position,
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
            LIMIT 50
        """)

        results = self.db.execute(
            query, {"season": season, "week": week, "position": position}
        ).fetchall()

        projections = []

        for row in results:
            # Get opponent
            opponent_id = row.away_team_id if row.is_home else row.home_team_id
            opponent = self.db.query(Team).filter(Team.team_id == opponent_id).first()

            # Mock projection (in production, use actual model)
            projected_yards = self._generate_mock_projection(
                row.player_id, row.position, row.game_id
            )

            if projected_yards is not None:
                projections.append(
                    {
                        "player_id": row.player_id,
                        "player_name": row.player_name,
                        "position": row.position,
                        "team_abbr": row.team_abbr,
                        "opponent_abbr": opponent.abbr if opponent else "UNK",
                        "is_home": bool(row.is_home),
                        "projected_yards": projected_yards,
                        "confidence_interval_lower": projected_yards * 0.7,
                        "confidence_interval_upper": projected_yards * 1.3,
                        "model_type": model_type,
                        "model_version": "v1.0",
                        "recent_form": self._get_recent_form(row.player_id),
                        "matchup_context": {},
                    }
                )

        return projections

    def _generate_mock_projection(
        self, player_id: int, position: str, game_id: int
    ) -> Optional[float]:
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

            return float(result.avg_yards * random.uniform(0.9, 1.1))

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

    def explain_projection(
        self, player_id: int, game_id: int, model_type: str = "xgboost"
    ) -> Dict[str, Any]:
        """
        Explain a projection using top feature drivers.

        Args:
            player_id: Player ID
            game_id: Game ID
            model_type: Model type

        Returns:
            Explanation dictionary
        """
        # Get player info
        player = self.db.query(Player).filter(Player.player_id == player_id).first()

        if not player:
            raise ValueError(f"Player {player_id} not found")

        # In production, this would:
        # 1. Build features for this player-game
        # 2. Get feature importances from model
        # 3. Identify top 3 drivers
        # 4. Generate narrative

        # Mock explanation
        projection = self._generate_mock_projection(player_id, player.position, game_id)

        if projection is None:
            projection = 50.0

        top_drivers = [
            {
                "factor": "Recent form",
                "value": "9.2 targets/game last 3 weeks",
                "impact": "+15 yards",
            },
            {"factor": "Opponent defense", "value": "Ranks 28th vs WR", "impact": "+8 yards"},
            {"factor": "Team pace", "value": "68 plays/game (high)", "impact": "+5 yards"},
        ]

        context = (
            f"{player.name} projected for {projection:.1f} yards based on strong recent "
            f"performance and favorable matchup. Target volume has been consistent at 9+ per game."
        )

        return {
            "player_id": player_id,
            "player_name": player.name,
            "projection": projection,
            "model_type": model_type,
            "top_drivers": top_drivers,
            "context": context,
            "disclaimer": "This explanation is educational only. Not betting advice.",
        }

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
                        "n_train_samples": metadata.get("n_train_samples"),
                        "trained_at": metadata.get("trained_at"),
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
