"""Train Ridge and XGBoost models for player projections."""
import sys
from pathlib import Path
import pickle
import json
from datetime import datetime
from typing import Dict, List, Tuple, Any
import pandas as pd
import numpy as np

# Add API path
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import xgboost as xgb

from app.config import settings
from feature_engineering import build_training_dataset


# Feature columns by position
FEATURE_COLUMNS = {
    "WR": [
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
    ],
    "RB": [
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
    ],
    "TE": [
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
    ],
    "QB": [
        "is_home",
        "rolling_3_rec_yards_mean",  # passing yards
        "rolling_3_rec_td_mean",     # passing TDs
        "rolling_3_rush_yards_mean",
        "rolling_5_rec_yards_mean",
        "rolling_5_fantasy_mean",
        "opponent_dvp_yards",
        "team_pace",
        "team_pass_rate",
        "opp_team_pace",
        "implied_plays",
    ]
}


class BaselineModel:
    """Baseline prediction model (Ridge or XGBoost)."""
    
    def __init__(
        self,
        position: str,
        model_type: str = "ridge",
        target: str = "yards"
    ):
        """
        Initialize model.
        
        Args:
            position: Position (QB, RB, WR, TE)
            model_type: 'ridge' or 'xgboost'
            target: 'yards' or 'fantasy'
        """
        self.position = position
        self.model_type = model_type
        self.target = target
        self.model = None
        self.scaler = StandardScaler()
        self.feature_columns = FEATURE_COLUMNS.get(position, [])
        self.metadata = {
            "position": position,
            "model_type": model_type,
            "target": target,
            "trained_at": None,
            "train_mae": None,
            "train_rmse": None,
            "train_r2": None,
            "feature_columns": self.feature_columns,
        }
    
    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Prepare features for training/prediction."""
        # Select features
        X = df[self.feature_columns].copy()
        
        # Fill missing values
        for col in X.columns:
            if X[col].dtype in [np.float64, np.int64]:
                X[col] = X[col].fillna(X[col].median())
            else:
                X[col] = X[col].fillna(0)
        
        return X
    
    def train(self, df: pd.DataFrame):
        """
        Train model.
        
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
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train model
        if self.model_type == "ridge":
            self.model = Ridge(alpha=1.0)
            self.model.fit(X_scaled, y)
        elif self.model_type == "xgboost":
            self.model = xgb.XGBRegressor(
                n_estimators=100,
                max_depth=4,
                learning_rate=0.1,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
                objective='reg:squarederror'
            )
            self.model.fit(X_scaled, y)
        else:
            raise ValueError(f"Unknown model type: {self.model_type}")
        
        # Compute training metrics
        y_pred = self.model.predict(X_scaled)
        self.metadata["train_mae"] = float(mean_absolute_error(y, y_pred))
        self.metadata["train_rmse"] = float(np.sqrt(mean_squared_error(y, y_pred)))
        self.metadata["train_r2"] = float(r2_score(y, y_pred))
        self.metadata["trained_at"] = datetime.now().isoformat()
        self.metadata["n_train_samples"] = len(X)
        
        print(f"✓ Trained {self.model_type} model for {self.position} ({self.target})")
        print(f"  - Train MAE: {self.metadata['train_mae']:.2f}")
        print(f"  - Train RMSE: {self.metadata['train_rmse']:.2f}")
        print(f"  - Train R²: {self.metadata['train_r2']:.3f}")
        print(f"  - Samples: {self.metadata['n_train_samples']}")
    
    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """Make predictions."""
        if self.model is None:
            raise ValueError("Model not trained")
        
        X = self.prepare_features(df)
        X_scaled = self.scaler.transform(X)
        
        predictions = self.model.predict(X_scaled)
        
        # Clip negative predictions
        predictions = np.maximum(predictions, 0)
        
        return predictions
    
    def save(self, output_dir: Path):
        """Save model to disk."""
        output_dir.mkdir(parents=True, exist_ok=True)
        
        model_id = f"{self.position}_{self.target}_{self.model_type}"
        
        # Save model
        model_path = output_dir / f"{model_id}_model.pkl"
        with open(model_path, 'wb') as f:
            pickle.dump(self.model, f)
        
        # Save scaler
        scaler_path = output_dir / f"{model_id}_scaler.pkl"
        with open(scaler_path, 'wb') as f:
            pickle.dump(self.scaler, f)
        
        # Save metadata
        meta_path = output_dir / f"{model_id}_metadata.json"
        with open(meta_path, 'w') as f:
            json.dump(self.metadata, f, indent=2)
        
        print(f"✓ Saved model to {model_path}")
    
    @classmethod
    def load(cls, model_id: str, model_dir: Path) -> "BaselineModel":
        """Load model from disk."""
        # Load metadata
        meta_path = model_dir / f"{model_id}_metadata.json"
        with open(meta_path, 'r') as f:
            metadata = json.load(f)
        
        # Create instance
        instance = cls(
            position=metadata["position"],
            model_type=metadata["model_type"],
            target=metadata["target"]
        )
        instance.metadata = metadata
        instance.feature_columns = metadata["feature_columns"]
        
        # Load model
        model_path = model_dir / f"{model_id}_model.pkl"
        with open(model_path, 'rb') as f:
            instance.model = pickle.load(f)
        
        # Load scaler
        scaler_path = model_dir / f"{model_id}_scaler.pkl"
        with open(scaler_path, 'rb') as f:
            instance.scaler = pickle.load(f)
        
        return instance


def train_all_models(
    season: int = 2024,
    min_week: int = 4,
    max_week: int = 17,
    output_dir: str = "models"
):
    """
    Train all models for all positions.
    
    Args:
        season: Season year
        min_week: Minimum week (need 3-5 games before)
        max_week: Maximum week
        output_dir: Output directory for models
    """
    engine = create_engine(settings.DATABASE_URL)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    
    output_path = Path(__file__).parent / output_dir
    output_path.mkdir(exist_ok=True)
    
    positions = ["WR", "RB", "TE", "QB"]
    model_types = ["ridge", "xgboost"]
    
    print(f"\n{'='*60}")
    print(f"Training Baseline Models")
    print(f"Season: {season}, Weeks: {min_week}-{max_week}")
    print(f"{'='*60}\n")
    
    for position in positions:
        print(f"\n--- {position} ---")
        
        # Build training dataset
        print(f"Building training dataset...")
        df = build_training_dataset(
            season=season,
            min_week=min_week,
            max_week=max_week,
            position=position,
            session=session
        )
        
        if len(df) < 10:
            print(f"⚠️  Insufficient data for {position} (only {len(df)} samples)")
            continue
        
        print(f"✓ Built dataset with {len(df)} samples")
        
        # Train both Ridge and XGBoost for yards
        for model_type in model_types:
            model = BaselineModel(
                position=position,
                model_type=model_type,
                target="yards"
            )
            model.train(df)
            model.save(output_path)
    
    session.close()
    print(f"\n{'='*60}")
    print(f"✓ All models trained and saved to {output_path}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Train baseline prediction models")
    parser.add_argument("--season", type=int, default=2024, help="Season year")
    parser.add_argument("--min-week", type=int, default=4, help="Minimum week")
    parser.add_argument("--max-week", type=int, default=17, help="Maximum week")
    parser.add_argument("--output-dir", type=str, default="models", help="Output directory")
    
    args = parser.parse_args()
    
    train_all_models(
        season=args.season,
        min_week=args.min_week,
        max_week=args.max_week,
        output_dir=args.output_dir
    )

