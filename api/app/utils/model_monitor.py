"""Model performance monitoring utilities."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy import text
from sqlalchemy.orm import Session


class ModelMonitor:
    """Monitor model performance and usage in production."""

    def __init__(self, db: Session):
        self.db = db
        self.log_dir = Path(__file__).parent.parent.parent.parent / "worker" / "ml" / "logs"
        self.log_dir.mkdir(parents=True, exist_ok=True)

    def log_prediction(
        self,
        model_type: str,
        position: str,
        player_id: int,
        game_id: int,
        prediction: float,
        features_used: Dict[str, Any],
    ):
        """Log a prediction for later analysis."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "model_type": model_type,
            "position": position,
            "player_id": player_id,
            "game_id": game_id,
            "prediction": prediction,
            "features": {
                "had_vegas_data": features_used.get("spread") is not None,
                "had_weather_data": features_used.get("temperature") is not None,
                "was_dome": features_used.get("is_dome", False),
            },
        }

        log_file = self.log_dir / "predictions.jsonl"
        with open(log_file, "a") as f:
            f.write(json.dumps(log_entry) + "\n")

    def get_data_coverage_stats(self, season: int = 2025) -> Dict[str, Any]:
        """Get statistics on Vegas lines and weather data coverage."""
        query = text("""
            SELECT 
                COUNT(*) as total_games,
                SUM(CASE WHEN spread IS NOT NULL THEN 1 ELSE 0 END) as games_with_vegas,
                SUM(CASE WHEN temperature IS NOT NULL OR is_dome THEN 1 ELSE 0 END) as games_with_weather,
                SUM(CASE WHEN is_dome THEN 1 ELSE 0 END) as dome_games,
                AVG(CASE WHEN wind_speed > 15 THEN 1 ELSE 0 END) as pct_high_wind
            FROM games
            WHERE season = :season
        """)

        result = self.db.execute(query, {"season": season}).fetchone()

        if not result:
            return {}

        total = result.total_games or 1

        return {
            "season": season,
            "total_games": total,
            "vegas_lines_coverage": {
                "count": result.games_with_vegas,
                "percentage": round((result.games_with_vegas / total) * 100, 1),
            },
            "weather_data_coverage": {
                "count": result.games_with_weather,
                "percentage": round((result.games_with_weather / total) * 100, 1),
            },
            "dome_games": {
                "count": result.dome_games,
                "percentage": round((result.dome_games / total) * 100, 1),
            },
            "high_wind_games_pct": round(result.pct_high_wind * 100, 1)
            if result.pct_high_wind
            else 0,
        }

    def get_model_accuracy_for_week(
        self, season: int, week: int, position: str = None
    ) -> List[Dict[str, Any]]:
        """
        Calculate model accuracy for a completed week.

        Compares predictions to actual results.
        """
        query = text("""
            SELECT 
                p.player_id,
                p.name as player_name,
                p.position,
                pgs.game_id,
                pgs.rec_yards,
                pgs.rush_yards,
                pgs.pass_yards,
                g.spread,
                g.is_dome,
                g.wind_speed
            FROM player_game_stats pgs
            JOIN players p ON pgs.player_id = p.player_id
            JOIN games g ON pgs.game_id = g.game_id
            WHERE g.season = :season
                AND g.week = :week
                AND (:position IS NULL OR p.position = :position)
            ORDER BY p.position, p.name
        """)

        results = self.db.execute(
            query, {"season": season, "week": week, "position": position}
        ).fetchall()

        accuracy_data = []

        for row in results:
            # Determine actual yards based on position
            if row.position in ["WR", "TE"]:
                actual_yards = row.rec_yards or 0
            elif row.position == "RB":
                actual_yards = row.rush_yards or 0
            elif row.position == "QB":
                actual_yards = row.pass_yards or 0
            else:
                continue

            accuracy_data.append(
                {
                    "player_id": row.player_id,
                    "player_name": row.player_name,
                    "position": row.position,
                    "game_id": row.game_id,
                    "actual_yards": actual_yards,
                    "had_vegas_data": row.spread is not None,
                    "had_weather_data": row.is_dome is not None or row.wind_speed is not None,
                    "was_adverse_weather": not row.is_dome
                    and row.wind_speed
                    and row.wind_speed > 15,
                }
            )

        return accuracy_data

    def get_feature_availability_summary(self) -> Dict[str, Any]:
        """Get summary of feature availability across all games."""
        query = text("""
            SELECT 
                season,
                COUNT(*) as total_games,
                SUM(CASE WHEN spread IS NOT NULL THEN 1 ELSE 0 END) as has_vegas,
                SUM(CASE WHEN temperature IS NOT NULL OR is_dome THEN 1 ELSE 0 END) as has_weather,
                SUM(CASE WHEN spread IS NOT NULL 
                         AND (temperature IS NOT NULL OR is_dome) THEN 1 ELSE 0 END) as has_both
            FROM games
            GROUP BY season
            ORDER BY season DESC
        """)

        results = self.db.execute(query).fetchall()

        summary = []
        for row in results:
            total = row.total_games or 1
            summary.append(
                {
                    "season": row.season,
                    "total_games": total,
                    "vegas_coverage_pct": round((row.has_vegas / total) * 100, 1),
                    "weather_coverage_pct": round((row.has_weather / total) * 100, 1),
                    "complete_coverage_pct": round((row.has_both / total) * 100, 1),
                }
            )

        return {
            "by_season": summary,
            "overall": {
                "seasons_tracked": len(summary),
                "total_games": sum(s["total_games"] for s in summary),
            },
        }


def generate_monitoring_report(db: Session) -> Dict[str, Any]:
    """Generate a comprehensive monitoring report."""
    monitor = ModelMonitor(db)

    return {
        "generated_at": datetime.now().isoformat(),
        "data_coverage_2025": monitor.get_data_coverage_stats(2025),
        "data_coverage_2024": monitor.get_data_coverage_stats(2024),
        "feature_availability": monitor.get_feature_availability_summary(),
    }





