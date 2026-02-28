"""Projection accuracy tracking model."""

from sqlalchemy import Column, DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import relationship

from app.db.session import Base
from app.models.base import TimestampMixin


class ProjectionAccuracy(Base, TimestampMixin):
    """Track projection accuracy by comparing predictions to actual results."""

    __tablename__ = "projection_accuracy"

    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(String(50), nullable=False, index=True)  # e.g., "WR_yards_xgboost"
    player_id = Column(
        Integer, ForeignKey("players.player_id", ondelete="CASCADE"), nullable=False, index=True
    )
    game_id = Column(
        Integer, ForeignKey("games.game_id", ondelete="CASCADE"), nullable=False, index=True
    )
    position = Column(String(10), nullable=False, index=True)  # QB, RB, WR, TE

    # Prediction details
    target = Column(String(50), nullable=False)  # What was predicted (e.g., 'yards')
    predicted_value = Column(Float, nullable=False)
    actual_value = Column(Float, nullable=False)

    # Accuracy metrics
    error = Column(Float, nullable=False)  # actual - predicted
    abs_error = Column(Float, nullable=False)  # |error|
    squared_error = Column(Float, nullable=False)  # error^2
    percent_error = Column(Float)  # (error / actual) * 100 if actual != 0

    # Confidence interval metrics
    ci_lower = Column(Float)
    ci_upper = Column(Float)
    within_ci = Column(Integer)  # 1 if actual within CI, 0 otherwise

    # Week and season for aggregation
    week = Column(Integer, nullable=False, index=True)
    season = Column(Integer, nullable=False, index=True)
    game_date = Column(DateTime, nullable=False, index=True)

    # Model version for tracking improvements
    model_version = Column(String(50))

    # Relationships
    player = relationship("Player", backref="projection_accuracies")
    game = relationship("Game", backref="projection_accuracies")

    __table_args__ = (
        Index("ix_projection_accuracy_model_week", "model_id", "week", "season"),
        Index("ix_projection_accuracy_position_week", "position", "week", "season"),
        Index("ix_projection_accuracy_date", "game_date"),
    )

    def __repr__(self) -> str:
        return f"<ProjectionAccuracy model={self.model_id}, player={self.player_id}, game={self.game_id}, error={self.abs_error:.2f}>"
