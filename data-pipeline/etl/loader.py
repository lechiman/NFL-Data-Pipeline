"""Loader for idempotent data loading into database."""

import logging
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from worker.utils.db_utils import bulk_upsert
from worker.utils.logging_utils import setup_logger

logger = setup_logger("load.loader")


class Loader:
    """
    Loader handles idempotent data loading into the database.
    Uses upsert operations to ensure reruns produce identical results.
    """

    def __init__(self, session: Session):
        self.session = session

    def load_teams(self, teams: List[Dict[str, Any]]) -> int:
        """
        Load team data with upsert.

        Args:
            teams: List of normalized team dictionaries

        Returns:
            Number of rows affected
        """
        if not teams:
            logger.warning("No teams to load")
            return 0

        logger.info(f"Loading {len(teams)} teams")

        rowcount = bulk_upsert(
            table_name="teams",
            data=teams,
            unique_columns=["team_id"],
            session=self.session,
        )

        logger.info(f"Loaded {rowcount} teams")
        return rowcount

    def load_players(self, players: List[Dict[str, Any]]) -> int:
        """
        Load player data with upsert.

        Args:
            players: List of normalized player dictionaries

        Returns:
            Number of rows affected
        """
        if not players:
            logger.warning("No players to load")
            return 0

        logger.info(f"Loading {len(players)} players")

        rowcount = bulk_upsert(
            table_name="players",
            data=players,
            unique_columns=["player_id"],
            session=self.session,
        )

        logger.info(f"Loaded {rowcount} players")
        return rowcount

    def load_games(self, games: List[Dict[str, Any]]) -> int:
        """
        Load game data with upsert.

        Args:
            games: List of normalized game dictionaries

        Returns:
            Number of rows affected
        """
        if not games:
            logger.warning("No games to load")
            return 0

        logger.info(f"Loading {len(games)} games")

        rowcount = bulk_upsert(
            table_name="games",
            data=games,
            unique_columns=["game_id"],
            session=self.session,
        )

        logger.info(f"Loaded {rowcount} games")
        return rowcount

    def load_team_game_stats(self, stats: List[Dict[str, Any]]) -> int:
        """
        Load team game stats with upsert.

        Args:
            stats: List of normalized team game stats dictionaries

        Returns:
            Number of rows affected
        """
        if not stats:
            logger.warning("No team game stats to load")
            return 0

        logger.info(f"Loading {len(stats)} team game stats records")

        rowcount = bulk_upsert(
            table_name="team_game_stats",
            data=stats,
            unique_columns=["game_id", "team_id"],
            session=self.session,
        )

        logger.info(f"Loaded {rowcount} team game stats records")
        return rowcount

    def load_player_game_stats(self, stats: List[Dict[str, Any]]) -> int:
        """
        Load player game stats with upsert.

        Args:
            stats: List of normalized player game stats dictionaries

        Returns:
            Number of rows affected
        """
        if not stats:
            logger.warning("No player game stats to load")
            return 0

        logger.info(f"Loading {len(stats)} player game stats records")

        rowcount = bulk_upsert(
            table_name="player_game_stats",
            data=stats,
            unique_columns=["game_id", "player_id"],
            session=self.session,
        )

        logger.info(f"Loaded {rowcount} player game stats records")
        return rowcount
