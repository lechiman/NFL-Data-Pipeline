"""Train advanced models with hyperparameter tuning and ensemble methods."""

import json
import pickle
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

# Add API path
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

import xgboost as xgb
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, cross_val_score
from sklearn.preprocessing import RobustScaler, StandardScaler
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Try to import LightGBM
try:
    import lightgbm as lgb

    LIGHTGBM_AVAILABLE = True
except (ImportError, OSError) as e:
    LIGHTGBM_AVAILABLE = False
    print(f"Warning: LightGBM not available ({e}). Continuing with XGBoost only.")

from app.config import settings
from feature_engineering import build_training_dataset

# Extended feature columns including advanced features
ADVANCED_FEATURE_COLUMNS = {
    "WR": [
        # Base features
        "is_home",
        "rolling_3_targets_mean",
        "rolling_3_receptions_mean",
        "rolling_3_rec_yards_mean",
        "rolling_3_rec_td_mean",
        "rolling_5_targets_mean",
        "rolling_5_receptions_mean",
        "rolling_5_rec_yards_mean",
        "rolling_5_fantasy_mean",
        "opponent_dvp_yards",
        "opponent_dvp_fantasy",
        "team_pace",
        "team_pass_rate",
        "opp_team_pace",
        "implied_plays",
        "avg_target_share",
        "avg_snap_share",
        "avg_route_participation",
        # Vegas lines & game environment
        "spread",
        "over_under",
        "implied_total",
        "opponent_implied_total",
        "wind_speed",
        "temperature",
        "is_dome",
        "is_precipitation",
        # Advanced features
        "ewma_targets",
        "ewma_receptions",
        "ewma_rec_yards",
        "ewma_fantasy",
        "ewma_snap_share",
        "fantasy_std",
        "fantasy_cv",
        "targets_std",
        "rec_yards_std",
        "snap_share_std",
        "fantasy_momentum",
        "targets_momentum",
        "rec_yards_trend",
        "rest_days",
        "rest_days_squared",
        "home_away_fantasy_diff",
        "home_away_yards_diff",
        "avg_fantasy_vs_opp",
        "avg_yards_vs_opp",
        "recent_team_points_avg",
        "fantasy_ceiling_p90",
        "fantasy_floor_p10",
        "yards_ceiling_p90",
        "yards_floor_p10",
        "boom_rate",
        "bust_rate",
    ],
    "RB": [
        # Base features
        "is_home",
        "rolling_3_carries_mean",
        "rolling_3_rush_yards_mean",
        "rolling_3_rush_td_mean",
        "rolling_3_targets_mean",
        "rolling_3_receptions_mean",
        "rolling_5_carries_mean",
        "rolling_5_rush_yards_mean",
        "rolling_5_fantasy_mean",
        "opponent_dvp_yards",
        "opponent_dvp_fantasy",
        "team_pace",
        "team_pass_rate",
        "opp_team_pace",
        "implied_plays",
        "avg_snap_share",
        # Vegas lines & game environment
        "spread",
        "over_under",
        "implied_total",
        "opponent_implied_total",
        "wind_speed",
        "temperature",
        "is_dome",
        "is_precipitation",
        # Advanced features
        "ewma_carries",
        "ewma_rush_yards",
        "ewma_fantasy",
        "ewma_snap_share",
        "fantasy_std",
        "fantasy_cv",
        "rush_yards_std",
        "snap_share_std",
        "fantasy_momentum",
        "rush_yards_trend",
        "rest_days",
        "rest_days_squared",
        "home_away_fantasy_diff",
        "home_away_yards_diff",
        "avg_fantasy_vs_opp",
        "avg_yards_vs_opp",
        "recent_team_points_avg",
        "fantasy_ceiling_p90",
        "fantasy_floor_p10",
        "yards_ceiling_p90",
        "yards_floor_p10",
        "boom_rate",
        "bust_rate",
    ],
    "TE": [
        # Base features
        "is_home",
        "rolling_3_targets_mean",
        "rolling_3_receptions_mean",
        "rolling_3_rec_yards_mean",
        "rolling_5_targets_mean",
        "rolling_5_receptions_mean",
        "rolling_5_rec_yards_mean",
        "rolling_5_fantasy_mean",
        "opponent_dvp_yards",
        "opponent_dvp_fantasy",
        "team_pace",
        "team_pass_rate",
        "opp_team_pace",
        "implied_plays",
        "avg_target_share",
        "avg_route_participation",
        # Vegas lines & game environment
        "spread",
        "over_under",
        "implied_total",
        "opponent_implied_total",
        "wind_speed",
        "temperature",
        "is_dome",
        "is_precipitation",
        # Advanced features
        "ewma_targets",
        "ewma_receptions",
        "ewma_rec_yards",
        "ewma_fantasy",
        "fantasy_std",
        "fantasy_cv",
        "targets_std",
        "rec_yards_std",
        "fantasy_momentum",
        "targets_momentum",
        "rec_yards_trend",
        "rest_days",
        "rest_days_squared",
        "home_away_fantasy_diff",
        "home_away_yards_diff",
        "avg_fantasy_vs_opp",
        "avg_yards_vs_opp",
        "recent_team_points_avg",
        "fantasy_ceiling_p90",
        "fantasy_floor_p10",
        "yards_ceiling_p90",
        "yards_floor_p10",
        "boom_rate",
        "bust_rate",
    ],
    "QB": [
        # Base features
        "is_home",
        "rolling_3_rec_yards_mean",  # passing yards
        "rolling_3_rec_td_mean",  # passing TDs
        "rolling_3_rush_yards_mean",
        "rolling_5_rec_yards_mean",
        "rolling_5_fantasy_mean",
        "opponent_dvp_yards",
        "team_pace",
        "team_pass_rate",
        "opp_team_pace",
        "implied_plays",
        # Vegas lines & game environment
        "spread",
        "over_under",
        "implied_total",
        "opponent_implied_total",
        "wind_speed",
        "temperature",
        "is_dome",
        "is_precipitation",
        # Advanced features
        "ewma_pass_att",
        "ewma_pass_yards",
        "ewma_pass_td",
        "ewma_rush_yards",
        "ewma_fantasy",
        "fantasy_std",
        "fantasy_cv",
        "pass_yards_std",
        "rush_yards_std",
        "fantasy_momentum",
        "rush_yards_trend",
        "rest_days",
        "rest_days_squared",
        "home_away_fantasy_diff",
        "home_away_yards_diff",
        "avg_fantasy_vs_opp",
        "avg_yards_vs_opp",
        "recent_team_points_avg",
        "fantasy_ceiling_p90",
        "fantasy_floor_p10",
        "yards_ceiling_p90",
        "yards_floor_p10",
        "boom_rate",
        "bust_rate",
    ],
}


class AdvancedModel:
    """Advanced prediction model with hyperparameter tuning."""

    def __init__(
        self,
        position: str,
        model_type: str = "xgboost",
        target: str = "yards",
        tune_hyperparameters: bool = False,
    ):
        """
        Initialize model.

        Args:
            position: Position (QB, RB, WR, TE)
            model_type: 'ridge', 'xgboost', 'lightgbm', or 'ensemble'
            target: 'yards' or 'fantasy'
            tune_hyperparameters: Whether to perform grid search
        """
        self.position = position
        self.model_type = model_type
        self.target = target
        self.tune_hyperparameters = tune_hyperparameters
        self.model = None
        self.scaler = RobustScaler()  # More robust to outliers than StandardScaler
        self.feature_columns = self._get_feature_columns()
        self.metadata = {
            "position": position,
            "model_type": model_type,
            "target": target,
            "trained_at": None,
            "train_mae": None,
            "train_rmse": None,
            "train_r2": None,
            "cv_mae": None,
            "cv_rmse": None,
            "feature_columns": self.feature_columns,
            "hyperparameters": {},
        }

    def _get_feature_columns(self) -> List[str]:
        """Get feature columns, falling back to base features if advanced not available."""
        adv_features = ADVANCED_FEATURE_COLUMNS.get(self.position, [])

        # Only return features that are commonly available
        # Will filter for actual availability during prepare_features
        return adv_features

    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Prepare features for training/prediction."""
        # Select only columns that exist
        available_columns = [col for col in self.feature_columns if col in df.columns]

        if len(available_columns) == 0:
            raise ValueError(f"No feature columns available for {self.position}")

        X = df[available_columns].copy()

        # Update feature columns to only those available
        self.feature_columns = available_columns
        self.metadata["feature_columns"] = available_columns

        # Fill missing values
        for col in X.columns:
            if X[col].dtype in [np.float64, np.int64, np.float32, np.int32]:
                X[col] = X[col].fillna(X[col].median())
            else:
                X[col] = X[col].fillna(0)

        return X

    def train(self, df: pd.DataFrame):
        """
        Train model with optional hyperparameter tuning.

        Args:
            df: DataFrame with features and target
        """
        # Prepare features
        X = self.prepare_features(df)

        # Target variable
        if self.target == "yards":
            y = df["target_yards"]
        else:
            y = df["target_fantasy"]

        # Remove samples with missing targets
        mask = ~y.isna()
        X = X[mask]
        y = y[mask]

        if len(X) < 20:
            raise ValueError(f"Insufficient data: only {len(X)} samples")

        # Scale features
        X_scaled = self.scaler.fit_transform(X)

        # Train model based on type
        if self.model_type == "ridge":
            self.model = self._train_ridge(X_scaled, y)
        elif self.model_type == "xgboost":
            self.model = self._train_xgboost(X_scaled, y)
        elif self.model_type == "lightgbm" and LIGHTGBM_AVAILABLE:
            self.model = self._train_lightgbm(X_scaled, y)
        elif self.model_type == "ensemble":
            self.model = self._train_ensemble(X_scaled, y)
        else:
            raise ValueError(f"Unknown or unavailable model type: {self.model_type}")

        # Compute training metrics
        y_pred = self.predict_from_scaled(X_scaled)
        self.metadata["train_mae"] = float(mean_absolute_error(y, y_pred))
        self.metadata["train_rmse"] = float(np.sqrt(mean_squared_error(y, y_pred)))
        self.metadata["train_r2"] = float(r2_score(y, y_pred))
        self.metadata["trained_at"] = datetime.now().isoformat()
        self.metadata["n_train_samples"] = len(X)

        # Cross-validation metrics
        try:
            cv_scores_mae = -cross_val_score(
                self.model, X_scaled, y, cv=3, scoring="neg_mean_absolute_error"
            )
            cv_scores_rmse = np.sqrt(
                -cross_val_score(
                    self.model, X_scaled, y, cv=3, scoring="neg_mean_squared_error"
                )
            )
            self.metadata["cv_mae"] = float(cv_scores_mae.mean())
            self.metadata["cv_rmse"] = float(cv_scores_rmse.mean())
        except:
            pass

        print(f"✓ Trained {self.model_type} model for {self.position} ({self.target})")
        print(f"  - Features: {len(self.feature_columns)}")
        print(f"  - Train MAE: {self.metadata['train_mae']:.2f}")
        print(f"  - Train RMSE: {self.metadata['train_rmse']:.2f}")
        print(f"  - Train R²: {self.metadata['train_r2']:.3f}")
        if self.metadata.get("cv_mae"):
            print(f"  - CV MAE: {self.metadata['cv_mae']:.2f}")
        print(f"  - Samples: {self.metadata['n_train_samples']}")

    def _train_ridge(self, X_scaled: np.ndarray, y: np.ndarray):
        """Train Ridge regression with optional tuning."""
        if self.tune_hyperparameters:
            param_grid = {"alpha": [0.1, 0.5, 1.0, 2.0, 5.0, 10.0]}
            model = GridSearchCV(
                Ridge(), param_grid, cv=3, scoring="neg_mean_absolute_error", n_jobs=-1
            )
            model.fit(X_scaled, y)
            self.metadata["hyperparameters"] = model.best_params_
            return model.best_estimator_
        else:
            model = Ridge(alpha=1.0)
            model.fit(X_scaled, y)
            self.metadata["hyperparameters"] = {"alpha": 1.0}
            return model

    def _train_xgboost(self, X_scaled: np.ndarray, y: np.ndarray):
        """Train XGBoost with optional tuning."""
        if self.tune_hyperparameters:
            param_grid = {
                "n_estimators": [100, 200],
                "max_depth": [3, 4, 5],
                "learning_rate": [0.05, 0.1, 0.15],
                "subsample": [0.8, 0.9],
                "colsample_bytree": [0.8, 0.9],
            }
            model = GridSearchCV(
                xgb.XGBRegressor(random_state=42, objective="reg:squarederror"),
                param_grid,
                cv=3,
                scoring="neg_mean_absolute_error",
                n_jobs=-1,
                verbose=1,
            )
            model.fit(X_scaled, y)
            self.metadata["hyperparameters"] = model.best_params_
            return model.best_estimator_
        else:
            params = {
                "n_estimators": 150,
                "max_depth": 4,
                "learning_rate": 0.1,
                "subsample": 0.85,
                "colsample_bytree": 0.85,
                "random_state": 42,
                "objective": "reg:squarederror",
            }
            model = xgb.XGBRegressor(**params)
            model.fit(X_scaled, y)
            self.metadata["hyperparameters"] = params
            return model

    def _train_lightgbm(self, X_scaled: np.ndarray, y: np.ndarray):
        """Train LightGBM with optional tuning."""
        if self.tune_hyperparameters:
            param_grid = {
                "n_estimators": [100, 200],
                "max_depth": [3, 4, 5],
                "learning_rate": [0.05, 0.1, 0.15],
                "num_leaves": [31, 50, 70],
                "subsample": [0.8, 0.9],
            }
            model = GridSearchCV(
                lgb.LGBMRegressor(random_state=42, verbose=-1),
                param_grid,
                cv=3,
                scoring="neg_mean_absolute_error",
                n_jobs=-1,
                verbose=1,
            )
            model.fit(X_scaled, y)
            self.metadata["hyperparameters"] = model.best_params_
            return model.best_estimator_
        else:
            params = {
                "n_estimators": 150,
                "max_depth": 4,
                "learning_rate": 0.1,
                "num_leaves": 50,
                "subsample": 0.85,
                "random_state": 42,
                "verbose": -1,
            }
            model = lgb.LGBMRegressor(**params)
            model.fit(X_scaled, y)
            self.metadata["hyperparameters"] = params
            return model

    def _train_ensemble(self, X_scaled: np.ndarray, y: np.ndarray):
        """Train ensemble of models."""
        # Train multiple models
        ridge = Ridge(alpha=1.0)
        xgb_model = xgb.XGBRegressor(
            n_estimators=150, max_depth=4, learning_rate=0.1, random_state=42
        )

        ridge.fit(X_scaled, y)
        xgb_model.fit(X_scaled, y)

        models = {"ridge": ridge, "xgboost": xgb_model}

        if LIGHTGBM_AVAILABLE:
            lgb_model = lgb.LGBMRegressor(
                n_estimators=150,
                max_depth=4,
                learning_rate=0.1,
                random_state=42,
                verbose=-1,
            )
            lgb_model.fit(X_scaled, y)
            models["lightgbm"] = lgb_model

        self.metadata["hyperparameters"] = {"models": list(models.keys())}
        return models

    def predict_from_scaled(self, X_scaled: np.ndarray) -> np.ndarray:
        """Make predictions from scaled features."""
        if self.model is None:
            raise ValueError("Model not trained")

        if self.model_type == "ensemble":
            # Average predictions from all models
            predictions = np.zeros(len(X_scaled))
            for model in self.model.values():
                predictions += model.predict(X_scaled)
            predictions /= len(self.model)
        else:
            predictions = self.model.predict(X_scaled)

        # Clip negative predictions
        predictions = np.maximum(predictions, 0)

        return predictions

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """Make predictions."""
        X = self.prepare_features(df)
        X_scaled = self.scaler.transform(X)
        return self.predict_from_scaled(X_scaled)

    def save(self, output_dir: Path):
        """Save model to disk."""
        output_dir.mkdir(parents=True, exist_ok=True)

        model_id = f"{self.position}_{self.target}_{self.model_type}"

        # Save model
        model_path = output_dir / f"{model_id}_model.pkl"
        with open(model_path, "wb") as f:
            pickle.dump(self.model, f)

        # Save scaler
        scaler_path = output_dir / f"{model_id}_scaler.pkl"
        with open(scaler_path, "wb") as f:
            pickle.dump(self.scaler, f)

        # Save metadata
        meta_path = output_dir / f"{model_id}_metadata.json"
        with open(meta_path, "w") as f:
            json.dump(self.metadata, f, indent=2)

        print(f"✓ Saved model to {model_path}")


def train_all_advanced_models(
    season: int = 2025,
    min_week: int = 6,
    max_week: int = 17,
    output_dir: str = "models",
    tune_hyperparameters: bool = False,
):
    """
    Train all advanced models for all positions.

    Args:
        season: Season year
        min_week: Minimum week (need 3-5 games before)
        max_week: Maximum week
        output_dir: Output directory for models
        tune_hyperparameters: Whether to tune hyperparameters (slower)
    """
    engine = create_engine(settings.DATABASE_URL)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    output_path = Path(__file__).parent / output_dir
    output_path.mkdir(exist_ok=True)

    positions = ["WR", "RB", "TE", "QB"]
    model_types = ["ridge", "xgboost"]

    if LIGHTGBM_AVAILABLE:
        model_types.append("lightgbm")

    # Add ensemble only if we have multiple models
    if len(model_types) > 1:
        model_types.append("ensemble")

    print(f"\n{'=' * 60}")
    print(f"Training Advanced Models")
    print(f"Season: {season}, Weeks: {min_week}-{max_week}")
    print(f"Hyperparameter Tuning: {tune_hyperparameters}")
    print(f"Model Types: {', '.join(model_types)}")
    print(f"{'=' * 60}\n")

    for position in positions:
        print(f"\n{'=' * 60}")
        print(f"POSITION: {position}")
        print(f"{'=' * 60}")

        # Build training dataset
        print(f"Building training dataset...")
        try:
            df = build_training_dataset(
                season=season,
                min_week=min_week,
                max_week=max_week,
                position=position,
                session=session,
            )
        except Exception as e:
            print(f"❌ Error building dataset for {position}: {e}")
            continue

        if len(df) < 30:
            print(f"⚠️  Insufficient data for {position} (only {len(df)} samples)")
            continue

        print(f"✓ Built dataset with {len(df)} samples")
        print(
            f"  Available features: {len([c for c in df.columns if c not in ['target_yards', 'target_fantasy']])}"
        )

        # Train all model types
        for model_type in model_types:
            print(f"\n--- Training {model_type.upper()} ---")
            try:
                model = AdvancedModel(
                    position=position,
                    model_type=model_type,
                    target="yards",
                    tune_hyperparameters=tune_hyperparameters,
                )
                model.train(df)
                model.save(output_path)
            except Exception as e:
                print(f"❌ Error training {model_type} for {position}: {e}")
                continue

    session.close()
    print(f"\n{'=' * 60}")
    print(f"✓ All models trained and saved to {output_path}")
    print(f"{'=' * 60}\n")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Train advanced prediction models")
    parser.add_argument("--season", type=int, default=2025, help="Season year")
    parser.add_argument("--min-week", type=int, default=6, help="Minimum week")
    parser.add_argument("--max-week", type=int, default=17, help="Maximum week")
    parser.add_argument(
        "--output-dir", type=str, default="models", help="Output directory"
    )
    parser.add_argument(
        "--tune", action="store_true", help="Enable hyperparameter tuning (slower)"
    )

    args = parser.parse_args()

    train_all_advanced_models(
        season=args.season,
        min_week=args.min_week,
        max_week=args.max_week,
        output_dir=args.output_dir,
        tune_hyperparameters=args.tune,
    )
