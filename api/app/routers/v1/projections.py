"""Projections endpoints for ML-based predictions."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.projections import (
    GameEnvironment,
    ModelPerformanceList,
    ProjectionExplanation,
    ProjectionsList,
)
from app.services.projection_service import ProjectionService

# Try to use enhanced service if available
try:
    from app.services.enhanced_projection_service import EnhancedProjectionService

    USE_ENHANCED_SERVICE = True
except ImportError:
    USE_ENHANCED_SERVICE = False

router = APIRouter(prefix="/v1/projections", tags=["projections"])


@router.get("", response_model=ProjectionsList)
async def get_projections(
    week: int = Query(..., description="Week number"),
    season: int = Query(2024, description="Season year"),
    position: Optional[str] = Query(None, description="Filter by position (QB, RB, WR, TE)"),
    model_type: str = Query("xgboost", description="Model type (ridge or xgboost)"),
    db: Session = Depends(get_db),
):
    """
    Get ML-based player projections for a specific week.

    Returns projected yards (receiving for WR/TE, rushing for RB, passing for QB)
    with confidence intervals and contextual information.

    **Features:**
    - Ridge and XGBoost models trained on historical data
    - Features include rolling stats, opponent DVP, team pace, usage metrics
    - Confidence intervals based on residual distribution
    - Recent form and matchup context

    **Important Disclaimers:**
    - Projections are for educational purposes only
    - Not financial or betting advice
    - Past performance does not guarantee future results
    - Models are continuously evaluated and updated

    **Example Request:**
    ```
    GET /v1/projections?week=10&season=2024&position=WR&model_type=xgboost
    ```
    """
    try:
        # Use enhanced service if available (with real ML models)
        if USE_ENHANCED_SERVICE:
            service = EnhancedProjectionService(db)
        else:
            service = ProjectionService(db)

        projections = service.get_projections(
            week=week, season=season, position=position, model_type=model_type
        )

        return ProjectionsList(
            projections=projections,
            week=week,
            season=season,
            total=len(projections),
            filters={"position": position, "model_type": model_type},
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating projections: {str(e)}")


@router.get("/explain/{player_id}/{game_id}", response_model=ProjectionExplanation)
async def explain_projection(
    player_id: int,
    game_id: int,
    model_type: str = Query("xgboost", description="Model type (ridge or xgboost)"),
    db: Session = Depends(get_db),
):
    """
    Explain a projection by showing top feature drivers.

    Returns:
    - Top 3 factors influencing the projection
    - Recent form statistics
    - Matchup context
    - Narrative explanation

    **Note:** This is educational analysis, not betting advice.
    The explanation shows which statistical factors contribute most
    to the projection based on the model's feature importance.

    **Example Request:**
    ```
    GET /v1/projections/explain/123/456?model_type=xgboost
    ```
    """
    try:
        service = ProjectionService(db)
        explanation = service.explain_projection(
            player_id=player_id, game_id=game_id, model_type=model_type
        )

        return ProjectionExplanation(**explanation)

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error explaining projection: {str(e)}")


@router.get("/models", response_model=ModelPerformanceList)
async def get_model_performance(db: Session = Depends(get_db)):
    """
    Get performance metrics for all trained models.

    Returns training and testing (backtest) performance metrics:
    - MAE (Mean Absolute Error): Average absolute difference between predicted and actual
    - RMSE (Root Mean Squared Error): Square root of average squared differences
    - R² (Coefficient of Determination): Proportion of variance explained (0-1)

    **Lower MAE/RMSE is better. Higher R² is better (max 1.0).**

    Training metrics show performance on training data.
    Test metrics show performance on unseen holdout data (backtests).

    **Disclaimer:** Past performance does not guarantee future results.
    Models are continuously monitored and retrained as new data becomes available.
    """
    try:
        # Use enhanced service if available
        if USE_ENHANCED_SERVICE:
            service = EnhancedProjectionService(db)
        else:
            service = ProjectionService(db)

        performances = service.get_model_performance()

        return ModelPerformanceList(models=performances, last_updated=datetime.now().isoformat())

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving model performance: {str(e)}")


@router.get("/game-environment/{game_id}", response_model=GameEnvironment)
async def get_game_environment(
    game_id: int,
    team_id: Optional[int] = Query(None, description="Filter for specific team's perspective"),
    db: Session = Depends(get_db),
):
    """
    Get Vegas lines and weather data for a specific game.

    Returns:
    - Vegas lines (spread, over/under, implied totals)
    - Weather conditions (temperature, wind, precipitation)
    - Dome indicator

    **Note:** Spread is from home team's perspective by default.
    Pass team_id to get spread from that team's perspective.

    **Example Request:**
    ```
    GET /v1/projections/game-environment/401547417?team_id=1
    ```
    """
    try:
        from sqlalchemy import text

        # Get game data
        query = text("""
            SELECT 
                home_team_id,
                away_team_id,
                spread,
                over_under,
                home_implied_total,
                away_implied_total,
                temperature,
                wind_speed,
                wind_direction,
                is_dome,
                precipitation,
                weather_description
            FROM games
            WHERE game_id = :game_id
        """)

        result = db.execute(query, {"game_id": game_id}).fetchone()

        if not result:
            raise HTTPException(status_code=404, detail=f"Game {game_id} not found")

        # Determine perspective
        is_home = True
        if team_id is not None:
            is_home = team_id == result.home_team_id

        # Build response
        return GameEnvironment(
            spread=result.spread if is_home else (-result.spread if result.spread else None),
            over_under=result.over_under,
            implied_total=result.home_implied_total if is_home else result.away_implied_total,
            opponent_implied_total=result.away_implied_total
            if is_home
            else result.home_implied_total,
            temperature=result.temperature,
            wind_speed=result.wind_speed if not result.is_dome else 0,
            is_dome=result.is_dome,
            precipitation=result.precipitation if not result.is_dome else "none",
            weather_description=result.weather_description
            if not result.is_dome
            else "Indoor (Dome)",
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving game environment: {str(e)}")


@router.get("/monitoring/data-coverage")
async def get_data_coverage_monitoring(
    season: int = Query(2025, description="Season to check"),
    db: Session = Depends(get_db),
):
    """
    Get monitoring data for Vegas lines and weather data coverage.

    Returns statistics about data availability and quality:
    - Vegas lines coverage percentage
    - Weather data coverage percentage
    - Dome game identification
    - High wind game frequency

    **Use Case:** Monitor data quality and ensure features are available for predictions.

    **Example Request:**
    ```
    GET /v1/projections/monitoring/data-coverage?season=2025
    ```
    """
    try:
        from app.utils.model_monitor import ModelMonitor

        monitor = ModelMonitor(db)
        coverage_stats = monitor.get_data_coverage_stats(season)
        feature_availability = monitor.get_feature_availability_summary()

        return {
            "season": season,
            "coverage": coverage_stats,
            "historical_summary": feature_availability,
            "status": "healthy"
            if coverage_stats.get("vegas_lines_coverage", {}).get("percentage", 0) > 80
            else "degraded",
            "timestamp": datetime.now().isoformat(),
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating monitoring report: {str(e)}")
