"""Enrich games with Vegas lines and weather data."""

import sys
from datetime import datetime
from pathlib import Path

# Add paths
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import text

from worker.providers.espn_provider import ESPNProvider
from worker.providers.weather_provider import WeatherProvider
from worker.utils.db_utils import get_db_session
from worker.utils.logging_utils import setup_logger


def enrich_games_with_odds_and_weather(season: int, week: int = None, logger=None):
    """
    Enrich games with Vegas lines and weather data.

    Args:
        season: NFL season year
        week: Optional specific week (if None, enriches all games in season)
        logger: Optional logger instance

    Returns:
        dict with success status and counts
    """
    if logger is None:
        logger = setup_logger("enrich_games")

    logger.info(
        f"Enriching games with odds and weather: Season {season}, Week {week or 'ALL'}"
    )

    # Initialize providers
    espn_provider = ESPNProvider(requests_per_minute=30)  # Be conservative
    weather_provider = WeatherProvider(requests_per_minute=20)

    with get_db_session() as session:
        # Get games that need enrichment
        query = text("""
            SELECT 
                g.game_id,
                g.season,
                g.week,
                g.kickoff_datetime,
                g.home_team_id,
                g.away_team_id,
                ht.abbr as home_team_abbr,
                at.abbr as away_team_abbr
            FROM games g
            JOIN teams ht ON g.home_team_id = ht.team_id
            JOIN teams at ON g.away_team_id = at.team_id
            WHERE g.season = :season
                AND (:week IS NULL OR g.week = :week)
            ORDER BY g.week, g.game_id
        """)

        games = session.execute(query, {"season": season, "week": week}).fetchall()

        if not games:
            logger.warning(f"No games found for season {season}, week {week}")
            return {"success": True, "odds_updated": 0, "weather_updated": 0}

        logger.info(f"Found {len(games)} games to enrich")

        odds_updated = 0
        weather_updated = 0
        errors = []

        for idx, game in enumerate(games, 1):
            game_id = game.game_id
            home_team_abbr = game.home_team_abbr

            logger.info(
                f"[{idx}/{len(games)}] Processing game {game_id} (Week {game.week})"
            )

            # 1. Fetch Vegas lines
            try:
                odds = espn_provider.get_game_odds(game_id)

                if odds.get("spread") is not None or odds.get("over_under") is not None:
                    update_odds_query = text("""
                        UPDATE games SET
                            spread = :spread,
                            over_under = :over_under,
                            home_implied_total = :home_implied_total,
                            away_implied_total = :away_implied_total,
                            home_moneyline = :home_moneyline,
                            away_moneyline = :away_moneyline
                        WHERE game_id = :game_id
                    """)

                    session.execute(update_odds_query, {"game_id": game_id, **odds})
                    odds_updated += 1
                    logger.info(
                        f"  ✓ Odds: Spread={odds.get('spread')}, O/U={odds.get('over_under')}"
                    )
                else:
                    logger.info(f"  ⊘ No odds available for game {game_id}")

            except Exception as e:
                error_msg = f"Error fetching odds for game {game_id}: {e}"
                logger.warning(error_msg)
                errors.append(error_msg)

            # 2. Fetch weather data
            try:
                weather = weather_provider.get_weather_for_game(
                    team_abbr=home_team_abbr,
                    game_time=game.kickoff_datetime,
                    home_or_away="home",
                )

                update_weather_query = text("""
                    UPDATE games SET
                        wind_speed = :wind_speed,
                        wind_direction = :wind_direction,
                        temperature = :temperature,
                        precipitation = :precipitation,
                        humidity = :humidity,
                        is_dome = :is_dome,
                        weather_description = :weather_description
                    WHERE game_id = :game_id
                """)

                session.execute(update_weather_query, {"game_id": game_id, **weather})
                weather_updated += 1

                if weather["is_dome"]:
                    logger.info(f"  ✓ Weather: Dome stadium (no weather impact)")
                elif weather["wind_speed"]:
                    logger.info(
                        f"  ✓ Weather: {weather['temperature']}°F, "
                        f"Wind {weather['wind_speed']}mph, "
                        f"{weather['precipitation']}"
                    )
                else:
                    logger.info(f"  ✓ Weather: Data saved (forecast not yet available)")

            except Exception as e:
                error_msg = f"Error fetching weather for game {game_id}: {e}"
                logger.warning(error_msg)
                errors.append(error_msg)

            # Commit after each game to avoid losing progress
            session.commit()

        # Final summary
        logger.info("\n" + "=" * 60)
        logger.info("ENRICHMENT COMPLETED")
        logger.info("=" * 60)
        logger.info(f"Games processed: {len(games)}")
        logger.info(f"Odds updated: {odds_updated}")
        logger.info(f"Weather updated: {weather_updated}")
        if errors:
            logger.warning(f"Errors encountered: {len(errors)}")
            for error in errors[:5]:  # Show first 5 errors
                logger.warning(f"  - {error}")
        logger.info("=" * 60)

        return {
            "success": True,
            "games_processed": len(games),
            "odds_updated": odds_updated,
            "weather_updated": weather_updated,
            "errors": len(errors),
        }


def main():
    """Run enrichment for current week."""
    logger = setup_logger("enrich_games", log_file="game_enrichment.log")

    # Determine current season and week (simplified)
    now = datetime.utcnow()
    if now.month <= 2:
        current_season = now.year - 1
    else:
        current_season = now.year

    # For testing, you can hardcode a specific week
    # Or leave as None to enrich all games in the season
    current_week = None  # Set to specific week number or None for all

    logger.info("=" * 80)
    logger.info("GAME ENRICHMENT JOB - Vegas Lines & Weather Data")
    logger.info(f"Season: {current_season}, Week: {current_week or 'ALL'}")
    logger.info("=" * 80)

    result = enrich_games_with_odds_and_weather(
        season=current_season, week=current_week, logger=logger
    )

    if result["success"]:
        logger.info("✓ Enrichment completed successfully")
    else:
        logger.error("✗ Enrichment failed")


if __name__ == "__main__":
    main()





