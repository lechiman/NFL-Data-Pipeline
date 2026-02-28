"""Compute team-level metrics (pace, pass rate)."""

import sys
from pathlib import Path
from typing import Dict, Optional

# Add API path
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import text
from sqlalchemy.orm import Session


def compute_team_pace_and_pass_rate(
    team_id: int, season: int, week: int, session: Session
) -> Dict[str, float]:
    """
    Compute team pace and pass rate metrics.

    Metrics:
    - pace: Seconds per play (lower = faster)
    - pass_rate: Pass attempts / (Pass attempts + Rush attempts)
    - neutral_pass_rate: Pass rate in neutral game situations

    Args:
        team_id: Team ID
        season: Season year
        week: Week number (compute through this week)
        session: Database session

    Returns:
        Dictionary with pace and pass rate metrics
    """
    query = text("""
        SELECT 
            AVG(tgs.pace) as avg_pace,
            AVG(tgs.pass_rate) as avg_pass_rate,
            AVG(tgs.pass_attempts::float / NULLIF(tgs.plays, 0)) as season_pass_rate
        FROM team_game_stats tgs
        JOIN games g ON tgs.game_id = g.game_id
        WHERE tgs.team_id = :team_id
            AND g.season = :season
            AND g.week < :week
    """)

    result = session.execute(
        query, {"team_id": team_id, "season": season, "week": week}
    ).fetchone()

    if not result:
        return {}

    return {
        "team_pace": result.avg_pace,
        "team_pass_rate": result.avg_pass_rate or result.season_pass_rate,
    }


def compute_game_environment(
    game_id: int, team_id: int, session: Session
) -> Dict[str, float]:
    """
    Compute game environment factors.

    Metrics:
    - is_home: 1 if home game, 0 if away
    - spread: Point spread (negative = home favored)
    - over_under: Total points line (O/U)
    - team_implied_total: Team's implied score from Vegas lines
    - game_pace_environment: Expected game pace based on O/U

    Args:
        game_id: Game ID
        team_id: Team ID
        session: Database session

    Returns:
        Dictionary with game environment metrics
    """
    query = text("""
        SELECT 
            CASE 
                WHEN g.home_team_id = :team_id THEN 1
                ELSE 0
            END as is_home,
            CASE 
                WHEN g.home_team_id = :team_id THEN g.away_team_id
                ELSE g.home_team_id
            END as opponent_team_id,
            g.spread,
            g.over_under,
            CASE 
                WHEN g.home_team_id = :team_id THEN g.home_implied_total
                ELSE g.away_implied_total
            END as team_implied_total,
            CASE 
                WHEN g.home_team_id = :team_id THEN g.away_implied_total
                ELSE g.home_implied_total
            END as opponent_implied_total
        FROM games g
        WHERE g.game_id = :game_id
    """)

    result = session.execute(query, {"game_id": game_id, "team_id": team_id}).fetchone()

    if not result:
        return {}

    environment = {
        "is_home": result.is_home,
        "opponent_team_id": result.opponent_team_id,
    }

    # Add Vegas lines if available
    if result.spread is not None:
        environment["spread"] = result.spread

    if result.over_under is not None:
        environment["over_under"] = result.over_under
        # Higher O/U typically means faster game pace and more opportunities
        # Normalize to a 0-1 scale where 50+ is high
        environment["game_pace_environment"] = min(result.over_under / 50.0, 2.0)

    if result.team_implied_total is not None:
        environment["team_implied_total"] = result.team_implied_total

    if result.opponent_implied_total is not None:
        environment["opponent_implied_total"] = result.opponent_implied_total

    return environment


def compute_weather_impact(game_id: int, session: Session) -> Dict[str, float]:
    """
    Compute weather impact factors for game.

    Metrics:
    - wind_impact: Impact of wind on passing game (0-1 scale)
    - temperature_impact: Impact of extreme temperatures
    - precipitation_impact: Impact of rain/snow
    - weather_severity: Overall weather severity score

    Args:
        game_id: Game ID
        session: Database session

    Returns:
        Dictionary with weather impact metrics
    """
    query = text("""
        SELECT 
            g.wind_speed,
            g.temperature,
            g.precipitation,
            g.is_dome,
            g.weather_description
        FROM games g
        WHERE g.game_id = :game_id
    """)

    result = session.execute(query, {"game_id": game_id}).fetchone()

    if not result:
        return {}

    weather_features = {}

    # If dome stadium, no weather impact
    if result.is_dome:
        weather_features["wind_impact"] = 0.0
        weather_features["temperature_impact"] = 0.0
        weather_features["precipitation_impact"] = 0.0
        weather_features["weather_severity"] = 0.0
        return weather_features

    # Wind impact (significantly affects passing at 15+ mph)
    if result.wind_speed is not None:
        # Scale: 0 mph = 0.0, 10 mph = 0.25, 15 mph = 0.5, 20+ mph = 1.0
        wind_impact = min(result.wind_speed / 20.0, 1.0)
        weather_features["wind_impact"] = round(wind_impact, 3)
        weather_features["wind_speed"] = result.wind_speed

    # Temperature impact (extreme cold or heat affects performance)
    if result.temperature is not None:
        # Ideal: 50-70°F (no impact)
        # Cold: <32°F (high impact), Heat: >85°F (moderate impact)
        if result.temperature < 32:
            temp_impact = min((32 - result.temperature) / 30.0, 1.0)
        elif result.temperature > 85:
            temp_impact = min((result.temperature - 85) / 20.0, 0.5)
        else:
            temp_impact = 0.0

        weather_features["temperature_impact"] = round(temp_impact, 3)
        weather_features["temperature"] = result.temperature

    # Precipitation impact
    if result.precipitation:
        precip_lower = result.precipitation.lower()
        if "snow" in precip_lower:
            weather_features["precipitation_impact"] = 0.8
        elif "rain" in precip_lower:
            weather_features["precipitation_impact"] = 0.5
        else:
            weather_features["precipitation_impact"] = 0.0

    # Overall weather severity (combined score)
    severity_components = [
        weather_features.get("wind_impact", 0.0),
        weather_features.get("temperature_impact", 0.0),
        weather_features.get("precipitation_impact", 0.0),
    ]
    weather_severity = sum(severity_components) / len(severity_components)
    weather_features["weather_severity"] = round(weather_severity, 3)

    return weather_features
