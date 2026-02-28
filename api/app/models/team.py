"""Team model."""

from sqlalchemy import Column, Integer, String

from app.db.session import Base
from app.models.base import TimestampMixin


class Team(Base, TimestampMixin):
    """Team model representing NFL teams."""

    __tablename__ = "teams"
    __table_args__ = {"extend_existing": True}

    team_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    abbr = Column(String(10), nullable=False, unique=True, index=True)
    conference = Column(String(10))  # AFC or NFC
    division = Column(String(20))  # North, South, East, West

    def __repr__(self) -> str:
        return f"<Team {self.abbr}: {self.name}>"
