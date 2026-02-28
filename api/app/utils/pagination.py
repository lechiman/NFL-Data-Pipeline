"""Pagination utilities."""
from typing import TypeVar, Generic, Sequence
from sqlalchemy.orm import Query
from pydantic import BaseModel

T = TypeVar("T")


class Page(Generic[T], BaseModel):
    """Generic pagination response."""
    items: Sequence[T]
    total: int
    page: int
    page_size: int
    has_next: bool
    has_prev: bool
    
    class Config:
        from_attributes = True


def paginate(query: Query, page: int = 1, page_size: int = 50) -> dict:
    """
    Paginate a SQLAlchemy query.
    
    Args:
        query: SQLAlchemy query
        page: Page number (1-indexed)
        page_size: Items per page
    
    Returns:
        Dictionary with pagination info
    """
    # Ensure valid pagination parameters
    page = max(1, page)
    page_size = min(max(1, page_size), 100)  # Max 100 items per page
    
    # Get total count
    total = query.count()
    
    # Calculate offset
    offset = (page - 1) * page_size
    
    # Get items for this page
    items = query.offset(offset).limit(page_size).all()
    
    # Calculate pagination flags
    has_next = offset + page_size < total
    has_prev = page > 1
    
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "has_next": has_next,
        "has_prev": has_prev,
    }

