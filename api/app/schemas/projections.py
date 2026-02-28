"""Projection schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class GameEnvironment(BaseModel):
    """Game environment data (Vegas lines & weather)."""

    # Vegas lines
    spread: Optional[float] = Field(None, description="Point spread (positive = underdog)")
    over_under: Optional[float] = Field(None, description="Total points line")
    implied_total: Optional[float] = Field(None, description="Team's implied total")
    opponent_implied_total: Optional[float] = Field(None, description="Opponent's implied total")

    # Weather
    temperature: Optional[int] = Field(None, description="Temperature in °F")
    wind_speed: Optional[int] = Field(None, description="Wind speed in mph")
    is_dome: Optional[bool] = Field(None, description="Indoor stadium (no weather impact)")
    precipitation: Optional[str] = Field(None, description="Precipitation type (none/rain/snow)")
    weather_description: Optional[str] = Field(None, description="Weather summary")


class PlayerProjection(BaseModel):
    """Individual player projection."""

    player_id: int
    player_name: str
    position: str
    team_abbr: str
    opponent_abbr: str
    is_home: bool

    # Projections
    projected_yards: float = Field(
        ..., description="Projected yards (receiving for WR/TE, rushing for RB, passing for QB)"
    )
    confidence_interval_lower: Optional[float] = Field(
        None, description="Lower bound of 80% confidence interval"
    )
    confidence_interval_upper: Optional[float] = Field(
        None, description="Upper bound of 80% confidence interval"
    )

    # Model info
    model_type: str = Field(..., description="Model used (ridge, xgboost, lightgbm, or ensemble)")
    model_version: str
    prediction_quality: Optional[str] = Field(
        None, description="Quality indicator: 'ml_model' or 'mock'"
    )

    # Context
    recent_form: Optional[Dict[str, float]] = Field(None, description="Recent performance stats")
    matchup_context: Optional[Dict[str, Any]] = Field(None, description="Matchup factors")
    game_environment: Optional[GameEnvironment] = Field(
        None, description="Vegas lines & weather data"
    )


class ProjectionsList(BaseModel):
    """List of projections."""

    projections: List[PlayerProjection]
    week: int
    season: int
    total: int
    filters: Dict[str, Any] = Field(default_factory=dict)
    disclaimer: str = Field(
        default="Projections are for educational purposes only. "
        "Not financial or betting advice. Past performance does not guarantee future results."
    )


class ProjectionExplanation(BaseModel):
    """Explanation of a projection."""

    player_id: int
    player_name: str
    projection: float
    model_type: str

    # Top drivers
    top_drivers: List[Dict[str, Any]] = Field(
        ..., description="Top 3 factors driving the projection"
    )

    # Context
    context: str = Field(..., description="Narrative explanation")
    disclaimer: str = Field(default="This explanation is educational only. Not betting advice.")


class ModelPerformance(BaseModel):
    """Model performance metrics."""

    model_id: str
    position: str
    model_type: str
    target: str

    # Training metrics
    train_mae: float
    train_rmse: float
    train_r2: float
    n_train_samples: int
    trained_at: str
    n_features: Optional[int] = None

    # Cross-validation metrics (if available)
    cv_mae: Optional[float] = None
    cv_rmse: Optional[float] = None

    # Backtest metrics (if available)
    test_mae: Optional[float] = None
    test_rmse: Optional[float] = None
    test_r2: Optional[float] = None
    n_test_samples: Optional[int] = None

    disclaimer: str = Field(
        default="Past performance does not guarantee future results. Models are continuously evaluated and updated."
    )


class ModelPerformanceList(BaseModel):
    """List of model performance metrics."""

    models: List[ModelPerformance]
    last_updated: str
    note: str = Field(
        default="All models are evaluated on hold-out test data. "
        "MAE = Mean Absolute Error (lower is better). "
        "RMSE = Root Mean Squared Error (lower is better). "
        "R² = Coefficient of determination (higher is better, max 1.0)."
    )
