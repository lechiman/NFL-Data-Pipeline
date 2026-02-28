"""Normalizers for transforming raw data into database schema format."""
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
from worker.utils.logging_utils import setup_logger


logger = setup_logger("transform.normalizers")


def normalize_team(raw_team: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize team data to match database schema.
    
    Input: Raw team data from provider
    Output: Dict matching teams table schema
    """
    now = datetime.utcnow()
    
    normalized = {
        "team_id": int(raw_team["team_id"]),
        "name": str(raw_team["name"]).strip(),
        "abbr": str(raw_team["abbr"]).strip().upper(),
        "conference": raw_team.get("conference"),
        "division": raw_team.get("division"),
        "created_at": now,
        "updated_at": now,
    }
    
    return normalized


def normalize_player(raw_player: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize player data to match database schema.
    
    Input: Raw player data from provider
    Output: Dict matching players table schema
    """
    now = datetime.utcnow()
    
    normalized = {
        "player_id": int(raw_player["player_id"]),
        "team_id": int(raw_player["team_id"]) if raw_player.get("team_id") else None,
        "position": str(raw_player["position"]).strip().upper(),
        "name": str(raw_player["name"]).strip(),
        "age": int(raw_player["age"]) if raw_player.get("age") else None,
        "height": int(raw_player["height"]) if raw_player.get("height") else None,
        "weight": int(raw_player["weight"]) if raw_player.get("weight") else None,
        "rookie_year": int(raw_player["rookie_year"]) if raw_player.get("rookie_year") else None,
        "status": raw_player.get("status", "Active"),
        "created_at": now,
        "updated_at": now,
    }
    
    return normalized


def normalize_game(raw_game: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize game data to match database schema.
    
    Input: Raw game data from provider
    Output: Dict matching games table schema
    """
    now = datetime.utcnow()
    
    # Handle datetime conversion
    kickoff = raw_game["kickoff_datetime"]
    if isinstance(kickoff, str):
        kickoff = datetime.fromisoformat(kickoff)
    elif not isinstance(kickoff, datetime):
        kickoff = datetime.fromtimestamp(float(kickoff))
    
    normalized = {
        "game_id": int(raw_game["game_id"]),
        "season": int(raw_game["season"]),
        "week": int(raw_game["week"]),
        "kickoff_datetime": kickoff,
        "home_team_id": int(raw_game["home_team_id"]),
        "away_team_id": int(raw_game["away_team_id"]),
        "venue": raw_game.get("venue"),
        "weather_json": raw_game.get("weather_json"),
        "created_at": now,
        "updated_at": now,
    }
    
    return normalized


def normalize_team_game_stats(raw_stats: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize team game stats to match database schema.
    
    Input: Raw team game stats from provider
    Output: Dict matching team_game_stats table schema
    """
    now = datetime.utcnow()
    
    # Helper to convert to int/float/None
    def to_int(val):
        return int(val) if val is not None else None
    
    def to_float(val):
        return float(val) if val is not None else None
    
    normalized = {
        "game_id": int(raw_stats["game_id"]),
        "team_id": int(raw_stats["team_id"]),
        "points": to_int(raw_stats.get("points")),
        "plays": to_int(raw_stats.get("plays")),
        "pass_attempts": to_int(raw_stats.get("pass_attempts")),
        "rush_attempts": to_int(raw_stats.get("rush_attempts")),
        "yards": to_int(raw_stats.get("yards")),
        "turnovers": to_int(raw_stats.get("turnovers")),
        "pace": to_float(raw_stats.get("pace")),
        "pass_rate": to_float(raw_stats.get("pass_rate")),
        "red_zone_trips": to_int(raw_stats.get("red_zone_trips")),
        "red_zone_conversions": to_int(raw_stats.get("red_zone_conversions")),
        "third_down_attempts": to_int(raw_stats.get("third_down_attempts")),
        "third_down_conversions": to_int(raw_stats.get("third_down_conversions")),
        "fourth_down_attempts": to_int(raw_stats.get("fourth_down_attempts")),
        "fourth_down_conversions": to_int(raw_stats.get("fourth_down_conversions")),
        "time_of_possession": to_int(raw_stats.get("time_of_possession")),
        "penalties": to_int(raw_stats.get("penalties")),
        "penalty_yards": to_int(raw_stats.get("penalty_yards")),
        "sacks_allowed": to_int(raw_stats.get("sacks_allowed")),
        "fumbles": to_int(raw_stats.get("fumbles")),
        "interceptions_thrown": to_int(raw_stats.get("interceptions_thrown")),
        "created_at": now,
        "updated_at": now,
    }
    
    return normalized


def normalize_player_game_stats(raw_stats: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize player game stats to match database schema.
    
    Input: Raw player game stats from provider
    Output: Dict matching player_game_stats table schema
    """
    now = datetime.utcnow()
    
    # Helper functions
    def to_int(val):
        return int(val) if val is not None else None
    
    def to_float(val):
        return float(val) if val is not None else None
    
    normalized = {
        "game_id": int(raw_stats["game_id"]),
        "player_id": int(raw_stats["player_id"]),
        "team_id": int(raw_stats["team_id"]),
        
        # General
        "snap_share": to_float(raw_stats.get("snap_share")),
        
        # Receiving
        "routes": to_int(raw_stats.get("routes")),
        "targets": to_int(raw_stats.get("targets")),
        "receptions": to_int(raw_stats.get("receptions")),
        "rec_yards": to_int(raw_stats.get("rec_yards")),
        "rec_td": to_int(raw_stats.get("rec_td")),
        "rec_first_downs": to_int(raw_stats.get("rec_first_downs")),
        "rec_fumbles": to_int(raw_stats.get("rec_fumbles")),
        "yards_after_catch": to_int(raw_stats.get("yards_after_catch")),
        
        # Rushing
        "carries": to_int(raw_stats.get("carries")),
        "rush_yards": to_int(raw_stats.get("rush_yards")),
        "rush_td": to_int(raw_stats.get("rush_td")),
        "rush_first_downs": to_int(raw_stats.get("rush_first_downs")),
        "rush_fumbles": to_int(raw_stats.get("rush_fumbles")),
        
        # Passing
        "pass_att": to_int(raw_stats.get("pass_att")),
        "pass_cmp": to_int(raw_stats.get("pass_cmp")),
        "pass_yards": to_int(raw_stats.get("pass_yards")),
        "pass_td": to_int(raw_stats.get("pass_td")),
        "ints": to_int(raw_stats.get("ints")),
        "sacks": to_int(raw_stats.get("sacks")),
        "sack_yards": to_int(raw_stats.get("sack_yards")),
        "air_yards": to_int(raw_stats.get("air_yards")),
        "yards_after_contact": to_int(raw_stats.get("yards_after_contact")),
        
        # Red zone
        "red_zone_touches": to_int(raw_stats.get("red_zone_touches")),
        "red_zone_targets": to_int(raw_stats.get("red_zone_targets")),
        "red_zone_carries": to_int(raw_stats.get("red_zone_carries")),
        
        # Fantasy
        "fantasy_points_ppr": to_float(raw_stats.get("fantasy_points_ppr")),
        "fantasy_points_half_ppr": to_float(raw_stats.get("fantasy_points_half_ppr")),
        "fantasy_points_standard": to_float(raw_stats.get("fantasy_points_standard")),
        
        "created_at": now,
        "updated_at": now,
    }
    
    return normalized


def normalize_batch(
    raw_data: List[Dict[str, Any]],
    normalizer_func
) -> List[Dict[str, Any]]:
    """
    Normalize a batch of records using the specified normalizer function.
    
    Args:
        raw_data: List of raw data dictionaries
        normalizer_func: Function to normalize each record
    
    Returns:
        List of normalized dictionaries
    """
    normalized_data = []
    errors = []
    
    for i, raw_record in enumerate(raw_data):
        try:
            normalized = normalizer_func(raw_record)
            normalized_data.append(normalized)
        except Exception as e:
            logger.error(f"Error normalizing record {i}: {e}")
            logger.error(f"Raw record: {raw_record}")
            errors.append((i, str(e)))
    
    if errors:
        logger.warning(f"Failed to normalize {len(errors)}/{len(raw_data)} records")
    
    return normalized_data

