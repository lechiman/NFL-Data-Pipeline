"""Compute opponent strength metrics (Defense vs Position)."""
import sys
from pathlib import Path
from typing import Dict, Any, Optional

# Add API path
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import text
from sqlalchemy.orm import Session


def compute_dvp_rankings(season: int, week: int, session: Session) -> Dict[str, Dict[str, int]]:
    """
    Compute Defense vs Position (DVP) rankings.
    
    Returns rankings of defenses by how many yards/TDs they allow to each position.
    Lower rank = tougher defense (allows fewer yards/TDs).
    
    Args:
        season: Season year
        week: Week number (compute through this week)
        session: Database session
    
    Returns:
        Dict[team_id][position] = {
            'yards_rank': int,
            'td_rank': int,
            'fantasy_rank': int
        }
    """
    # Get yards allowed by defense to each position
    query = text("""
        WITH defense_stats AS (
            SELECT 
                g.away_team_id as defense_team_id,
                p.position,
                AVG(pgs.rec_yards + COALESCE(pgs.rush_yards, 0)) as avg_yards_allowed,
                AVG(COALESCE(pgs.rec_td, 0) + COALESCE(pgs.rush_td, 0)) as avg_td_allowed,
                AVG(pgs.fantasy_points_ppr) as avg_fantasy_allowed
            FROM player_game_stats pgs
            JOIN games g ON pgs.game_id = g.game_id
            JOIN players p ON pgs.player_id = p.player_id
            WHERE g.season = :season
                AND g.week < :week
                AND p.position IN ('QB', 'RB', 'WR', 'TE')
            GROUP BY g.away_team_id, p.position
            
            UNION ALL
            
            SELECT 
                g.home_team_id as defense_team_id,
                p.position,
                AVG(pgs.rec_yards + COALESCE(pgs.rush_yards, 0)) as avg_yards_allowed,
                AVG(COALESCE(pgs.rec_td, 0) + COALESCE(pgs.rush_td, 0)) as avg_td_allowed,
                AVG(pgs.fantasy_points_ppr) as avg_fantasy_allowed
            FROM player_game_stats pgs
            JOIN games g ON pgs.game_id = g.game_id
            JOIN players p ON pgs.player_id = p.player_id
            WHERE g.season = :season
                AND g.week < :week
                AND p.position IN ('QB', 'RB', 'WR', 'TE')
            GROUP BY g.home_team_id, p.position
        ),
        aggregated AS (
            SELECT 
                defense_team_id,
                position,
                AVG(avg_yards_allowed) as yards_allowed,
                AVG(avg_td_allowed) as td_allowed,
                AVG(avg_fantasy_allowed) as fantasy_allowed
            FROM defense_stats
            GROUP BY defense_team_id, position
        )
        SELECT 
            defense_team_id,
            position,
            RANK() OVER (PARTITION BY position ORDER BY yards_allowed ASC) as yards_rank,
            RANK() OVER (PARTITION BY position ORDER BY td_allowed ASC) as td_rank,
            RANK() OVER (PARTITION BY position ORDER BY fantasy_allowed ASC) as fantasy_rank
        FROM aggregated
    """)
    
    result = session.execute(query, {"season": season, "week": week})
    
    # Organize results
    rankings = {}
    for row in result:
        team_id = row.defense_team_id
        position = row.position
        
        if team_id not in rankings:
            rankings[team_id] = {}
        
        rankings[team_id][position] = {
            "yards_rank": row.yards_rank,
            "td_rank": row.td_rank,
            "fantasy_rank": row.fantasy_rank,
        }
    
    return rankings


def get_opponent_dvp(
    game_id: int,
    player_team_id: int,
    position: str,
    season: int,
    week: int,
    session: Session
) -> Dict[str, int]:
    """
    Get opponent defense ranking vs player's position.
    
    Args:
        game_id: Game ID
        player_team_id: Player's team ID
        position: Player position (QB, RB, WR, TE)
        season: Season
        week: Week
        session: Database session
    
    Returns:
        Dictionary with opponent DVP ranks
    """
    # Get opponent team ID
    query = text("""
        SELECT 
            CASE 
                WHEN home_team_id = :team_id THEN away_team_id
                ELSE home_team_id
            END as opponent_team_id
        FROM games
        WHERE game_id = :game_id
    """)
    
    result = session.execute(query, {"game_id": game_id, "team_id": player_team_id}).fetchone()
    
    if not result:
        return {}
    
    opponent_team_id = result.opponent_team_id
    
    # Get DVP rankings
    all_rankings = compute_dvp_rankings(season, week, session)
    
    if opponent_team_id in all_rankings and position in all_rankings[opponent_team_id]:
        dvp = all_rankings[opponent_team_id][position]
        return {
            "opponent_dvp_yards_rank": dvp["yards_rank"],
            "opponent_dvp_td_rank": dvp["td_rank"],
            "opponent_dvp_fantasy_rank": dvp["fantasy_rank"],
        }
    
    return {}

