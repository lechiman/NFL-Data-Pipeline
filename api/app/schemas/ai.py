"""AI-powered analytics schemas."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# Explain View Schemas
class MetricData(BaseModel):
    """Individual metric data point."""

    name: str = Field(
        ..., description="Metric name (e.g., 'targets', 'receptions', 'fantasy_points')"
    )
    value: float = Field(..., description="Current value")
    avg: Optional[float] = Field(None, description="Average value over time window")
    trend: Optional[str] = Field(None, description="Trend direction: 'up', 'down', 'stable'")


class ExplainRequest(BaseModel):
    """Request for explaining a view/metrics."""

    player_id: int = Field(..., description="Player ID to analyze")
    metrics: List[MetricData] = Field(..., description="List of metrics to explain")
    time_window: int = Field(3, ge=1, le=10, description="Number of games to analyze")
    opponent_id: Optional[int] = Field(None, description="Opponent team ID for matchup context")


class Insight(BaseModel):
    """A single insight or bullet point."""

    text: str = Field(..., description="The insight text")
    supporting_stat: Optional[str] = Field(None, description="Supporting statistic reference")
    confidence: Optional[float] = Field(None, ge=0, le=1, description="Confidence level 0-1")


class ExplainResponse(BaseModel):
    """Response with AI-generated insights."""

    player_id: int
    player_name: str
    position: str
    insights: List[Insight] = Field(..., description="2-4 key insights")
    time_window: int = Field(..., description="Number of games analyzed")
    context: Optional[str] = Field(None, description="Additional context about the analysis")


# Compare Players Schemas
class CompareRequest(BaseModel):
    """Request for comparing two players."""

    player_1_id: int = Field(..., description="First player ID")
    player_2_id: int = Field(..., description="Second player ID")
    metrics: List[str] = Field(
        ..., description="Metrics to compare (e.g., ['targets', 'receptions', 'yards'])"
    )
    time_window: int = Field(5, ge=1, le=10, description="Number of games to analyze")


class PlayerComparison(BaseModel):
    """Comparison data for a single player."""

    player_id: int
    player_name: str
    position: str
    team_abbr: str
    strengths: List[str] = Field(..., description="Key strengths")
    risks: List[str] = Field(..., description="Potential risks or weaknesses")
    key_metrics: Dict[str, float] = Field(..., description="Key metric values")


class CompareResponse(BaseModel):
    """Response comparing two players."""

    player_1: PlayerComparison
    player_2: PlayerComparison
    insights: List[str] = Field(..., description="Overall comparison insights")
    recommendation: Optional[str] = Field(
        None, description="Brief recommendation based on comparison"
    )


# Natural Language Query Schemas
class NLQRequest(BaseModel):
    """Request for natural language query."""

    question: str = Field(..., description="Natural language question")
    max_results: int = Field(10, ge=1, le=50, description="Maximum number of results to return")
    position_filter: Optional[str] = Field(None, description="Filter by position (QB, RB, WR, TE)")


class NLQResult(BaseModel):
    """A single result from NLQ."""

    player_id: int
    player_name: str
    position: str
    team_abbr: str
    relevant_stats: Dict[str, Any] = Field(..., description="Relevant statistics")
    relevance_score: Optional[float] = Field(None, ge=0, le=1, description="How relevant to query")


class NLQResponse(BaseModel):
    """Response for natural language query."""

    question: str
    narrative: str = Field(..., description="Short narrative explaining the results")
    results: List[NLQResult] = Field(..., description="Matching players/results")
    total_results: int
    glossary_context: Optional[str] = Field(None, description="Relevant glossary definitions")
