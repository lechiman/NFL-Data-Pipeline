"""NextGen Stats provider using nfl_data_py library.

This provider uses the community-maintained nfl_data_py library to access
NextGen Stats data. This is more reliable than web scraping since the library
maintainers handle the complexity of extracting data from NFL's dynamic websites.

Installation:
    pip install nfl-data-py

Documentation:
    https://github.com/cooperdff/nfl_data_py
"""

import logging
from typing import Any, Dict, List, Optional

import pandas as pd

try:
    import nfl_data_py as nfl

    NFL_DATA_AVAILABLE = True
except ImportError:
    NFL_DATA_AVAILABLE = False
    logging.warning("nfl_data_py not installed. Run: pip install nfl-data-py")

logger = logging.getLogger(__name__)


class NextGenNFLDataProvider:
    """
    NextGen Stats provider using nfl_data_py library.

    This provider retrieves NextGen Stats including:
    - Receiving stats (routes, air yards, YAC, separation)
    - Rushing stats (efficiency, yards over expected)
    - Passing stats (time to throw, completion probability)

    Note: nfl_data_py aggregates data and may not have week-by-week granularity.
    """

    def __init__(self):
        """Initialize NextGen provider with nfl_data_py."""
        if not NFL_DATA_AVAILABLE:
            raise ImportError(
                "nfl_data_py is required. Install with: pip install nfl-data-py"
            )

        logger.info("NextGen provider initialized (nfl_data_py mode)")

    def get_receiving_nextgen_stats(
        self, season: int, week: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get NextGen receiving stats.

        Args:
            season: NFL season year (e.g., 2024)
            week: Week number (may not be supported - returns season data)

        Returns:
            List of receiving stat dictionaries
        """
        try:
            # Import NextGen Stats from nfl_data_py
            # Note: This returns season-level data, not week-by-week
            df = nfl.import_ngs_data(stat_type="receiving", years=[season])

            if df is None or df.empty:
                logger.warning(f"No NextGen receiving data for {season}")
                return []

            # Filter by week if specified (week=0 means season totals)
            if week is not None:
                df = df[df["week"] == week]
            else:
                # Get season totals (week=0)
                df = df[df["week"] == 0]

            # Convert DataFrame to list of dicts
            stats = []
            for _, row in df.iterrows():
                # Calculate total air yards and YAC from averages
                targets = int(row["targets"]) if pd.notna(row["targets"]) else 0
                receptions = (
                    int(row["receptions"]) if pd.notna(row["receptions"]) else 0
                )
                avg_air_yards = (
                    float(row["avg_intended_air_yards"])
                    if pd.notna(row["avg_intended_air_yards"])
                    else 0.0
                )
                avg_yac = float(row["avg_yac"]) if pd.notna(row["avg_yac"]) else 0.0

                stats.append(
                    {
                        "player_id": 0,  # Will need matching
                        "player_name": row["player_display_name"],
                        "team_abbr": row["team_abbr"],
                        "routes": 0,  # Not available in nfl_data_py NGS data
                        "targets": targets,
                        "receptions": receptions,
                        "rec_yards": int(row["yards"]) if pd.notna(row["yards"]) else 0,
                        "air_yards": int(avg_air_yards * targets) if targets > 0 else 0,
                        "yards_after_catch": int(avg_yac * receptions)
                        if receptions > 0
                        else 0,
                        "avg_separation": float(row["avg_separation"])
                        if pd.notna(row["avg_separation"])
                        else 0.0,
                        "avg_cushion": float(row["avg_cushion"])
                        if pd.notna(row["avg_cushion"])
                        else 0.0,
                        "completion_prob": float(row["catch_percentage"])
                        if pd.notna(row["catch_percentage"])
                        else 0.0,
                    }
                )

            logger.info(
                f"Fetched {len(stats)} NextGen receiving stats for {season} week {week or 'season'}"
            )
            return stats

        except Exception as e:
            logger.error(f"Error fetching NextGen receiving stats: {e}")
            return []

    def get_rushing_nextgen_stats(
        self, season: int, week: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get NextGen rushing stats.

        Args:
            season: NFL season year (e.g., 2024)
            week: Week number (may not be supported - returns season data)

        Returns:
            List of rushing stat dictionaries
        """
        try:
            # Import NextGen Stats from nfl_data_py
            df = nfl.import_ngs_data(stat_type="rushing", years=[season])

            if df is None or df.empty:
                logger.warning(f"No NextGen rushing data for {season}")
                return []

            # Filter by week if specified (week=0 means season totals)
            if week is not None:
                df = df[df["week"] == week]
            else:
                # Get season totals (week=0)
                df = df[df["week"] == 0]

            # Convert DataFrame to list of dicts
            stats = []
            for _, row in df.iterrows():
                stats.append(
                    {
                        "player_id": 0,  # Will need matching
                        "player_name": row["player_display_name"],
                        "team_abbr": row["team_abbr"],
                        "carries": int(row["rush_attempts"])
                        if pd.notna(row["rush_attempts"])
                        else 0,
                        "rush_yards": int(row["rush_yards"])
                        if pd.notna(row["rush_yards"])
                        else 0,
                        "rush_td": int(row["rush_touchdowns"])
                        if pd.notna(row["rush_touchdowns"])
                        else 0,
                        "yards_after_contact": 0,  # Not available in nfl_data_py NGS
                        "avg_time_behind_los": float(row["avg_time_to_los"])
                        if pd.notna(row["avg_time_to_los"])
                        else 0.0,
                        "expected_yards": 0,  # Not directly available
                        "yards_over_expected": 0,  # Not directly available - efficiency is similar
                        "efficiency": float(row["efficiency"])
                        if pd.notna(row["efficiency"])
                        else 0.0,
                    }
                )

            logger.info(
                f"Fetched {len(stats)} NextGen rushing stats for {season} week {week or 'season'}"
            )
            return stats

        except Exception as e:
            logger.error(f"Error fetching NextGen rushing stats: {e}")
            return []

    def get_snap_counts(
        self, season: int, week: Optional[int] = None
    ) -> Dict[int, Dict[str, Any]]:
        """
        Get snap counts (not available in nfl_data_py NextGen stats).

        Returns empty dict. Use ESPN or PFR provider for snap counts.
        """
        logger.info("Snap counts not available in nfl_data_py NextGen stats")
        logger.info("Consider using ESPN or Pro Football Reference for snap counts")
        return {}

    def get_all_nextgen_data(
        self, season: int, week: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Get all NextGen data (season-level).

        Args:
            season: NFL season year
            week: Week number (ignored, returns season data)

        Returns:
            Dictionary with NextGen stats
        """
        logger.info(f"Fetching all NextGen data for {season} (season totals)")

        receiving_stats = self.get_receiving_nextgen_stats(season, week)
        rushing_stats = self.get_rushing_nextgen_stats(season, week)
        snap_counts = self.get_snap_counts(season, week)

        return {
            "snap_counts": snap_counts,
            "receiving": receiving_stats,
            "rushing": rushing_stats,
        }

    @property
    def provider_name(self) -> str:
        """Return provider name."""
        return "NFL NextGen Stats (nfl_data_py)"


# Convenience function for testing
if __name__ == "__main__":
    provider = NextGenNFLDataProvider()

    season = 2024
    print(f"\nTesting NextGen provider (nfl_data_py) for {season}")
    print("=" * 60)

    # Test receiving
    receiving = provider.get_receiving_nextgen_stats(season)
    print(f"\n✓ Receiving stats: {len(receiving)} players")
    if receiving:
        print(
            f"  Sample: {receiving[0]['player_name']} - {receiving[0]['routes']} routes"
        )

    # Test rushing
    rushing = provider.get_rushing_nextgen_stats(season)
    print(f"✓ Rushing stats: {len(rushing)} players")
    if rushing:
        print(
            f"  Sample: {rushing[0]['player_name']} - {rushing[0]['carries']} carries"
        )

    print("\n" + "=" * 60)
    print("✅ Test complete!")
