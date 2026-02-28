"""Database utilities."""

import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from worker.config import Config

# Create engine
engine = create_engine(
    Config.DATABASE_URL,
    pool_pre_ping=True,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """Get a database session as a context manager."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def execute_raw_sql(sql: str, params: dict = None) -> None:
    """Execute raw SQL (useful for bulk operations)."""
    with engine.connect() as conn:
        conn.execute(text(sql), params or {})
        conn.commit()


def bulk_upsert(
    table_name: str,
    data: list[dict],
    unique_columns: list[str],
    session: Session,
) -> int:
    """
    Perform bulk upsert using MySQL's ON DUPLICATE KEY UPDATE.

    Args:
        table_name: Name of the table
        data: List of dictionaries with data to upsert
        unique_columns: Columns that define uniqueness (for conflict detection)
        session: SQLAlchemy session

    Returns:
        Number of rows affected
    """
    if not data:
        return 0

    # Get all column names from first row
    columns = list(data[0].keys())

    # Build the INSERT statement
    columns_str = ", ".join(columns)
    values_placeholders = ", ".join([f":{col}" for col in columns])

    # Build the UPDATE clause for ON DUPLICATE KEY UPDATE (MySQL syntax)
    update_columns = [col for col in columns if col not in unique_columns]
    update_str = ", ".join([f"{col} = VALUES({col})" for col in update_columns])

    # MySQL syntax for upsert
    sql = f"""
        INSERT INTO {table_name} ({columns_str})
        VALUES ({values_placeholders})
        ON DUPLICATE KEY UPDATE {update_str}
    """

    # Execute for each row
    result = session.execute(text(sql), data)
    return result.rowcount


def count_table_rows(table_name: str, session: Session) -> int:
    """Count rows in a table."""
    result = session.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
    return result.scalar()
