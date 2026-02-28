"""Run ETL for recent weeks only (for weekly updates)."""

import sys
from datetime import datetime
from pathlib import Path

# Add paths
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from worker.config import Config
from worker.jobs.enrich_games_with_environment import enrich_games_with_odds_and_weather
from worker.pipeline.etl_pipeline import ETLPipeline
from worker.providers.espn_provider import ESPNProvider
from worker.utils.logging_utils import setup_logger


def get_current_week():
    """Determine current NFL week (simplified logic)."""
    # In production, this would check the actual NFL week
    # For now, just estimate based on date
    now = datetime.utcnow()

    # NFL season typically starts first Sunday after Labor Day (early September)
    # and runs through early February (playoffs)
    # Week 1 ~= September 7-10

    # Off-season months: March-August
    if now.month >= 3 and now.month <= 8:
        return None  # Off-season

    # During season months (Sept-Feb)
    # If January or February, assume we're in playoffs (weeks 19-22)
    if now.month <= 2:
        # Playoffs - estimate week based on days into January
        days_into_playoffs = (now - datetime(now.year, 1, 1)).days
        week = min(19 + (days_into_playoffs // 7), 22)
        return week

    # September through December - regular season
    days_since_sept_1 = (now - datetime(now.year, 9, 1)).days
    week = (days_since_sept_1 // 7) + 1

    return min(week, 18)  # Cap at week 18 for regular season


def main():
    """Run ETL for recent weeks only."""
    logger = setup_logger("run_weekly_update", log_file="weekly_update.log")

    current_week = get_current_week()
    now = datetime.utcnow()

    # Determine season year: Jan-Feb are previous year's season
    if now.month <= 2:
        current_season = now.year - 1
    else:
        current_season = now.year

    if current_week is None:
        logger.info("Off-season - no updates needed")
        return

    logger.info("=" * 80)
    logger.info("STARTING WEEKLY UPDATE WITH REAL ESPN DATA")
    logger.info(f"Season: {current_season}, Week: {current_week}")
    logger.info(f"Cache bust for recent {Config.CACHE_RECENT_WEEKS} weeks")
    logger.info("=" * 80)

    # Initialize ESPN provider with real NFL data!
    provider = ESPNProvider(requests_per_minute=60)
    logger.info(f"Using provider: {provider.provider_name}")
    pipeline = ETLPipeline(provider)

    # Update recent weeks
    weeks_to_update = range(
        max(1, current_week - Config.CACHE_RECENT_WEEKS), current_week + 1
    )

    results = {}

    for week in weeks_to_update:
        logger.info(f"\nUpdating week {week}...")

        # Update schedule for the week
        schedule_result = pipeline.run_schedule_etl(current_season, week)

        # Enrich games with Vegas lines and weather
        logger.info(f"Enriching games with odds and weather data...")
        enrichment_result = enrich_games_with_odds_and_weather(
            season=current_season, week=week, logger=logger
        )

        # Update team stats for the week
        team_stats_result = pipeline.run_team_stats_etl(current_season, week)

        # Update player stats for the week (by position)
        player_stats_results = []
        for position in ["QB", "RB", "WR", "TE"]:
            result = pipeline.run_player_stats_etl(current_season, week, position)
            player_stats_results.append(result)

        results[week] = {
            "schedule": schedule_result,
            "enrichment": enrichment_result,
            "team_stats": team_stats_result,
            "player_stats": player_stats_results,
        }

    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("WEEKLY UPDATE COMPLETED - SUMMARY")
    logger.info("=" * 80)

    for week, week_results in results.items():
        logger.info(f"\nWeek {week}:")
        logger.info(f"  Schedule: {week_results['schedule']['items_loaded']} games")
        logger.info(
            f"  Enrichment: {week_results['enrichment']['odds_updated']} odds, "
            f"{week_results['enrichment']['weather_updated']} weather"
        )
        logger.info(
            f"  Team Stats: {week_results['team_stats']['items_loaded']} records"
        )

        total_player_stats = sum(
            r["items_loaded"] for r in week_results["player_stats"] if r["success"]
        )
        logger.info(f"  Player Stats: {total_player_stats} records")

    logger.info("=" * 80)


if __name__ == "__main__":
    main()
