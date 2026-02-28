"""Projections model for ML predictions."""
from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Index
from sqlalchemy.orm import relationship
from app.db.session import Base
from app.models.base import TimestampMixin


class ProjectionsPlayerGame(Base, TimestampMixin):
    """Projections for player-game combinations."""

    __tablename__ = "projections_player_game"

    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(String(50), nullable=False, index=True)  # Identifier for the model version
    player_id = Column(Integer, ForeignKey("players.player_id", ondelete="CASCADE"), nullable=False, index=True)
    game_id = Column(Integer, ForeignKey("games.game_id", ondelete="CASCADE"), nullable=False, index=True)
    
    target = Column(String(50), nullable=False)  # What is being predicted (e.g., 'fantasy_points', 'receptions')
    y_hat = Column(Float, nullable=False)  # The prediction
    p_over = Column(Float)  # Probability of going over a threshold
    confidence_interval_lower = Column(Float)  # Lower bound of confidence interval
    confidence_interval_upper = Column(Float)  # Upper bound of confidence interval
    
    version = Column(String(20), nullable=False)  # Model version
    created_at = Column(DateTime, nullable=False, index=True)

    # Relationships
    player = relationship("Player", backref="projections")
    game = relationship("Game", backref="player_projections")

    __table_args__ = (
        Index("ix_projections_player_game_model", "player_id", "game_id", "model_id"),
        Index("ix_projections_game_created", "game_id", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<ProjectionsPlayerGame player_id={self.player_id}, game_id={self.game_id}, target={self.target}>"

