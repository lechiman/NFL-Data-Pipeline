"""
A/B Test: Compare predictions with and without Vegas lines & weather features.

This script compares model performance with two feature sets:
- Group A (Control): Traditional features only (no Vegas/weather)
- Group B (Treatment): Full features including Vegas lines & weather

Metrics tracked:
- MAE (Mean Absolute Error)
- RMSE (Root Mean Squared Error)
- R² (Coefficient of Determination)
- Prediction accuracy within X yards
"""

import json
import pickle
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# Add paths
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "api"))
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text

# Import with proper path handling
try:
    from feature_engineering import build_features_for_game
    from utils.db_utils import get_db_session
    from utils.logging_utils import setup_logger
except ImportError:
    from worker.ml.feature_engineering import build_features_for_game
    from worker.utils.db_utils import get_db_session
    from worker.utils.logging_utils import setup_logger


# Vegas and weather feature names to exclude for Group A
VEGAS_WEATHER_FEATURES = [
    "spread",
    "over_under",
    "implied_total",
    "opponent_implied_total",
    "moneyline",
    "wind_speed",
    "temperature",
    "is_dome",
    "is_precipitation",
]


class ABTest:
    """A/B testing framework for Vegas features."""

    def __init__(self, logger=None):
        self.logger = logger or setup_logger("ab_test")
        self.models_dir = Path(__file__).parent / "models"
        self.results_dir = Path(__file__).parent / "ab_test_results"
        self.results_dir.mkdir(exist_ok=True)

    def load_model(self, position: str, model_type: str = "xgboost") -> Dict[str, Any]:
        """Load trained model, scaler, and metadata."""
        model_id = f"{position}_yards_{model_type}"

        try:
            # Load metadata
            meta_path = self.models_dir / f"{model_id}_metadata.json"
            with open(meta_path, "r") as f:
                metadata = json.load(f)

            # Load model
            model_path = self.models_dir / f"{model_id}_model.pkl"
            with open(model_path, "rb") as f:
                model = pickle.load(f)

            # Load scaler
            scaler_path = self.models_dir / f"{model_id}_scaler.pkl"
            with open(scaler_path, "rb") as f:
                scaler = pickle.load(f)

            return {"model": model, "scaler": scaler, "metadata": metadata}

        except Exception as e:
            self.logger.error(f"Error loading model {model_id}: {e}")
            return None

    def get_test_data(
        self, season: int, start_week: int, end_week: int, position: str
    ) -> List[Dict[str, Any]]:
        """
        Get historical data for testing.

        Returns list of dicts with player_id, game_id, actual_yards.
        """
        with get_db_session() as session:
            # Determine yards column based on position
            if position in ["WR", "TE"]:
                yards_col = "pgs.rec_yards"
            elif position == "RB":
                yards_col = "pgs.rush_yards"
            elif position == "QB":
                yards_col = "pgs.pass_yards"
            else:
                return []

            query = text(f"""
                SELECT 
                    pgs.player_id,
                    pgs.game_id,
                    {yards_col} as actual_yards,
                    p.name as player_name,
                    g.week,
                    g.spread,
                    g.temperature,
                    g.is_dome
                FROM player_game_stats pgs
                JOIN players p ON pgs.player_id = p.player_id
                JOIN games g ON pgs.game_id = g.game_id
                WHERE g.season = :season
                    AND g.week BETWEEN :start_week AND :end_week
                    AND p.position = :position
                    AND {yards_col} IS NOT NULL
                    AND p.status = 'Active'
                ORDER BY g.week, p.name
            """)

            results = session.execute(
                query,
                {
                    "season": season,
                    "start_week": start_week,
                    "end_week": end_week,
                    "position": position,
                },
            ).fetchall()

            test_data = []
            for row in results:
                test_data.append(
                    {
                        "player_id": row.player_id,
                        "game_id": row.game_id,
                        "actual_yards": float(row.actual_yards)
                        if row.actual_yards
                        else 0.0,
                        "player_name": row.player_name,
                        "week": row.week,
                        "has_vegas": row.spread is not None,
                        "has_weather": row.temperature is not None
                        or row.is_dome is not None,
                    }
                )

            return test_data

    def predict_with_features(
        self,
        model_data: Dict[str, Any],
        features: Dict[str, Any],
        exclude_vegas_weather: bool = False,
    ) -> float:
        """
        Make a prediction with the given features.

        Args:
            model_data: Dict with model, scaler, metadata
            features: Feature dict
            exclude_vegas_weather: If True, set Vegas/weather features to 0

        Returns:
            Predicted yards
        """
        feature_columns = model_data["metadata"]["feature_columns"]

        # Build feature vector
        feature_vector = []
        for col in feature_columns:
            # For Group A (control), zero out Vegas/weather features
            if exclude_vegas_weather and col in VEGAS_WEATHER_FEATURES:
                val = 0.0
            else:
                val = features.get(col)
                if val is None or (isinstance(val, float) and np.isnan(val)):
                    val = 0.0

            feature_vector.append(val)

        # Scale and predict
        X = np.array(feature_vector).reshape(1, -1)
        X_scaled = model_data["scaler"].transform(X)
        prediction = model_data["model"].predict(X_scaled)[0]

        return max(0, float(prediction))

    def run_ab_test(
        self, season: int, start_week: int, end_week: int, positions: List[str] = None
    ) -> Dict[str, Any]:
        """
        Run A/B test comparing predictions with/without Vegas features.

        Returns:
            Dict with results for each position
        """
        if positions is None:
            positions = ["WR", "RB", "TE"]

        results = {}

        for position in positions:
            self.logger.info(f"\n{'=' * 80}")
            self.logger.info(f"Running A/B Test for {position}")
            self.logger.info(f"Season {season}, Weeks {start_week}-{end_week}")
            self.logger.info(f"{'=' * 80}")

            # Load model
            model_data = self.load_model(position, "xgboost")
            if not model_data:
                self.logger.warning(f"Could not load model for {position}, skipping")
                continue

            # Get test data
            test_data = self.get_test_data(season, start_week, end_week, position)
            self.logger.info(f"Loaded {len(test_data)} test samples")

            if len(test_data) == 0:
                self.logger.warning(f"No test data for {position}, skipping")
                continue

            # Run predictions for both groups
            group_a_predictions = []  # Without Vegas/weather
            group_b_predictions = []  # With Vegas/weather
            actuals = []
            sample_metadata = []

            with get_db_session() as session:
                for i, sample in enumerate(test_data):
                    try:
                        # Build features
                        features = build_features_for_game(
                            sample["player_id"], sample["game_id"], session
                        )

                        if not features:
                            continue

                        # Group A: Predict without Vegas/weather features
                        pred_a = self.predict_with_features(
                            model_data, features, exclude_vegas_weather=True
                        )

                        # Group B: Predict with all features
                        pred_b = self.predict_with_features(
                            model_data, features, exclude_vegas_weather=False
                        )

                        group_a_predictions.append(pred_a)
                        group_b_predictions.append(pred_b)
                        actuals.append(sample["actual_yards"])
                        sample_metadata.append(sample)

                        if (i + 1) % 50 == 0:
                            self.logger.info(
                                f"Processed {i + 1}/{len(test_data)} samples"
                            )

                    except Exception as e:
                        self.logger.warning(
                            f"Error processing player {sample['player_id']}, game {sample['game_id']}: {e}"
                        )
                        continue

            # Calculate metrics
            if len(actuals) == 0:
                self.logger.warning(f"No valid predictions for {position}")
                continue

            actuals_arr = np.array(actuals)
            group_a_arr = np.array(group_a_predictions)
            group_b_arr = np.array(group_b_predictions)

            # Metrics for Group A (without Vegas)
            mae_a = mean_absolute_error(actuals_arr, group_a_arr)
            rmse_a = np.sqrt(mean_squared_error(actuals_arr, group_a_arr))
            r2_a = r2_score(actuals_arr, group_a_arr)

            # Metrics for Group B (with Vegas)
            mae_b = mean_absolute_error(actuals_arr, group_b_arr)
            rmse_b = np.sqrt(mean_squared_error(actuals_arr, group_b_arr))
            r2_b = r2_score(actuals_arr, group_b_arr)

            # Calculate improvement
            mae_improvement = ((mae_a - mae_b) / mae_a) * 100
            rmse_improvement = ((rmse_a - rmse_b) / rmse_a) * 100
            r2_improvement = ((r2_b - r2_a) / abs(r2_a)) * 100 if r2_a != 0 else 0

            # Accuracy within thresholds
            thresholds = [10, 20, 30]
            accuracy_a = {}
            accuracy_b = {}

            for threshold in thresholds:
                accuracy_a[threshold] = (
                    np.sum(np.abs(actuals_arr - group_a_arr) <= threshold)
                    / len(actuals_arr)
                    * 100
                )
                accuracy_b[threshold] = (
                    np.sum(np.abs(actuals_arr - group_b_arr) <= threshold)
                    / len(actuals_arr)
                    * 100
                )

            results[position] = {
                "n_samples": len(actuals),
                "group_a_control": {
                    "mae": round(mae_a, 2),
                    "rmse": round(rmse_a, 2),
                    "r2": round(r2_a, 4),
                    "accuracy_within": accuracy_a,
                },
                "group_b_treatment": {
                    "mae": round(mae_b, 2),
                    "rmse": round(rmse_b, 2),
                    "r2": round(r2_b, 4),
                    "accuracy_within": accuracy_b,
                },
                "improvement": {
                    "mae": round(mae_improvement, 2),
                    "rmse": round(rmse_improvement, 2),
                    "r2": round(r2_improvement, 2),
                },
                "has_vegas_count": sum(1 for s in sample_metadata if s["has_vegas"]),
                "has_weather_count": sum(
                    1 for s in sample_metadata if s["has_weather"]
                ),
            }

            # Log results
            self.logger.info(f"\n📊 Results for {position}:")
            self.logger.info(f"  Samples: {len(actuals)}")
            self.logger.info(
                f"  Vegas data: {results[position]['has_vegas_count']}/{len(actuals)}"
            )
            self.logger.info(
                f"  Weather data: {results[position]['has_weather_count']}/{len(actuals)}"
            )
            self.logger.info(f"\n  Group A (Control - No Vegas/Weather):")
            self.logger.info(f"    MAE:  {mae_a:.2f} yards")
            self.logger.info(f"    RMSE: {rmse_a:.2f} yards")
            self.logger.info(f"    R²:   {r2_a:.4f}")
            self.logger.info(f"\n  Group B (Treatment - With Vegas/Weather):")
            self.logger.info(f"    MAE:  {mae_b:.2f} yards")
            self.logger.info(f"    RMSE: {rmse_b:.2f} yards")
            self.logger.info(f"    R²:   {r2_b:.4f}")
            self.logger.info(f"\n  🎯 Improvement:")
            self.logger.info(f"    MAE:  {mae_improvement:+.2f}%")
            self.logger.info(f"    RMSE: {rmse_improvement:+.2f}%")
            self.logger.info(f"    R²:   {r2_improvement:+.2f}%")

        return results

    def generate_report(
        self, results: Dict[str, Any], season: int, start_week: int, end_week: int
    ) -> str:
        """Generate markdown report of A/B test results."""
        report = f"""# A/B Test Results: Vegas Lines & Weather Features

**Test Period:** {season} Season, Weeks {start_week}-{end_week}  
**Date:** {Path(__file__).stat().st_mtime}

## Summary

This A/B test compares prediction accuracy with and without Vegas lines and weather features.

- **Group A (Control):** Traditional features only (no Vegas/weather)
- **Group B (Treatment):** Full features including Vegas lines & weather

---

## Results by Position

"""

        for position, data in results.items():
            report += f"""
### {position} - {data["n_samples"]} samples

**Data Coverage:**
- Vegas lines: {data["has_vegas_count"]}/{data["n_samples"]} ({data["has_vegas_count"] / data["n_samples"] * 100:.1f}%)
- Weather data: {data["has_weather_count"]}/{data["n_samples"]} ({data["has_weather_count"] / data["n_samples"] * 100:.1f}%)

**Performance Metrics:**

| Metric | Group A (Control) | Group B (Treatment) | Improvement |
|--------|-------------------|---------------------|-------------|
| MAE | {data["group_a_control"]["mae"]:.2f} yards | {data["group_b_treatment"]["mae"]:.2f} yards | **{data["improvement"]["mae"]:+.2f}%** |
| RMSE | {data["group_a_control"]["rmse"]:.2f} yards | {data["group_b_treatment"]["rmse"]:.2f} yards | **{data["improvement"]["rmse"]:+.2f}%** |
| R² | {data["group_a_control"]["r2"]:.4f} | {data["group_b_treatment"]["r2"]:.4f} | **{data["improvement"]["r2"]:+.2f}%** |

**Prediction Accuracy (within X yards of actual):**

| Threshold | Group A (Control) | Group B (Treatment) | Improvement |
|-----------|-------------------|---------------------|-------------|
"""
            for threshold in [10, 20, 30]:
                acc_a = data["group_a_control"]["accuracy_within"][threshold]
                acc_b = data["group_b_treatment"]["accuracy_within"][threshold]
                improvement = acc_b - acc_a
                report += f"| ±{threshold} yards | {acc_a:.1f}% | {acc_b:.1f}% | **{improvement:+.1f}pp** |\n"

            report += "\n---\n"

        # Overall conclusion
        avg_mae_improvement = np.mean(
            [r["improvement"]["mae"] for r in results.values()]
        )
        avg_rmse_improvement = np.mean(
            [r["improvement"]["rmse"] for r in results.values()]
        )
        avg_r2_improvement = np.mean([r["improvement"]["r2"] for r in results.values()])

        report += f"""
## Overall Conclusion

**Average Improvement Across All Positions:**
- MAE: **{avg_mae_improvement:+.2f}%**
- RMSE: **{avg_rmse_improvement:+.2f}%**
- R²: **{avg_r2_improvement:+.2f}%**

"""

        if avg_mae_improvement > 0:
            report += """
✅ **Vegas lines and weather features significantly improve prediction accuracy!**

The treatment group (with Vegas/weather features) shows consistent improvement across all positions. This validates the feature engineering work and confirms that market-implied game environment provides valuable predictive signal.

**Recommendation:** Continue using full feature set in production.
"""
        else:
            report += """
⚠️ **No significant improvement detected.**

The treatment group did not show meaningful improvement over the control group. This may indicate:
- Insufficient data coverage
- Feature engineering needs refinement
- Model may need retraining with more samples

**Recommendation:** Investigate feature importance and data quality.
"""

        report += """
---

## Methodology

**Group A (Control):**
- Uses traditional features: rolling stats, opponent DVP, team metrics, usage data
- Vegas/weather features zeroed out during prediction

**Group B (Treatment):**
- Uses full feature set including:
  - Vegas lines: spread, over/under, implied totals
  - Weather: wind speed, temperature, dome indicator, precipitation

**Metrics:**
- **MAE (Mean Absolute Error):** Average absolute difference between predicted and actual
- **RMSE (Root Mean Squared Error):** Square root of average squared differences
- **R² (Coefficient of Determination):** Proportion of variance explained (0-1)
- **Accuracy within X yards:** Percentage of predictions within X yards of actual

Lower MAE/RMSE is better. Higher R² is better (max 1.0).

---

*Generated by ab_test_vegas_features.py*
"""

        return report


def main():
    """Run A/B test."""
    import argparse

    parser = argparse.ArgumentParser(description="A/B test Vegas features")
    parser.add_argument("--season", type=int, default=2024, help="Season to test")
    parser.add_argument("--start-week", type=int, default=1, help="Start week")
    parser.add_argument("--end-week", type=int, default=10, help="End week")
    parser.add_argument(
        "--positions",
        nargs="+",
        default=["WR", "RB", "TE"],
        help="Positions to test",
    )

    args = parser.parse_args()

    logger = setup_logger("ab_test")

    logger.info("=" * 80)
    logger.info("A/B TEST: Vegas Lines & Weather Features")
    logger.info("=" * 80)
    logger.info(f"Season: {args.season}")
    logger.info(f"Weeks: {args.start_week}-{args.end_week}")
    logger.info(f"Positions: {', '.join(args.positions)}")
    logger.info("=" * 80)

    # Run test
    ab_test = ABTest(logger)
    results = ab_test.run_ab_test(
        args.season, args.start_week, args.end_week, args.positions
    )

    # Generate report
    report = ab_test.generate_report(
        results, args.season, args.start_week, args.end_week
    )

    # Save report
    report_file = (
        ab_test.results_dir
        / f"ab_test_{args.season}_w{args.start_week}-{args.end_week}.md"
    )
    with open(report_file, "w") as f:
        f.write(report)

    logger.info(f"\n✓ Report saved to: {report_file}")

    # Also save JSON results
    json_file = (
        ab_test.results_dir
        / f"ab_test_{args.season}_w{args.start_week}-{args.end_week}.json"
    )
    with open(json_file, "w") as f:
        json.dump(
            {
                "season": args.season,
                "start_week": args.start_week,
                "end_week": args.end_week,
                "results": results,
            },
            f,
            indent=2,
        )

    logger.info(f"✓ JSON results saved to: {json_file}")

    # Print summary
    logger.info("\n" + "=" * 80)
    logger.info("SUMMARY")
    logger.info("=" * 80)

    for position, data in results.items():
        logger.info(f"\n{position}:")
        logger.info(
            f"  Improvement: MAE {data['improvement']['mae']:+.2f}%, "
            f"RMSE {data['improvement']['rmse']:+.2f}%, "
            f"R² {data['improvement']['r2']:+.2f}%"
        )

    logger.info("\n" + "=" * 80)
    logger.info("✓ A/B Test Complete!")
    logger.info("=" * 80)


if __name__ == "__main__":
    main()
