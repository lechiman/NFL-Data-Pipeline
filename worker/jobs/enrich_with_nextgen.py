"""
Enrich existing player game stats with NextGen data.

This job fetches NextGen Stats (snap counts, routes, air yards, etc.)
and enriches existing player_game_stats records in the database.
"""

import sys
from pathlib import Path
from typing import Optional

# Add paths
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from api.app.models.game import Game
from api.app.models.player import Player

# Import models
from api.app.models.player_game_stats import PlayerGameStats
from worker.config import Config
from worker.providers.nextgen_nfldata_provider import NextGenNFLDataProvider
from worker.utils.db_utils import get_db_session
from worker.utils.ingestion_logger import IngestionLogger
from worker.utils.logging_utils import log_job_end, log_job_start, setup_logger


def enrich_season_week(
    season: int,
    week: int,
    session: Session,
    logger,
    provider: Optional[NextGenNFLDataProvider] = None,
) -> int:
    """
    Enrich a specific week with NextGen data.

    Note: nfl_data_py provides season-level data (week=0) rather than true week-by-week.
    For weekly enrichment, we use season totals as that's what's available.

    Args:
        season: NFL season year (e.g., 2024)
        week: Week number (1-18) - used to filter games, but gets season-total stats
        session: Database session
        logger: Logger instance
        provider: Optional NextGenNFLDataProvider instance (created if not provided)

    Returns:
        Number of player records enriched
    """
    if provider is None:
        provider = NextGenNFLDataProvider()

    logger.info(f"Enriching {season} Week {week} with NextGen data...")

    # Get all games for this week
    games = (
        session.execute(
            select(Game.game_id).where(and_(Game.season == season, Game.week == week))
        )
        .scalars()
        .all()
    )

    if not games:
        logger.warning(f"No games found for {season} Week {week}")
        return 0

    game_ids = list(games)
    logger.info(f"Found {len(game_ids)} games for Week {week}")

    try:
        # Fetch NextGen data (season totals from nfl_data_py)
        # Note: We're getting season totals, not week-specific data
        logger.info(f"Fetching NextGen season totals for {season}...")
        nextgen_data = provider.get_all_nextgen_data(
            season, week=None
        )  # Get season totals

        snap_counts = nextgen_data["snap_counts"]
        receiving_stats = nextgen_data["receiving"]
        rushing_stats = nextgen_data["rushing"]

        logger.info(
            f"Fetched NextGen season data: {len(snap_counts)} snap counts, "
            f"{len(receiving_stats)} receiving, {len(rushing_stats)} rushing"
        )

        if not receiving_stats and not rushing_stats:
            logger.warning(f"No NextGen data available for {season}")
            return 0

        # Build lookup dictionaries for faster access
        # NextGen uses their own player IDs, we need to match by name + team
        receiving_lookup = {
            (stat["player_name"].strip().lower(), stat["team_abbr"].upper()): stat
            for stat in receiving_stats
        }

        rushing_lookup = {
            (stat["player_name"].strip().lower(), stat["team_abbr"].upper()): stat
            for stat in rushing_stats
        }

        snap_lookup = {
            (data["player_name"].strip().lower(), data["team_abbr"].upper()): data
            for player_id, data in snap_counts.items()
        }

        # Get all player_game_stats for these games
        # Join with Player and Team to get names for matching
        stmt = (
            select(PlayerGameStats, Player.name)
            .join(Player, PlayerGameStats.player_id == Player.player_id)
            .where(PlayerGameStats.game_id.in_(game_ids))
        )

        player_stats = session.execute(stmt).all()

        enriched_count = 0
        matched_count = 0

        for stat_record, player_name in player_stats:
            # Get team abbreviation
            # We need to join Team to get abbr - let's do a separate query
            from api.app.models.team import Team

            team = session.get(Team, stat_record.team_id)
            if not team:
                continue

            team_abbr = team.abbr.upper()
            player_name_key = player_name.strip().lower()
            lookup_key = (player_name_key, team_abbr)

            updated = False

            # Update snap share
            if lookup_key in snap_lookup:
                snap_data = snap_lookup[lookup_key]
                stat_record.snap_share = snap_data["snap_pct"]
                updated = True
                matched_count += 1

            # Update receiving stats (routes, air_yards, yards_after_catch)
            if lookup_key in receiving_lookup:
                rec_data = receiving_lookup[lookup_key]

                # Only update if we have valid data
                if rec_data.get("routes"):
                    stat_record.routes = rec_data["routes"]
                    updated = True

                if rec_data.get("air_yards"):
                    stat_record.air_yards = rec_data["air_yards"]
                    updated = True

                if rec_data.get("yards_after_catch"):
                    stat_record.yards_after_catch = rec_data["yards_after_catch"]
                    updated = True

                matched_count += 1

            # Update rushing stats (yards_after_contact)
            if lookup_key in rushing_lookup:
                rush_data = rushing_lookup[lookup_key]

                if rush_data.get("yards_after_contact"):
                    stat_record.yards_after_contact = rush_data["yards_after_contact"]
                    updated = True

                matched_count += 1

            if updated:
                enriched_count += 1

        # Commit all updates
        session.commit()

        logger.info(
            f"✅ Enriched {enriched_count} player records for Week {week} "
            f"({matched_count} total matches found)"
        )

        return enriched_count

    except Exception as e:
        logger.error(f"Error enriching Week {week}: {e}")
        session.rollback()
        raise


def enrich_season(season: int, weeks: Optional[range] = None) -> int:
    """
    Enrich an entire season with NextGen data.

    Note: nfl_data_py provides season-level aggregates, so we enrich all games in the season
    with the same season-total stats. This is appropriate for season-level metrics like
    efficiency ratings and average separation.

    Args:
        season: NFL season year (e.g., 2024)
        weeks: Optional range of weeks to enrich (default: all season)
                Note: All weeks get the same season-total stats

    Returns:
        Total number of player records enriched
    """
    logger = setup_logger("enrich_nextgen", log_file="nextgen_enrichment.log")

    if weeks is None:
        # Enrich all games in the season (we'll process all at once)
        logger.info(f"Enriching entire {season} season with NextGen data")
        weeks = range(1, 19)  # Just for filtering games

    log_job_start(logger, "enrich_nextgen", season=season)

    provider = NextGenNFLDataProvider()

    with get_db_session() as session:
        ingestion_logger = IngestionLogger(session, "nextgen_enrichment")
        ingestion_logger.start(f"Enriching {season} with NextGen season data")

        try:
            # Get all NextGen data for the season (once)
            logger.info(f"Fetching NextGen data for {season}...")
            nextgen_data = provider.get_all_nextgen_data(season, week=None)

            receiving_stats = nextgen_data["receiving"]
            rushing_stats = nextgen_data["rushing"]

            if not receiving_stats and not rushing_stats:
                logger.warning(f"No NextGen data available for {season}")
                return 0

            logger.info(
                f"Fetched {len(receiving_stats)} receiving, {len(rushing_stats)} rushing stats"
            )

            # Build lookup dictionaries
            receiving_lookup = {
                (stat["player_name"].strip().lower(), stat["team_abbr"].upper()): stat
                for stat in receiving_stats
            }

            rushing_lookup = {
                (stat["player_name"].strip().lower(), stat["team_abbr"].upper()): stat
                for stat in rushing_stats
            }

            # Get all games for this season
            games = (
                session.execute(select(Game.game_id).where(Game.season == season))
                .scalars()
                .all()
            )

            if not games:
                logger.warning(f"No games found for {season}")
                return 0

            game_ids = list(games)
            logger.info(f"Found {len(game_ids)} games for {season}")

            # Get all player_game_stats for these games
            stmt = (
                select(PlayerGameStats, Player.name)
                .join(Player, PlayerGameStats.player_id == Player.player_id)
                .where(PlayerGameStats.game_id.in_(game_ids))
            )

            player_stats = session.execute(stmt).all()

            enriched_count = 0
            matched_count = 0

            logger.info(f"Processing {len(player_stats)} player-game records...")

            for stat_record, player_name in player_stats:
                from api.app.models.team import Team

                team = session.get(Team, stat_record.team_id)
                if not team:
                    continue

                team_abbr = team.abbr.upper()
                player_name_key = player_name.strip().lower()
                lookup_key = (player_name_key, team_abbr)

                updated = False

                # Update receiving stats (air_yards, yards_after_catch)
                if lookup_key in receiving_lookup:
                    rec_data = receiving_lookup[lookup_key]

                    if rec_data.get("air_yards"):
                        stat_record.air_yards = rec_data["air_yards"]
                        updated = True

                    if rec_data.get("yards_after_catch"):
                        stat_record.yards_after_catch = rec_data["yards_after_catch"]
                        updated = True

                    matched_count += 1

                # Update rushing stats (yards_after_contact for now just efficiency)
                if lookup_key in rushing_lookup:
                    rush_data = rushing_lookup[lookup_key]

                    # Note: yards_after_contact not in nfl_data_py NGS data
                    # We have efficiency but no direct field for it in player_game_stats
                    # Could add later if needed

                    matched_count += 1

                if updated:
                    enriched_count += 1

            # Commit all updates
            session.commit()

            logger.info(
                f"✅ Enriched {enriched_count} player records for {season} "
                f"({matched_count} total matches found)"
            )

            ingestion_logger.success(
                enriched_count,
                f"Enriched {enriched_count} player records with NextGen data",
            )
            log_job_end(logger, "enrich_nextgen", True, total_enriched=enriched_count)

            return enriched_count

        except Exception as e:
            logger.error(f"Error in NextGen enrichment: {e}")
            ingestion_logger.failure(str(e))
            log_job_end(logger, "enrich_nextgen", False, error=str(e))
            raise


def enrich_multiple_seasons(seasons: list) -> int:
    """
    Enrich multiple seasons with NextGen data.

    Args:
        seasons: List of season years to enrich

    Returns:
        Total number of player records enriched
    """
    logger = setup_logger("enrich_nextgen", log_file="nextgen_enrichment.log")

    log_job_start(logger, "enrich_nextgen_bulk", seasons=seasons)

    total_enriched = 0

    for season in seasons:
        try:
            logger.info(f"\n{'=' * 60}")
            logger.info(f"Enriching Season {season}")
            logger.info(f"{'=' * 60}\n")

            enriched = enrich_season(season)
            total_enriched += enriched

            logger.info(f"Season {season} complete: {enriched} records enriched")

        except Exception as e:
            logger.error(f"Failed to enrich season {season}: {e}")
            continue

    log_job_end(logger, "enrich_nextgen_bulk", True, total_enriched=total_enriched)

    return total_enriched


def main():
    """
    Main entry point for NextGen enrichment job.

    Enriches all configured seasons with NextGen data.
    """
    import argparse

    parser = argparse.ArgumentParser(
        description="Enrich player stats with NextGen data"
    )
    parser.add_argument(
        "--season", type=int, help="Specific season to enrich (e.g., 2024)"
    )
    parser.add_argument(
        "--week", type=int, help="Specific week to enrich (requires --season)"
    )
    parser.add_argument(
        "--all", action="store_true", help="Enrich all configured seasons"
    )

    args = parser.parse_args()

    logger = setup_logger("enrich_nextgen", log_file="nextgen_enrichment.log")

    if args.week and not args.season:
        logger.error("--week requires --season to be specified")
        return

    if args.season and args.week:
        # Enrich specific week
        logger.info(f"Enriching {args.season} Week {args.week}")
        with get_db_session() as session:
            enriched = enrich_season_week(args.season, args.week, session, logger)
            logger.info(f"✅ Complete! Enriched {enriched} records")

    elif args.season:
        # Enrich specific season
        logger.info(f"Enriching season {args.season}")
        enriched = enrich_season(args.season)
        logger.info(f"✅ Complete! Enriched {enriched} records")

    elif args.all:
        # Enrich all configured seasons
        logger.info(f"Enriching all seasons: {Config.SEASONS_TO_PULL}")
        enriched = enrich_multiple_seasons(Config.SEASONS_TO_PULL)
        logger.info(f"✅ Complete! Enriched {enriched} total records")

    else:
        # Default: enrich current/latest season
        seasons = Config.SEASONS_TO_PULL
        if seasons:
            latest_season = max(seasons)
            logger.info(f"Enriching latest season: {latest_season}")
            enriched = enrich_season(latest_season)
            logger.info(f"✅ Complete! Enriched {enriched} records")
        else:
            logger.error("No seasons configured in Config.SEASONS_TO_PULL")


if __name__ == "__main__":
    main()
