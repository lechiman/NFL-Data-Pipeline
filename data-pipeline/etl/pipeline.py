"""Main ETL pipeline orchestration."""
from typing import List, Optional
import logging
from datetime import datetime

from worker.config import Config
from worker.providers.base import BaseProvider
from worker.extract.extractor import Extractor
from worker.transform.normalizers import (
    normalize_batch,
    normalize_team,
    normalize_player,
    normalize_game,
    normalize_team_game_stats,
    normalize_player_game_stats,
)
from worker.load.loader import Loader
from worker.validate.validators import validate_data_quality, all_validations_passed
from worker.utils.db_utils import get_db_session, count_table_rows
from worker.utils.ingestion_logger import IngestionLogger
from worker.utils.logging_utils import setup_logger, log_job_start, log_job_end
from worker.utils.rate_limiter import RateLimiter


class ETLPipeline:
    """
    Main ETL pipeline orchestrator.
    
    Coordinates extract, transform, load, and validation steps.
    Logs all operations to the ingestion_log table.
    """
    
    def __init__(self, provider: BaseProvider):
        self.provider = provider
        self.extractor = Extractor(provider, RateLimiter())
        self.logger = setup_logger("etl_pipeline")
    
    def run_teams_etl(self, season: int) -> dict:
        """
        Run ETL for teams data.
        
        Returns:
            dict with results (success, items_loaded, etc.)
        """
        job_name = f"teams_etl_season_{season}"
        log_job_start(self.logger, job_name, season=season)
        
        with get_db_session() as session:
            ingestion_logger = IngestionLogger(session, f"teams_{season}")
            ingestion_logger.start(f"ETL for teams, season {season}")
            
            try:
                # Extract
                raw_teams = self.extractor.extract_teams(season)
                
                # Transform
                teams = normalize_batch(raw_teams, normalize_team)
                
                # Validate
                validations = validate_data_quality(
                    teams,
                    required_fields=["team_id", "name", "abbr"],
                    unique_keys=["team_id"],
                    data_type="teams"
                )
                
                if not all_validations_passed(validations):
                    raise ValueError("Team data validation failed")
                
                # Load
                loader = Loader(session)
                rows_affected = loader.load_teams(teams)
                
                # Log success
                ingestion_logger.success(rows_affected)
                log_job_end(self.logger, job_name, True, rows_affected=rows_affected)
                
                return {"success": True, "items_loaded": rows_affected}
                
            except Exception as e:
                self.logger.error(f"Error in teams ETL: {e}")
                ingestion_logger.failure(str(e))
                log_job_end(self.logger, job_name, False, error=str(e))
                return {"success": False, "error": str(e)}
    
    def run_players_etl(self, season: int) -> dict:
        """Run ETL for players data."""
        job_name = f"players_etl_season_{season}"
        log_job_start(self.logger, job_name, season=season)
        
        with get_db_session() as session:
            ingestion_logger = IngestionLogger(session, f"players_{season}")
            ingestion_logger.start(f"ETL for players, season {season}")
            
            try:
                # Extract
                raw_players = self.extractor.extract_players(season)
                
                # Transform
                players = normalize_batch(raw_players, normalize_player)
                
                # Validate
                validations = validate_data_quality(
                    players,
                    required_fields=["player_id", "name", "position"],
                    unique_keys=["player_id"],
                    data_type="players"
                )
                
                if not all_validations_passed(validations):
                    raise ValueError("Player data validation failed")
                
                # Load
                loader = Loader(session)
                rows_affected = loader.load_players(players)
                
                # Log success
                ingestion_logger.success(rows_affected)
                log_job_end(self.logger, job_name, True, rows_affected=rows_affected)
                
                return {"success": True, "items_loaded": rows_affected}
                
            except Exception as e:
                self.logger.error(f"Error in players ETL: {e}")
                ingestion_logger.failure(str(e))
                log_job_end(self.logger, job_name, False, error=str(e))
                return {"success": False, "error": str(e)}
    
    def run_schedule_etl(self, season: int, week: Optional[int] = None) -> dict:
        """Run ETL for schedule/games data."""
        week_str = f"week_{week}" if week else "all_weeks"
        job_name = f"schedule_etl_season_{season}_{week_str}"
        log_job_start(self.logger, job_name, season=season, week=week)
        
        with get_db_session() as session:
            ingestion_logger = IngestionLogger(session, f"schedule_{season}_{week_str}")
            ingestion_logger.start(f"ETL for schedule, season {season}, week {week}")
            
            try:
                # Extract
                raw_games = self.extractor.extract_schedule(season, week)
                
                # Transform
                games = normalize_batch(raw_games, normalize_game)
                
                # Validate
                validations = validate_data_quality(
                    games,
                    required_fields=["game_id", "season", "week", "kickoff_datetime"],
                    unique_keys=["game_id"],
                    data_type="games"
                )
                
                if not all_validations_passed(validations):
                    raise ValueError("Game data validation failed")
                
                # Load
                loader = Loader(session)
                rows_affected = loader.load_games(games)
                
                # Log success
                ingestion_logger.success(rows_affected)
                log_job_end(self.logger, job_name, True, rows_affected=rows_affected)
                
                return {"success": True, "items_loaded": rows_affected}
                
            except Exception as e:
                self.logger.error(f"Error in schedule ETL: {e}")
                ingestion_logger.failure(str(e))
                log_job_end(self.logger, job_name, False, error=str(e))
                return {"success": False, "error": str(e)}
    
    def run_team_stats_etl(self, season: int, week: Optional[int] = None) -> dict:
        """Run ETL for team game stats."""
        week_str = f"week_{week}" if week else "all_weeks"
        job_name = f"team_stats_etl_season_{season}_{week_str}"
        log_job_start(self.logger, job_name, season=season, week=week)
        
        with get_db_session() as session:
            ingestion_logger = IngestionLogger(session, f"team_stats_{season}_{week_str}")
            ingestion_logger.start(f"ETL for team stats, season {season}, week {week}")
            
            try:
                # Extract
                raw_stats = self.extractor.extract_team_game_stats(season, week)
                
                # Transform
                stats = normalize_batch(raw_stats, normalize_team_game_stats)
                
                # Validate
                validations = validate_data_quality(
                    stats,
                    required_fields=["game_id", "team_id"],
                    unique_keys=["game_id", "team_id"],
                    data_type="team_game_stats"
                )
                
                if not all_validations_passed(validations):
                    raise ValueError("Team stats validation failed")
                
                # Load
                loader = Loader(session)
                rows_affected = loader.load_team_game_stats(stats)
                
                # Log success
                ingestion_logger.success(rows_affected)
                log_job_end(self.logger, job_name, True, rows_affected=rows_affected)
                
                return {"success": True, "items_loaded": rows_affected}
                
            except Exception as e:
                self.logger.error(f"Error in team stats ETL: {e}")
                ingestion_logger.failure(str(e))
                log_job_end(self.logger, job_name, False, error=str(e))
                return {"success": False, "error": str(e)}
    
    def run_player_stats_etl(
        self,
        season: int,
        week: Optional[int] = None,
        position: Optional[str] = None
    ) -> dict:
        """Run ETL for player game stats."""
        week_str = f"week_{week}" if week else "all_weeks"
        pos_str = f"_{position}" if position else ""
        job_name = f"player_stats_etl_season_{season}_{week_str}{pos_str}"
        log_job_start(self.logger, job_name, season=season, week=week, position=position)
        
        with get_db_session() as session:
            ingestion_logger = IngestionLogger(
                session,
                f"player_stats_{season}_{week_str}{pos_str}"
            )
            ingestion_logger.start(
                f"ETL for player stats, season {season}, week {week}, position {position}"
            )
            
            try:
                # Extract
                raw_stats = self.extractor.extract_player_game_stats(season, week, position)
                
                # Transform
                stats = normalize_batch(raw_stats, normalize_player_game_stats)
                
                # Validate
                validations = validate_data_quality(
                    stats,
                    required_fields=["game_id", "player_id", "team_id"],
                    unique_keys=["game_id", "player_id"],
                    data_type="player_game_stats"
                )
                
                if not all_validations_passed(validations):
                    raise ValueError("Player stats validation failed")
                
                # Load
                loader = Loader(session)
                rows_affected = loader.load_player_game_stats(stats)
                
                # Log success
                ingestion_logger.success(rows_affected)
                log_job_end(self.logger, job_name, True, rows_affected=rows_affected)
                
                return {"success": True, "items_loaded": rows_affected}
                
            except Exception as e:
                self.logger.error(f"Error in player stats ETL: {e}")
                ingestion_logger.failure(str(e))
                log_job_end(self.logger, job_name, False, error=str(e))
                return {"success": False, "error": str(e)}
    
    def run_full_season_etl(self, season: int) -> dict:
        """
        Run complete ETL for a full season.
        
        This runs all ETL jobs in the correct order:
        1. Teams
        2. Players
        3. Schedule
        4. Team stats
        5. Player stats
        """
        self.logger.info(f"{'='*80}")
        self.logger.info(f"Starting FULL SEASON ETL for {season}")
        self.logger.info(f"{'='*80}")
        
        results = {}
        
        # 1. Teams
        results["teams"] = self.run_teams_etl(season)
        if not results["teams"]["success"]:
            return {"success": False, "failed_at": "teams", "results": results}
        
        # 2. Players
        results["players"] = self.run_players_etl(season)
        if not results["players"]["success"]:
            return {"success": False, "failed_at": "players", "results": results}
        
        # 3. Schedule
        results["schedule"] = self.run_schedule_etl(season)
        if not results["schedule"]["success"]:
            return {"success": False, "failed_at": "schedule", "results": results}
        
        # 4. Team stats
        results["team_stats"] = self.run_team_stats_etl(season)
        if not results["team_stats"]["success"]:
            return {"success": False, "failed_at": "team_stats", "results": results}
        
        # 5. Player stats (by position for better rate limiting)
        player_stats_results = []
        for position in ["QB", "RB", "WR", "TE"]:
            result = self.run_player_stats_etl(season, position=position)
            player_stats_results.append(result)
            if not result["success"]:
                results["player_stats"] = {"success": False, "position": position}
                return {"success": False, "failed_at": f"player_stats_{position}", "results": results}
        
        total_player_stats = sum(r["items_loaded"] for r in player_stats_results)
        results["player_stats"] = {"success": True, "items_loaded": total_player_stats}
        
        self.logger.info(f"{'='*80}")
        self.logger.info(f"FULL SEASON ETL COMPLETED for {season}")
        self.logger.info(f"Teams: {results['teams']['items_loaded']}")
        self.logger.info(f"Players: {results['players']['items_loaded']}")
        self.logger.info(f"Games: {results['schedule']['items_loaded']}")
        self.logger.info(f"Team Stats: {results['team_stats']['items_loaded']}")
        self.logger.info(f"Player Stats: {results['player_stats']['items_loaded']}")
        self.logger.info(f"{'='*80}")
        
        return {"success": True, "results": results}

