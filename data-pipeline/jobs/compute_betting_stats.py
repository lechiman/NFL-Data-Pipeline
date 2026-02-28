"""Compute betting statistics for all players."""
import sys
from pathlib import Path

# Add paths
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from worker.utils.db_utils import get_db_session
from worker.utils.logging_utils import setup_logger
from sqlalchemy import text

logger = setup_logger("compute_betting_stats", log_file="betting_stats.log")


def compute_betting_stats_for_player(session, player_id: int, season: int):
    """Compute betting statistics for a single player in a season."""
    
    # Get all games for this player in this season
    query = text("""
        SELECT 
            pgs.rec_yards,
            pgs.receptions,
            pgs.rush_yards,
            pgs.rec_td,
            pgs.rush_td,
            pgs.fantasy_points_ppr,
            pgs.pass_yards,
            pgs.pass_td,
            pgs.pass_cmp,
            pgs.ints,
            pgs.carries,
            pgs.pass_att
        FROM player_game_stats pgs
        JOIN games g ON pgs.game_id = g.game_id
        WHERE pgs.player_id = :player_id
            AND g.season = :season
            AND pgs.fantasy_points_ppr IS NOT NULL
    """)
    
    games = session.execute(query, {"player_id": player_id, "season": season}).fetchall()
    
    if not games or len(games) == 0:
        return None
    
    games_played = len(games)
    
    # ===== PASSING PROPS =====
    pass_yards_over_150 = sum(1 for g in games if (g.pass_yards or 0) >= 150) / games_played * 100
    pass_yards_over_200 = sum(1 for g in games if (g.pass_yards or 0) >= 200) / games_played * 100
    pass_yards_over_220 = sum(1 for g in games if (g.pass_yards or 0) >= 220) / games_played * 100
    pass_yards_over_250 = sum(1 for g in games if (g.pass_yards or 0) >= 250) / games_played * 100
    pass_yards_over_300 = sum(1 for g in games if (g.pass_yards or 0) >= 300) / games_played * 100
    
    pass_td_1_plus = sum(1 for g in games if (g.pass_td or 0) >= 1) / games_played * 100
    pass_td_2_plus = sum(1 for g in games if (g.pass_td or 0) >= 2) / games_played * 100
    pass_td_3_plus = sum(1 for g in games if (g.pass_td or 0) >= 3) / games_played * 100
    
    pass_cmp_15_plus = sum(1 for g in games if (g.pass_cmp or 0) >= 15) / games_played * 100
    pass_cmp_20_plus = sum(1 for g in games if (g.pass_cmp or 0) >= 20) / games_played * 100
    pass_cmp_25_plus = sum(1 for g in games if (g.pass_cmp or 0) >= 25) / games_played * 100
    
    ints_0_5_plus = sum(1 for g in games if (g.ints or 0) >= 1) / games_played * 100
    ints_1_plus = sum(1 for g in games if (g.ints or 0) >= 1) / games_played * 100
    
    # ===== RUSHING PROPS =====
    rush_yards_over_25 = sum(1 for g in games if (g.rush_yards or 0) >= 25) / games_played * 100
    rush_yards_over_50 = sum(1 for g in games if (g.rush_yards or 0) >= 50) / games_played * 100
    rush_yards_over_60 = sum(1 for g in games if (g.rush_yards or 0) >= 60) / games_played * 100
    rush_yards_over_75 = sum(1 for g in games if (g.rush_yards or 0) >= 75) / games_played * 100
    rush_yards_over_100 = sum(1 for g in games if (g.rush_yards or 0) >= 100) / games_played * 100
    
    # ===== RECEIVING PROPS =====
    rec_yards_over_25 = sum(1 for g in games if (g.rec_yards or 0) >= 25) / games_played * 100
    rec_yards_over_50 = sum(1 for g in games if (g.rec_yards or 0) >= 50) / games_played * 100
    rec_yards_over_60 = sum(1 for g in games if (g.rec_yards or 0) >= 60) / games_played * 100
    rec_yards_over_75 = sum(1 for g in games if (g.rec_yards or 0) >= 75) / games_played * 100
    rec_yards_over_100 = sum(1 for g in games if (g.rec_yards or 0) >= 100) / games_played * 100
    
    receptions_over_3 = sum(1 for g in games if (g.receptions or 0) >= 3.5) / games_played * 100
    receptions_over_4 = sum(1 for g in games if (g.receptions or 0) >= 4.5) / games_played * 100
    receptions_over_5 = sum(1 for g in games if (g.receptions or 0) >= 5.5) / games_played * 100
    receptions_over_6 = sum(1 for g in games if (g.receptions or 0) >= 6.5) / games_played * 100
    receptions_over_7 = sum(1 for g in games if (g.receptions or 0) >= 7.5) / games_played * 100
    
    # ===== TD PROPS =====
    anytime_td = sum(1 for g in games if ((g.rec_td or 0) + (g.rush_td or 0)) >= 1) / games_played * 100
    two_plus_td = sum(1 for g in games if ((g.rec_td or 0) + (g.rush_td or 0)) >= 2) / games_played * 100
    
    # ===== COMBO PROPS =====
    # Rush + Rec Yards Combined
    rush_rec_combined = sum(1 for g in games if ((g.rush_yards or 0) + (g.rec_yards or 0)) >= 50) / games_played * 100
    
    # Pass + Rush Yards Combined (for dual-threat QBs)
    pass_rush_combined = sum(1 for g in games if ((g.pass_yards or 0) + (g.rush_yards or 0)) >= 200) / games_played * 100
    
    # Total TDs (all types)
    total_td_rate = sum(1 for g in games if ((g.pass_td or 0) + (g.rush_td or 0) + (g.rec_td or 0)) >= 1) / games_played * 100
    
    # Fantasy hit rates
    fantasy_over_10 = sum(1 for g in games if (g.fantasy_points_ppr or 0) >= 10) / games_played * 100
    fantasy_over_15 = sum(1 for g in games if (g.fantasy_points_ppr or 0) >= 15) / games_played * 100
    fantasy_over_20 = sum(1 for g in games if (g.fantasy_points_ppr or 0) >= 20) / games_played * 100
    
    # Averages
    avg_rec_yards = sum(g.rec_yards or 0 for g in games) / games_played
    avg_receptions = sum(g.receptions or 0 for g in games) / games_played
    avg_rush_yards = sum(g.rush_yards or 0 for g in games) / games_played
    avg_fantasy = sum(g.fantasy_points_ppr or 0 for g in games) / games_played
    avg_pass_yards = sum(g.pass_yards or 0 for g in games) / games_played
    avg_pass_completions = sum(g.pass_cmp or 0 for g in games) / games_played
    avg_pass_td = sum(g.pass_td or 0 for g in games) / games_played
    avg_interceptions = sum(g.ints or 0 for g in games) / games_played
    avg_rush_attempts = sum(g.carries or 0 for g in games) / games_played
    
    # Consistency score (coefficient of variation - lower is more consistent)
    fantasy_points = [g.fantasy_points_ppr or 0 for g in games]
    if avg_fantasy > 0:
        std_dev = (sum((x - avg_fantasy) ** 2 for x in fantasy_points) / games_played) ** 0.5
        consistency_score = 100 - min(std_dev / avg_fantasy * 100, 100)
    else:
        consistency_score = 0
    
    # Boom/bust rates
    boom_rate = sum(1 for g in games if (g.fantasy_points_ppr or 0) >= 20) / games_played * 100
    bust_rate = sum(1 for g in games if (g.fantasy_points_ppr or 0) < 5) / games_played * 100
    
    return {
        'player_id': player_id,
        'season': season,
        'games_played': games_played,
        # Passing props
        'pass_yards_over_150': round(pass_yards_over_150, 1),
        'pass_yards_over_200': round(pass_yards_over_200, 1),
        'pass_yards_over_220': round(pass_yards_over_220, 1),
        'pass_yards_over_250': round(pass_yards_over_250, 1),
        'pass_yards_over_300': round(pass_yards_over_300, 1),
        'pass_td_1_plus': round(pass_td_1_plus, 1),
        'pass_td_2_plus': round(pass_td_2_plus, 1),
        'pass_td_3_plus': round(pass_td_3_plus, 1),
        'pass_cmp_15_plus': round(pass_cmp_15_plus, 1),
        'pass_cmp_20_plus': round(pass_cmp_20_plus, 1),
        'pass_cmp_25_plus': round(pass_cmp_25_plus, 1),
        'ints_0_5_plus': round(ints_0_5_plus, 1),
        'ints_1_plus': round(ints_1_plus, 1),
        # Rushing props
        'rush_yards_over_25': round(rush_yards_over_25, 1),
        'rush_yards_over_50': round(rush_yards_over_50, 1),
        'rush_yards_over_60': round(rush_yards_over_60, 1),
        'rush_yards_over_75': round(rush_yards_over_75, 1),
        'rush_yards_over_100': round(rush_yards_over_100, 1),
        # Receiving props
        'rec_yards_over_25': round(rec_yards_over_25, 1),
        'rec_yards_over_50': round(rec_yards_over_50, 1),
        'rec_yards_over_60': round(rec_yards_over_60, 1),
        'rec_yards_over_75': round(rec_yards_over_75, 1),
        'rec_yards_over_100': round(rec_yards_over_100, 1),
        'receptions_over_3': round(receptions_over_3, 1),
        'receptions_over_4': round(receptions_over_4, 1),
        'receptions_over_5': round(receptions_over_5, 1),
        'receptions_over_6': round(receptions_over_6, 1),
        'receptions_over_7': round(receptions_over_7, 1),
        # TD props
        'anytime_td_rate': round(anytime_td, 1),
        'two_plus_td_rate': round(two_plus_td, 1),
        # Combo props
        'rush_rec_yards_combined': round(rush_rec_combined, 1),
        'pass_rush_yards_combined': round(pass_rush_combined, 1),
        'total_td_rate': round(total_td_rate, 1),
        # Fantasy props
        'fantasy_over_10_rate': round(fantasy_over_10, 1),
        'fantasy_over_15_rate': round(fantasy_over_15, 1),
        'fantasy_over_20_rate': round(fantasy_over_20, 1),
        # Averages
        'avg_rec_yards': round(avg_rec_yards, 1),
        'avg_receptions': round(avg_receptions, 1),
        'avg_rush_yards': round(avg_rush_yards, 1),
        'avg_rush_attempts': round(avg_rush_attempts, 1),
        'avg_fantasy_ppr': round(avg_fantasy, 1),
        'avg_pass_yards': round(avg_pass_yards, 1),
        'avg_pass_completions': round(avg_pass_completions, 1),
        'avg_pass_td': round(avg_pass_td, 1),
        'avg_interceptions': round(avg_interceptions, 1),
        # Consistency
        'consistency_score': round(consistency_score, 1),
        'boom_rate': round(boom_rate, 1),
        'bust_rate': round(bust_rate, 1),
    }


def main():
    """Compute betting stats for all players."""
    logger.info("Starting betting statistics computation")
    
    with get_db_session() as session:
        # Get all player-season combinations
        query = text("""
            SELECT DISTINCT pgs.player_id, g.season
            FROM player_game_stats pgs
            JOIN games g ON pgs.game_id = g.game_id
            WHERE pgs.fantasy_points_ppr IS NOT NULL
            ORDER BY g.season DESC, pgs.player_id
        """)
        
        player_seasons = session.execute(query).fetchall()
        logger.info(f"Found {len(player_seasons)} player-season combinations")
        
        total_computed = 0
        
        for player_id, season in player_seasons:
            try:
                stats = compute_betting_stats_for_player(session, player_id, season)
                
                if stats:
                    # Upsert the stats
                    upsert_query = text("""
                        INSERT INTO player_betting_stats (
                            player_id, season, games_played,
                            pass_yards_over_150, pass_yards_over_200, pass_yards_over_220, pass_yards_over_250, pass_yards_over_300,
                            pass_td_1_plus, pass_td_2_plus, pass_td_3_plus,
                            pass_cmp_15_plus, pass_cmp_20_plus, pass_cmp_25_plus,
                            ints_0_5_plus, ints_1_plus,
                            rush_yards_over_25, rush_yards_over_50, rush_yards_over_60, rush_yards_over_75, rush_yards_over_100,
                            rec_yards_over_25, rec_yards_over_50, rec_yards_over_60, rec_yards_over_75, rec_yards_over_100,
                            receptions_over_3, receptions_over_4, receptions_over_5, receptions_over_6, receptions_over_7,
                            anytime_td_rate, two_plus_td_rate,
                            rush_rec_yards_combined, pass_rush_yards_combined, total_td_rate,
                            fantasy_over_10_rate, fantasy_over_15_rate, fantasy_over_20_rate,
                            avg_rec_yards, avg_receptions, avg_rush_yards, avg_rush_attempts, avg_fantasy_ppr,
                            avg_pass_yards, avg_pass_completions, avg_pass_td, avg_interceptions,
                            consistency_score, boom_rate, bust_rate
                        ) VALUES (
                            :player_id, :season, :games_played,
                            :pass_yards_over_150, :pass_yards_over_200, :pass_yards_over_220, :pass_yards_over_250, :pass_yards_over_300,
                            :pass_td_1_plus, :pass_td_2_plus, :pass_td_3_plus,
                            :pass_cmp_15_plus, :pass_cmp_20_plus, :pass_cmp_25_plus,
                            :ints_0_5_plus, :ints_1_plus,
                            :rush_yards_over_25, :rush_yards_over_50, :rush_yards_over_60, :rush_yards_over_75, :rush_yards_over_100,
                            :rec_yards_over_25, :rec_yards_over_50, :rec_yards_over_60, :rec_yards_over_75, :rec_yards_over_100,
                            :receptions_over_3, :receptions_over_4, :receptions_over_5, :receptions_over_6, :receptions_over_7,
                            :anytime_td_rate, :two_plus_td_rate,
                            :rush_rec_yards_combined, :pass_rush_yards_combined, :total_td_rate,
                            :fantasy_over_10_rate, :fantasy_over_15_rate, :fantasy_over_20_rate,
                            :avg_rec_yards, :avg_receptions, :avg_rush_yards, :avg_rush_attempts, :avg_fantasy_ppr,
                            :avg_pass_yards, :avg_pass_completions, :avg_pass_td, :avg_interceptions,
                            :consistency_score, :boom_rate, :bust_rate
                        )
                        ON CONFLICT (player_id, season) DO UPDATE SET
                            games_played = EXCLUDED.games_played,
                            pass_yards_over_150 = EXCLUDED.pass_yards_over_150,
                            pass_yards_over_200 = EXCLUDED.pass_yards_over_200,
                            pass_yards_over_220 = EXCLUDED.pass_yards_over_220,
                            pass_yards_over_250 = EXCLUDED.pass_yards_over_250,
                            pass_yards_over_300 = EXCLUDED.pass_yards_over_300,
                            pass_td_1_plus = EXCLUDED.pass_td_1_plus,
                            pass_td_2_plus = EXCLUDED.pass_td_2_plus,
                            pass_td_3_plus = EXCLUDED.pass_td_3_plus,
                            pass_cmp_15_plus = EXCLUDED.pass_cmp_15_plus,
                            pass_cmp_20_plus = EXCLUDED.pass_cmp_20_plus,
                            pass_cmp_25_plus = EXCLUDED.pass_cmp_25_plus,
                            ints_0_5_plus = EXCLUDED.ints_0_5_plus,
                            ints_1_plus = EXCLUDED.ints_1_plus,
                            rush_yards_over_25 = EXCLUDED.rush_yards_over_25,
                            rush_yards_over_50 = EXCLUDED.rush_yards_over_50,
                            rush_yards_over_60 = EXCLUDED.rush_yards_over_60,
                            rush_yards_over_75 = EXCLUDED.rush_yards_over_75,
                            rush_yards_over_100 = EXCLUDED.rush_yards_over_100,
                            rec_yards_over_25 = EXCLUDED.rec_yards_over_25,
                            rec_yards_over_50 = EXCLUDED.rec_yards_over_50,
                            rec_yards_over_60 = EXCLUDED.rec_yards_over_60,
                            rec_yards_over_75 = EXCLUDED.rec_yards_over_75,
                            rec_yards_over_100 = EXCLUDED.rec_yards_over_100,
                            receptions_over_3 = EXCLUDED.receptions_over_3,
                            receptions_over_4 = EXCLUDED.receptions_over_4,
                            receptions_over_5 = EXCLUDED.receptions_over_5,
                            receptions_over_6 = EXCLUDED.receptions_over_6,
                            receptions_over_7 = EXCLUDED.receptions_over_7,
                            anytime_td_rate = EXCLUDED.anytime_td_rate,
                            two_plus_td_rate = EXCLUDED.two_plus_td_rate,
                            rush_rec_yards_combined = EXCLUDED.rush_rec_yards_combined,
                            pass_rush_yards_combined = EXCLUDED.pass_rush_yards_combined,
                            total_td_rate = EXCLUDED.total_td_rate,
                            fantasy_over_10_rate = EXCLUDED.fantasy_over_10_rate,
                            fantasy_over_15_rate = EXCLUDED.fantasy_over_15_rate,
                            fantasy_over_20_rate = EXCLUDED.fantasy_over_20_rate,
                            avg_rec_yards = EXCLUDED.avg_rec_yards,
                            avg_receptions = EXCLUDED.avg_receptions,
                            avg_rush_yards = EXCLUDED.avg_rush_yards,
                            avg_rush_attempts = EXCLUDED.avg_rush_attempts,
                            avg_fantasy_ppr = EXCLUDED.avg_fantasy_ppr,
                            avg_pass_yards = EXCLUDED.avg_pass_yards,
                            avg_pass_completions = EXCLUDED.avg_pass_completions,
                            avg_pass_td = EXCLUDED.avg_pass_td,
                            avg_interceptions = EXCLUDED.avg_interceptions,
                            consistency_score = EXCLUDED.consistency_score,
                            boom_rate = EXCLUDED.boom_rate,
                            bust_rate = EXCLUDED.bust_rate,
                            updated_at = CURRENT_TIMESTAMP
                    """)
                    
                    session.execute(upsert_query, stats)
                    session.commit()
                    total_computed += 1
                    
                    if total_computed % 50 == 0:
                        logger.info(f"Computed betting stats for {total_computed} player-seasons")
                        
            except Exception as e:
                logger.error(f"Error computing betting stats for player {player_id}, season {season}: {e}")
                session.rollback()
        
        logger.info(f"✓ Betting statistics computation complete: {total_computed} records")


if __name__ == "__main__":
    main()


