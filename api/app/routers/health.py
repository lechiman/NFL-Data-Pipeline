from fastapi import APIRouter, status
from pydantic import BaseModel
import time

router = APIRouter()


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    timestamp: float
    service: str


@router.get(
    "/healthz",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
)
async def health_check() -> HealthResponse:
    """
    Health check endpoint.

    Returns the health status of the API.
    """
    return HealthResponse(
        status="healthy",
        timestamp=time.time(),
        service="sports-analytics-api",
    )

