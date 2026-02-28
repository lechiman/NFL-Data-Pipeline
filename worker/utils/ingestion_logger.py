"""Ingestion logging - tracks ETL jobs in the database."""
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

# Add API path for models
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy.orm import Session
from app.models.ingestion_log import IngestionLog


class IngestionLogger:
    """Logs ETL job runs to the ingestion_log table."""
    
    def __init__(self, session: Session, source: str):
        self.session = session
        self.source = source
        self.log_entry: Optional[IngestionLog] = None
    
    def start(self, notes: str = None) -> IngestionLog:
        """Start logging a new ETL run."""
        self.log_entry = IngestionLog(
            source=self.source,
            run_started_at=datetime.utcnow(),
            status="running",
            notes=notes,
        )
        self.session.add(self.log_entry)
        self.session.commit()
        return self.log_entry
    
    def update(self, items: int = None, notes: str = None):
        """Update the current log entry."""
        if not self.log_entry:
            raise ValueError("No active log entry. Call start() first.")
        
        if items is not None:
            self.log_entry.items = items
        if notes is not None:
            self.log_entry.notes = notes
        
        self.session.commit()
    
    def success(self, items: int, notes: str = None):
        """Mark the ETL run as successful."""
        if not self.log_entry:
            raise ValueError("No active log entry. Call start() first.")
        
        self.log_entry.status = "success"
        self.log_entry.run_ended_at = datetime.utcnow()
        self.log_entry.items = items
        if notes:
            self.log_entry.notes = notes
        
        self.session.commit()
    
    def failure(self, error_message: str):
        """Mark the ETL run as failed."""
        if not self.log_entry:
            raise ValueError("No active log entry. Call start() first.")
        
        self.log_entry.status = "failed"
        self.log_entry.run_ended_at = datetime.utcnow()
        self.log_entry.notes = error_message
        
        self.session.commit()
    
    def get_last_successful_run(self) -> Optional[IngestionLog]:
        """Get the last successful run for this source."""
        return (
            self.session.query(IngestionLog)
            .filter(
                IngestionLog.source == self.source,
                IngestionLog.status == "success"
            )
            .order_by(IngestionLog.run_ended_at.desc())
            .first()
        )

