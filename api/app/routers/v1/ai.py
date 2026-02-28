"""AI-powered analytics endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.ai_service import AIService
from app.schemas.ai import (
    ExplainRequest, ExplainResponse,
    CompareRequest, CompareResponse,
    NLQRequest, NLQResponse
)

router = APIRouter(prefix="/v1/ai", tags=["ai"])


@router.post("/explain", response_model=ExplainResponse)
async def explain_view(
    request: ExplainRequest,
    db: Session = Depends(get_db)
):
    """
    Explain a player's metrics and performance.
    
    Returns 2-4 bullet insights based on:
    - Recent performance trends
    - Key statistical changes
    - Matchup context (if opponent provided)
    
    **Example Request:**
    ```json
    {
        "player_id": 123,
        "metrics": [
            {"name": "targets", "value": 10, "avg": 8.5, "trend": "up"},
            {"name": "receptions", "value": 7, "avg": 6.2}
        ],
        "time_window": 3,
        "opponent_id": 5
    }
    ```
    
    **Response:**
    - Short, factual insights
    - References concrete stats (e.g., "last 3 games: 9.3 targets/gm")
    - No betting advice or predictions
    """
    try:
        ai_service = AIService(db)
        return ai_service.explain_view(request)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating explanation: {str(e)}")


@router.post("/compare", response_model=CompareResponse)
async def compare_players(
    request: CompareRequest,
    db: Session = Depends(get_db)
):
    """
    Compare two players across specified metrics.
    
    Returns:
    - Strengths and risks for each player
    - Key metrics driving differences
    - Brief recommendation based on data
    
    **Example Request:**
    ```json
    {
        "player_1_id": 123,
        "player_2_id": 456,
        "metrics": ["targets", "receptions", "receiving_yards"],
        "time_window": 5
    }
    ```
    
    **Response:**
    - Concise strengths/risks for each player
    - Metrics showing key differences
    - Data-driven recommendation (no betting advice)
    """
    try:
        ai_service = AIService(db)
        return ai_service.compare_players(request)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error comparing players: {str(e)}")


@router.post("/nlq", response_model=NLQResponse)
async def natural_language_query(
    request: NLQRequest,
    db: Session = Depends(get_db)
):
    """
    Answer natural language questions about players and stats.
    
    Uses vector search over stat definitions and glossary to answer questions like:
    - "Which WRs trend up vs zone-heavy defenses?"
    - "Who are the most consistent RBs?"
    - "Show me high-target receivers"
    
    **Example Request:**
    ```json
    {
        "question": "Which WRs are trending up in targets?",
        "max_results": 10,
        "position_filter": "WR"
    }
    ```
    
    **Response:**
    - Short narrative explaining the results
    - Table of matching players with relevant stats
    - Glossary context for stat definitions
    
    **Note:** This endpoint searches based on stat metadata and definitions,
    not raw table data. Results are factual and interpretive, not predictive.
    """
    try:
        ai_service = AIService(db)
        return ai_service.natural_language_query(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")


@router.get("/explain-projection/{player_id}/{game_id}")
async def explain_projection_ai(
    player_id: int,
    game_id: int,
    db: Session = Depends(get_db)
):
    """
    AI-powered explanation of a player projection.
    
    Combines statistical projection drivers with natural language explanation.
    Shows which factors (rolling stats, opponent strength, team pace, usage)
    contribute most to the projected performance.
    
    **Note:** This is educational analysis to help interpret projections,
    not betting advice or predictions.
    
    Returns:
    - Top 3 drivers of the projection
    - Recent performance context
    - Matchup factors
    - Plain-English narrative
    
    **Example Request:**
    ```
    GET /v1/ai/explain-projection/123/456
    ```
    """
    from app.services.projection_service import ProjectionService
    
    try:
        service = ProjectionService(db)
        explanation = service.explain_projection(
            player_id=player_id,
            game_id=game_id,
            model_type="xgboost"
        )
        
        return explanation
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error explaining projection: {str(e)}")


@router.get("/health")
async def ai_health():
    """Check AI service health."""
    return {
        "status": "healthy",
        "features": {
            "explain": "active",
            "compare": "active",
            "nlq": "active (keyword-based, vector search can be added)",
            "explain_projection": "active"
        },
        "note": "AI responses are factual and stat-based, not predictive"
    }

