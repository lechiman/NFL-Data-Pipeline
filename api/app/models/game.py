"""Game model."""

from sqlalchemy import JSON, Boolean, Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db.session import Base
from app.models.base import TimestampMixin


class Game(Base, TimestampMixin):
    """Game model representing NFL games."""

    __tablename__ = "games"
    __table_args__ = {"extend_existing": True}

    game_id = Column(Integer, primary_key=True, index=True)
    season = Column(Integer, nullable=False, index=True)
    week = Column(Integer, nullable=False, index=True)
    kickoff_datetime = Column(DateTime, nullable=False, index=True)
    home_team_id = Column(
        Integer, ForeignKey("teams.team_id", ondelete="CASCADE"), nullable=False, index=True
    )
    away_team_id = Column(
        Integer, ForeignKey("teams.team_id", ondelete="CASCADE"), nullable=False, index=True
    )
    venue = Column(String(100))
    weather_json = Column(JSON)  # Store weather conditions as JSON (legacy)

    # Vegas lines and game environment data
    spread = Column(Float)  # Negative = home favored
    over_under = Column(Float)  # Total points line
    home_implied_total = Column(Float)  # Calculated implied team total
    away_implied_total = Column(Float)  # Calculated implied team total
    home_moneyline = Column(Integer)  # Moneyline odds for home team
    away_moneyline = Column(Integer)  # Moneyline odds for away team

    # Weather data
    wind_speed = Column(Integer)  # Wind speed in mph
    wind_direction = Column(String(10))  # Wind direction (N, NE, E, etc.)
    temperature = Column(Integer)  # Temperature in Fahrenheit
    precipitation = Column(String(50))  # Precipitation type (none, rain, snow, etc.)
    humidity = Column(Integer)  # Humidity percentage
    is_dome = Column(Boolean, default=False)  # Indoor dome stadium
    weather_description = Column(String(200))  # General weather description

    # Relationships
    home_team = relationship("Team", foreign_keys=[home_team_id], backref="home_games")
    away_team = relationship("Team", foreign_keys=[away_team_id], backref="away_games")

    def __repr__(self) -> str:
        return f"<Game {self.game_id}: Week {self.week}, Season {self.season}>"
