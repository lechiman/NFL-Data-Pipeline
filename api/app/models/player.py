"""Player model."""

from sqlalchemy import Column, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db.session import Base
from app.models.base import TimestampMixin


class Player(Base, TimestampMixin):
    """Player model representing NFL players."""

    __tablename__ = "players"
    __table_args__ = {"extend_existing": True}

    player_id = Column(Integer, primary_key=True, index=True)
    team_id = Column(
        Integer, ForeignKey("teams.team_id", ondelete="SET NULL"), nullable=True, index=True
    )
    position = Column(String(10), nullable=False, index=True)  # QB, RB, WR, TE, etc.
    name = Column(String(100), nullable=False, index=True)
    age = Column(Integer)
    height = Column(Integer)  # Height in inches
    weight = Column(Integer)  # Weight in pounds
    rookie_year = Column(Integer)
    status = Column(String(20))  # Active, Injured, Retired, etc.

    # Relationships
    team = relationship("Team", backref="players")

    def __repr__(self) -> str:
        return f"<Player {self.name} ({self.position})>"
