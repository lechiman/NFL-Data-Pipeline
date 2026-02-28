"""Ingestion log model for tracking ETL jobs."""

from sqlalchemy import Column, DateTime, Integer, String, Text

from app.db.session import Base


class IngestionLog(Base):
    """Ingestion log model for tracking data ingestion jobs."""

    __tablename__ = "ingestion_log"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    source = Column(
        String(100), nullable=False, index=True
    )  # Source of data (e.g., 'nfl_api', 'espn')
    run_started_at = Column(DateTime, nullable=False, index=True)
    run_ended_at = Column(DateTime)
    items = Column(Integer)  # Number of items processed
    status = Column(String(20), nullable=False, index=True)  # success, failed, running
    notes = Column(Text)  # Any additional notes or error messages

    def __repr__(self) -> str:
        return f"<IngestionLog {self.source} - {self.status}>"
