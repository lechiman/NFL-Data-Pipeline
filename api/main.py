from contextlib import asynccontextmanager

import sentry_sdk
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

from app.config import settings
from app.middleware.rate_limit import rate_limit_middleware
from app.routers import health
from app.routers.v1 import (
    ai,
    betting,
    compare,
    games,
    matchups,
    platform_stats,
    players,
    projection_accuracy,
    projections,
    stats,
    teams,
    trends,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    print("🚀 Starting up Sports Analytics API...")
    yield
    # Shutdown
    print("👋 Shutting down Sports Analytics API...")


# Initialize Sentry if DSN is provided
if settings.SENTRY_DSN:
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        integrations=[
            FastApiIntegration(),
            SqlalchemyIntegration(),
        ],
        traces_sample_rate=1.0 if settings.ENVIRONMENT == "development" else 0.1,
        environment=settings.ENVIRONMENT,
    )

app = FastAPI(
    title="Sports Analytics API",
    description="API for sports analytics platform",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting middleware (if enabled)
if settings.RATE_LIMIT_ENABLED:

    @app.middleware("http")
    async def add_rate_limit_middleware(request, call_next):
        return await rate_limit_middleware(request, call_next)


# Include routers
app.include_router(health.router, tags=["health"])

# V1 API routes
app.include_router(players.router)
app.include_router(teams.router)
app.include_router(games.router)
app.include_router(stats.router)
app.include_router(stats.stats_router)  # Season stats endpoint
app.include_router(matchups.router)
app.include_router(compare.router)
app.include_router(trends.router)
app.include_router(projections.router)
app.include_router(projection_accuracy.router)
app.include_router(ai.router)
app.include_router(betting.router)
app.include_router(platform_stats.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Welcome to Sports Analytics API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "api_v1": "/v1",
    }
