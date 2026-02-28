"""Features model for ML features."""
from sqlalchemy import Column, Integer, Float, ForeignKey, Index, JSON
from sqlalchemy.orm import relationship
from app.db.session import Base
from app.models.base import TimestampMixin


class FeaturesPlayerGame(Base, TimestampMixin):
    """Features for player-game combinations (rolling/window features)."""

    __tablename__ = "features_player_game"

    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, ForeignKey("players.player_id", ondelete="CASCADE"), nullable=False, index=True)
    game_id = Column(Integer, ForeignKey("games.game_id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Rolling averages (last N games)
    rolling_3_targets = Column(Float)
    rolling_3_receptions = Column(Float)
    rolling_3_rec_yards = Column(Float)
    rolling_3_rec_td = Column(Float)
    rolling_3_carries = Column(Float)
    rolling_3_rush_yards = Column(Float)
    rolling_3_rush_td = Column(Float)
    rolling_3_fantasy_ppr = Column(Float)
    
    rolling_5_targets = Column(Float)
    rolling_5_receptions = Column(Float)
    rolling_5_rec_yards = Column(Float)
    rolling_5_rec_td = Column(Float)
    rolling_5_carries = Column(Float)
    rolling_5_rush_yards = Column(Float)
    rolling_5_rush_td = Column(Float)
    rolling_5_fantasy_ppr = Column(Float)
    
    # Season averages
    season_avg_targets = Column(Float)
    season_avg_receptions = Column(Float)
    season_avg_rec_yards = Column(Float)
    season_avg_carries = Column(Float)
    season_avg_rush_yards = Column(Float)
    season_avg_fantasy_ppr = Column(Float)
    
    # Opponent strength
    opponent_def_rank = Column(Integer)
    opponent_def_pass_rank = Column(Integer)
    opponent_def_rush_rank = Column(Integer)
    
    # Situational
    home_game = Column(Integer)  # 0 or 1
    spread = Column(Float)  # Point spread
    over_under = Column(Float)  # Total points
    
    # Snap/usage trends
    rolling_3_snap_share = Column(Float)
    rolling_5_snap_share = Column(Float)
    season_avg_snap_share = Column(Float)
    
    # Additional features can be stored as JSON for flexibility
    additional_features = Column(JSON)

    # Relationships
    player = relationship("Player", backref="features")
    game = relationship("Game", backref="player_features")

    __table_args__ = (
        Index("ix_features_player_game_player_game", "player_id", "game_id", unique=True),
    )

    def __repr__(self) -> str:
        return f"<FeaturesPlayerGame player_id={self.player_id}, game_id={self.game_id}>"

