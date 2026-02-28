"""Verify Vegas lines and weather data coverage."""

import sys
from pathlib import Path

# Add paths
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import text

from worker.utils.db_utils import get_db_session
from worker.utils.logging_utils import setup_logger


def verify_enrichment_coverage(season: int = None):
    """
    Verify Vegas lines and weather data coverage.

    Args:
        season: Optional season to check (None = all seasons)
    """
    logger = setup_logger("verify_enrichment")

    logger.info("=" * 80)
    logger.info("VERIFYING GAME ENRICHMENT COVERAGE")
    logger.info("=" * 80)

    with get_db_session() as session:
        # Overall stats
        total_games_query = text("""
            SELECT COUNT(*) as total
            FROM games
            WHERE (:season IS NULL OR season = :season)
        """)
        total_games = session.execute(total_games_query, {"season": season}).scalar()

        # Games with Vegas lines
        odds_coverage_query = text("""
            SELECT COUNT(*) as with_odds
            FROM games
            WHERE (:season IS NULL OR season = :season)
                AND (spread IS NOT NULL OR over_under IS NOT NULL)
        """)
        with_odds = session.execute(odds_coverage_query, {"season": season}).scalar()

        # Games with weather data
        weather_coverage_query = text("""
            SELECT COUNT(*) as with_weather
            FROM games
            WHERE (:season IS NULL OR season = :season)
                AND (is_dome IS NOT NULL)
        """)
        with_weather = session.execute(
            weather_coverage_query, {"season": season}
        ).scalar()

        # Games in dome stadiums
        dome_games_query = text("""
            SELECT COUNT(*) as dome_games
            FROM games
            WHERE (:season IS NULL OR season = :season)
                AND is_dome = 1
        """)
        dome_games = session.execute(dome_games_query, {"season": season}).scalar()

        # Coverage by season
        season_breakdown_query = text("""
            SELECT 
                season,
                COUNT(*) as total_games,
                SUM(CASE WHEN spread IS NOT NULL THEN 1 ELSE 0 END) as games_with_spread,
                SUM(CASE WHEN over_under IS NOT NULL THEN 1 ELSE 0 END) as games_with_ou,
                SUM(CASE WHEN is_dome IS NOT NULL THEN 1 ELSE 0 END) as games_with_weather,
                SUM(CASE WHEN is_dome = 1 THEN 1 ELSE 0 END) as dome_games
            FROM games
            WHERE (:season IS NULL OR season = :season)
            GROUP BY season
            ORDER BY season DESC
        """)
        season_breakdown = session.execute(
            season_breakdown_query, {"season": season}
        ).fetchall()

        # Sample of enriched games
        sample_query = text("""
            SELECT 
                g.game_id,
                g.season,
                g.week,
                ht.abbr as home_team,
                at.abbr as away_team,
                g.spread,
                g.over_under,
                g.home_implied_total,
                g.away_implied_total,
                g.is_dome,
                g.temperature,
                g.wind_speed,
                g.precipitation
            FROM games g
            JOIN teams ht ON g.home_team_id = ht.team_id
            JOIN teams at ON g.away_team_id = at.team_id
            WHERE (:season IS NULL OR g.season = :season)
                AND g.spread IS NOT NULL
            ORDER BY g.season DESC, g.week DESC
            LIMIT 5
        """)
        sample_games = session.execute(sample_query, {"season": season}).fetchall()

        # Display results
        logger.info("\n📊 OVERALL COVERAGE:")
        logger.info(f"  Total Games: {total_games}")
        logger.info(
            f"  Games with Vegas Lines: {with_odds} ({with_odds / total_games * 100:.1f}%)"
        )
        logger.info(
            f"  Games with Weather Data: {with_weather} ({with_weather / total_games * 100:.1f}%)"
        )
        logger.info(
            f"  Dome Games: {dome_games} ({dome_games / total_games * 100:.1f}%)"
        )

        logger.info("\n📅 BREAKDOWN BY SEASON:")
        for row in season_breakdown:
            logger.info(f"\n  Season {row.season}:")
            logger.info(f"    Total Games: {row.total_games}")
            logger.info(
                f"    With Spread: {row.games_with_spread} ({row.games_with_spread / row.total_games * 100:.1f}%)"
            )
            logger.info(
                f"    With O/U: {row.games_with_ou} ({row.games_with_ou / row.total_games * 100:.1f}%)"
            )
            logger.info(
                f"    With Weather: {row.games_with_weather} ({row.games_with_weather / row.total_games * 100:.1f}%)"
            )
            logger.info(f"    Dome Games: {row.dome_games}")

        if sample_games:
            logger.info("\n🎲 SAMPLE ENRICHED GAMES:")
            for game in sample_games:
                logger.info(
                    f"\n  {game.season} Week {game.week}: {game.away_team} @ {game.home_team}"
                )
                logger.info(f"    Spread: {game.spread}, O/U: {game.over_under}")
                logger.info(
                    f"    Implied Totals: Home={game.home_implied_total}, Away={game.away_implied_total}"
                )
                if game.is_dome:
                    logger.info(f"    Venue: Dome (no weather)")
                else:
                    logger.info(
                        f"    Weather: {game.temperature}°F, Wind {game.wind_speed}mph, {game.precipitation}"
                    )

        logger.info("\n" + "=" * 80)
        logger.info("VERIFICATION COMPLETE")
        logger.info("=" * 80)

        return {
            "total_games": total_games,
            "with_odds": with_odds,
            "with_weather": with_weather,
            "odds_coverage_pct": with_odds / total_games * 100
            if total_games > 0
            else 0,
            "weather_coverage_pct": with_weather / total_games * 100
            if total_games > 0
            else 0,
        }


def main():
    """Run verification for all seasons."""
    logger = setup_logger("verify_enrichment")

    # Check overall coverage
    result = verify_enrichment_coverage(season=None)

    if result["odds_coverage_pct"] < 50:
        logger.warning(
            "\n⚠️  WARNING: Low Vegas lines coverage. Consider running enrichment job."
        )
    else:
        logger.info("\n✓ Vegas lines coverage looks good!")

    if result["weather_coverage_pct"] < 50:
        logger.warning(
            "\n⚠️  WARNING: Low weather data coverage. Consider running enrichment job."
        )
    else:
        logger.info("\n✓ Weather data coverage looks good!")


if __name__ == "__main__":
    main()





