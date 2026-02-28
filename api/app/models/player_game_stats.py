"""Player game statistics model."""

from sqlalchemy import Column, Float, ForeignKey, Index, Integer
from sqlalchemy.orm import relationship

from app.db.session import Base
from app.models.base import TimestampMixin


class PlayerGameStats(Base, TimestampMixin):
    """Player game statistics model."""

    __tablename__ = "player_game_stats"

    id = Column(Integer, primary_key=True, index=True)
    game_id = Column(
        Integer, ForeignKey("games.game_id", ondelete="CASCADE"), nullable=False, index=True
    )
    player_id = Column(
        Integer, ForeignKey("players.player_id", ondelete="CASCADE"), nullable=False, index=True
    )
    team_id = Column(
        Integer, ForeignKey("teams.team_id", ondelete="CASCADE"), nullable=False, index=True
    )

    # General stats
    snap_share = Column(Float)  # Percentage of snaps played

    # Receiving stats
    routes = Column(Integer)
    targets = Column(Integer)
    receptions = Column(Integer)
    rec_yards = Column(Integer)
    rec_td = Column(Integer)
    rec_first_downs = Column(Integer)
    rec_fumbles = Column(Integer)
    yards_after_catch = Column(Integer)

    # Rushing stats
    carries = Column(Integer)
    rush_yards = Column(Integer)
    rush_td = Column(Integer)
    rush_first_downs = Column(Integer)
    rush_fumbles = Column(Integer)

    # Passing stats (for QBs)
    pass_att = Column(Integer)
    pass_cmp = Column(Integer)
    pass_yards = Column(Integer)
    pass_td = Column(Integer)
    ints = Column(Integer)
    sacks = Column(Integer)
    sack_yards = Column(Integer)
    air_yards = Column(Integer)
    yards_after_contact = Column(Integer)

    # Red zone stats
    red_zone_touches = Column(Integer)
    red_zone_targets = Column(Integer)
    red_zone_carries = Column(Integer)

    # Fantasy points (can be calculated)
    fantasy_points_ppr = Column(Float)
    fantasy_points_half_ppr = Column(Float)
    fantasy_points_standard = Column(Float)

    # Relationships
    game = relationship("Game", backref="player_stats")
    player = relationship("Player", backref="game_stats")
    team = relationship("Team", backref="player_game_stats")

    __table_args__ = (
        Index("ix_player_game_stats_player_game", "player_id", "game_id"),
        Index("ix_player_game_stats_game_player", "game_id", "player_id"),
        {"extend_existing": True},
    )

    def __repr__(self) -> str:
        return f"<PlayerGameStats player_id={self.player_id}, game_id={self.game_id}>"
