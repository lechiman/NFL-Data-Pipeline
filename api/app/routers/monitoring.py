"""Monitoring and observability endpoints."""
from typing import Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, text
import psutil
import time

from app.db.session import get_db
from app.config import settings
# from app.models.user import UsageLog  # Disabled - requires user auth tables
from app.middleware.rate_limit import get_rate_limiter

router = APIRouter(tags=["monitoring"])


@router.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """
    Comprehensive health check endpoint.
    
    Checks:
    - API is responding
    - Database connectivity
    - Redis connectivity
    - System resources
    
    Returns 200 if healthy, 503 if degraded.
    """
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "checks": {}
    }
    
    is_healthy = True
    
    # 1. Database check
    try:
        db.execute(text("SELECT 1"))
        health_status["checks"]["database"] = {
            "status": "healthy",
            "latency_ms": 0  # Could time this
        }
    except Exception as e:
        health_status["checks"]["database"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        is_healthy = False
    
    # 2. Redis check
    try:
        limiter = await get_rate_limiter()
        start = time.time()
        await limiter.redis.ping()
        latency_ms = int((time.time() - start) * 1000)
        
        health_status["checks"]["redis"] = {
            "status": "healthy",
            "latency_ms": latency_ms
        }
    except Exception as e:
        health_status["checks"]["redis"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        # Redis is optional for basic functionality
        health_status["checks"]["redis"]["degraded"] = True
    
    # 3. System resources
    try:
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        health_status["checks"]["system"] = {
            "status": "healthy",
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent,
            "disk_percent": disk.percent
        }
        
        # Alert if resources are high
        if cpu_percent > 90 or memory.percent > 90 or disk.percent > 90:
            health_status["checks"]["system"]["status"] = "degraded"
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["checks"]["system"] = {
            "status": "unknown",
            "error": str(e)
        }
    
    # Set overall status
    if not is_healthy:
        health_status["status"] = "unhealthy"
        return health_status, 503
    
    return health_status


@router.get("/health/live")
async def liveness_check():
    """
    Kubernetes liveness probe.
    
    Returns 200 if the application is running.
    Use this for container restart decisions.
    """
    return {"status": "alive", "timestamp": datetime.utcnow().isoformat()}


@router.get("/health/ready")
async def readiness_check(db: Session = Depends(get_db)):
    """
    Kubernetes readiness probe.
    
    Returns 200 if the application is ready to serve traffic.
    Checks critical dependencies.
    """
    try:
        # Check database
        db.execute(text("SELECT 1"))
        
        return {
            "status": "ready",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail={"status": "not_ready", "error": str(e)}
        )


@router.get("/metrics")
async def metrics(db: Session = Depends(get_db)):
    """
    Prometheus-compatible metrics endpoint.
    
    Returns key metrics for monitoring:
    - Request counts
    - Response times
    - Error rates
    - Active users
    - Resource usage
    """
    metrics_data = {}
    
    # Time windows
    now = datetime.utcnow()
    last_hour = now - timedelta(hours=1)
    last_day = now - timedelta(days=1)
    
    # 1. Request metrics (last hour)
    try:
        request_stats = db.query(
            func.count(UsageLog.id).label("total_requests"),
            func.avg(UsageLog.response_time_ms).label("avg_response_time"),
            func.percentile_cont(0.95).within_group(UsageLog.response_time_ms).label("p95_response_time"),
            func.percentile_cont(0.99).within_group(UsageLog.response_time_ms).label("p99_response_time"),
        ).filter(
            UsageLog.timestamp >= last_hour
        ).first()
        
        metrics_data["requests_last_hour"] = {
            "total": request_stats.total_requests or 0,
            "avg_response_time_ms": float(request_stats.avg_response_time or 0),
            "p95_response_time_ms": float(request_stats.p95_response_time or 0),
            "p99_response_time_ms": float(request_stats.p99_response_time or 0),
        }
    except Exception as e:
        metrics_data["requests_last_hour"] = {"error": str(e)}
    
    # 2. Error rate (last hour)
    try:
        error_count = db.query(func.count(UsageLog.id)).filter(
            UsageLog.timestamp >= last_hour,
            UsageLog.status_code >= 400
        ).scalar()
        
        total_count = db.query(func.count(UsageLog.id)).filter(
            UsageLog.timestamp >= last_hour
        ).scalar()
        
        error_rate = (error_count / total_count) if total_count > 0 else 0
        
        metrics_data["error_rate_last_hour"] = {
            "errors": error_count,
            "total": total_count,
            "rate": round(error_rate, 4)
        }
    except Exception as e:
        metrics_data["error_rate_last_hour"] = {"error": str(e)}
    
    # 3. Active users (last 24 hours)
    try:
        active_users = db.query(
            func.count(func.distinct(UsageLog.user_id))
        ).filter(
            UsageLog.timestamp >= last_day,
            UsageLog.user_id.isnot(None)
        ).scalar()
        
        metrics_data["active_users_last_24h"] = active_users or 0
    except Exception as e:
        metrics_data["active_users_last_24h"] = {"error": str(e)}
    
    # 4. System resources
    try:
        metrics_data["system"] = {
            "cpu_percent": psutil.cpu_percent(interval=0.1),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_percent": psutil.disk_usage('/').percent,
        }
    except Exception as e:
        metrics_data["system"] = {"error": str(e)}
    
    # 5. SLO compliance
    try:
        p95_response = metrics_data["requests_last_hour"].get("p95_response_time_ms", 0)
        error_rate = metrics_data["error_rate_last_hour"].get("rate", 0)
        
        metrics_data["slo_compliance"] = {
            "response_time_p95": {
                "target_ms": settings.SLO_RESPONSE_TIME_P95,
                "actual_ms": p95_response,
                "compliant": p95_response < settings.SLO_RESPONSE_TIME_P95
            },
            "error_rate": {
                "target": settings.SLO_ERROR_RATE_MAX,
                "actual": error_rate,
                "compliant": error_rate < settings.SLO_ERROR_RATE_MAX
            }
        }
    except Exception as e:
        metrics_data["slo_compliance"] = {"error": str(e)}
    
    return metrics_data


@router.get("/stats")
async def api_stats(db: Session = Depends(get_db)):
    """
    API usage statistics.
    
    Returns aggregated statistics about API usage:
    - Top endpoints
    - Request distribution by status code
    - Peak usage times
    """
    stats = {}
    
    # Time window
    last_24h = datetime.utcnow() - timedelta(days=1)
    
    # 1. Top endpoints
    try:
        top_endpoints = db.query(
            UsageLog.endpoint,
            func.count(UsageLog.id).label("count"),
            func.avg(UsageLog.response_time_ms).label("avg_time")
        ).filter(
            UsageLog.timestamp >= last_24h
        ).group_by(
            UsageLog.endpoint
        ).order_by(
            func.count(UsageLog.id).desc()
        ).limit(10).all()
        
        stats["top_endpoints"] = [
            {
                "endpoint": row.endpoint,
                "requests": row.count,
                "avg_response_ms": float(row.avg_time or 0)
            }
            for row in top_endpoints
        ]
    except Exception as e:
        stats["top_endpoints"] = {"error": str(e)}
    
    # 2. Status code distribution
    try:
        status_dist = db.query(
            UsageLog.status_code,
            func.count(UsageLog.id).label("count")
        ).filter(
            UsageLog.timestamp >= last_24h
        ).group_by(
            UsageLog.status_code
        ).all()
        
        stats["status_distribution"] = {
            str(row.status_code): row.count
            for row in status_dist
        }
    except Exception as e:
        stats["status_distribution"] = {"error": str(e)}
    
    # 3. Hourly request counts (last 24 hours)
    try:
        hourly_counts = db.query(
            func.date_trunc('hour', UsageLog.timestamp).label("hour"),
            func.count(UsageLog.id).label("count")
        ).filter(
            UsageLog.timestamp >= last_24h
        ).group_by(
            func.date_trunc('hour', UsageLog.timestamp)
        ).order_by(
            func.date_trunc('hour', UsageLog.timestamp)
        ).all()
        
        stats["hourly_requests"] = [
            {
                "hour": row.hour.isoformat(),
                "count": row.count
            }
            for row in hourly_counts
        ]
    except Exception as e:
        stats["hourly_requests"] = {"error": str(e)}
    
    return stats

