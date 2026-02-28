"""Analyze feature importance from trained models."""

import json
import pickle
import sys
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Add API path
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))


def analyze_xgboost_importance(model_path: Path):
    """Analyze feature importance from XGBoost model."""
    # Load model
    with open(model_path, "rb") as f:
        model_data = pickle.load(f)

    # Load metadata
    metadata_path = model_path.parent / model_path.name.replace(
        "_model.pkl", "_metadata.json"
    )
    with open(metadata_path, "r") as f:
        metadata = json.load(f)

    # Get feature names and importances
    feature_names = metadata.get("feature_columns", [])

    # XGBoost model (stored directly as XGBRegressor)
    xgb_model = model_data

    # Get feature importance using get_booster()
    booster = xgb_model.get_booster()
    importance_dict = booster.get_score(importance_type="weight")

    # Map feature indices to names
    feature_importance = []
    for feature_idx, score in importance_dict.items():
        # Extract index from feature name like 'f0', 'f1', etc.
        idx = int(feature_idx.replace("f", ""))
        if idx < len(feature_names):
            feature_importance.append(
                {"feature": feature_names[idx], "importance": score}
            )

    # Sort by importance
    feature_importance.sort(key=lambda x: x["importance"], reverse=True)

    return feature_importance, metadata


def categorize_features(features):
    """Categorize features into groups."""
    vegas_features = []
    weather_features = []
    traditional_features = []

    for feat in features:
        name = feat["feature"]
        if name in [
            "spread",
            "over_under",
            "implied_total",
            "opponent_implied_total",
            "moneyline",
        ]:
            vegas_features.append(feat)
        elif name in ["wind_speed", "temperature", "is_dome", "is_precipitation"]:
            weather_features.append(feat)
        else:
            traditional_features.append(feat)

    return vegas_features, weather_features, traditional_features


def main():
    """Analyze all models."""
    models_dir = Path(__file__).parent / "models"

    print("=" * 80)
    print("FEATURE IMPORTANCE ANALYSIS")
    print("=" * 80)
    print()

    # Analyze each position
    for position in ["WR", "RB", "TE"]:
        model_file = models_dir / f"{position}_yards_xgboost_model.pkl"

        if not model_file.exists():
            print(f"⚠️  Model not found: {model_file}")
            continue

        print(f"\n{'=' * 80}")
        print(f"POSITION: {position}")
        print("=" * 80)

        # Get feature importance
        importances, metadata = analyze_xgboost_importance(model_file)

        # Categorize
        vegas, weather, traditional = categorize_features(importances)

        # Calculate total importance by category
        total_importance = sum(f["importance"] for f in importances)
        vegas_pct = (
            sum(f["importance"] for f in vegas) / total_importance * 100
            if total_importance > 0
            else 0
        )
        weather_pct = (
            sum(f["importance"] for f in weather) / total_importance * 100
            if total_importance > 0
            else 0
        )
        traditional_pct = (
            sum(f["importance"] for f in traditional) / total_importance * 100
            if total_importance > 0
            else 0
        )

        print(f"\n📊 Feature Category Breakdown:")
        print(f"  Vegas Lines:      {vegas_pct:5.1f}% ({len(vegas)} features)")
        print(f"  Weather:          {weather_pct:5.1f}% ({len(weather)} features)")
        print(
            f"  Traditional:      {traditional_pct:5.1f}% ({len(traditional)} features)"
        )

        # Top Vegas features
        if vegas:
            print(f"\n🎲 Top Vegas Line Features:")
            for feat in vegas[:5]:
                pct = feat["importance"] / total_importance * 100
                print(f"  {feat['feature']:30s} {pct:5.1f}%")

        # Top Weather features
        if weather:
            print(f"\n🌤️  Top Weather Features:")
            for feat in weather[:5]:
                pct = feat["importance"] / total_importance * 100
                print(f"  {feat['feature']:30s} {pct:5.1f}%")

        # Top 10 overall
        print(f"\n⭐ Top 10 Most Important Features:")
        for i, feat in enumerate(importances[:10], 1):
            pct = feat["importance"] / total_importance * 100
            category = "🎲" if feat in vegas else ("🌤️" if feat in weather else "📈")
            print(f"  {i:2d}. {category} {feat['feature']:30s} {pct:5.1f}%")

        # Model performance
        print(f"\n📈 Model Performance:")
        print(f"  Training MAE:  {metadata.get('train_mae', 'N/A')}")
        print(f"  Training R²:   {metadata.get('train_r2', 'N/A')}")
        print(f"  CV MAE:        {metadata.get('cv_mae', 'N/A')}")

    print(f"\n{'=' * 80}")
    print("✓ Analysis Complete!")
    print("=" * 80)


if __name__ == "__main__":
    main()
