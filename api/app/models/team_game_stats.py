"""Team game statistics model."""
from sqlalchemy import Column, Integer, Float, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.db.session import Base
from app.models.base import TimestampMixin


class TeamGameStats(Base, TimestampMixin):
    """Team game statistics model."""

    __tablename__ = "team_game_stats"

    id = Column(Integer, primary_key=True, index=True)
    game_id = Column(Integer, ForeignKey("games.game_id", ondelete="CASCADE"), nullable=False, index=True)
    team_id = Column(Integer, ForeignKey("teams.team_id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Game statistics
    points = Column(Integer)
    plays = Column(Integer)
    pass_attempts = Column(Integer)
    rush_attempts = Column(Integer)
    yards = Column(Integer)
    turnovers = Column(Integer)
    pace = Column(Float)  # Plays per minute
    pass_rate = Column(Float)  # Pass attempts / total plays
    red_zone_trips = Column(Integer)
    red_zone_conversions = Column(Integer)
    third_down_attempts = Column(Integer)
    third_down_conversions = Column(Integer)
    fourth_down_attempts = Column(Integer)
    fourth_down_conversions = Column(Integer)
    time_of_possession = Column(Integer)  # Seconds
    penalties = Column(Integer)
    penalty_yards = Column(Integer)
    sacks_allowed = Column(Integer)
    fumbles = Column(Integer)
    interceptions_thrown = Column(Integer)

    # Relationships
    game = relationship("Game", backref="team_stats")
    team = relationship("Team", backref="game_stats")

    __table_args__ = (
        Index("ix_team_game_stats_game_team", "game_id", "team_id", unique=True),
    )

    def __repr__(self) -> str:
        return f"<TeamGameStats game_id={self.game_id}, team_id={self.team_id}>"

