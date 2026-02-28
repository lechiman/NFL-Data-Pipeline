-- SQL Views for Sports Analytics
-- These views provide fast access to computed metrics and analytics

-- ============================================================================
-- View: player_latest_stats
-- Description: Most recent stats for each player with rolling averages
-- ============================================================================
CREATE OR REPLACE VIEW player_latest_stats AS
WITH latest_games AS (
    SELECT DISTINCT ON (player_id)
        player_id,
        game_id,
        fantasy_points_ppr,
        targets,
        receptions,
        rec_yards,
        carries,
        rush_yards
    FROM player_game_stats pgs
    JOIN games g ON pgs.game_id = g.game_id
    ORDER BY player_id, g.kickoff_datetime DESC
)
SELECT 
    p.player_id,
    p.name,
    p.position,
    p.team_id,
    t.abbr as team_abbr,
    lg.fantasy_points_ppr as last_game_fantasy,
    f.rolling_3_fantasy_ppr_mean as avg_3_game_fantasy,
    f.rolling_5_fantasy_ppr_mean as avg_5_game_fantasy,
    f.trend_slope_fantasy_5g as fantasy_trend,
    f.target_share,
    f.route_participation,
    f.carry_share
FROM players p
LEFT JOIN teams t ON p.team_id = t.team_id
LEFT JOIN latest_games lg ON p.player_id = lg.player_id
LEFT JOIN features_player_game f ON p.player_id = f.player_id AND lg.game_id = f.game_id
WHERE p.status = 'Active';

-- ============================================================================
-- View: weekly_rankings
-- Description: Player rankings by position for a given week
-- ============================================================================
CREATE OR REPLACE VIEW weekly_rankings AS
SELECT 
    g.season,
    g.week,
    p.player_id,
    p.name,
    p.position,
    p.team_id,
    pgs.fantasy_points_ppr,
    RANK() OVER (PARTITION BY g.season, g.week, p.position ORDER BY pgs.fantasy_points_ppr DESC) as position_rank,
    pgs.targets,
    pgs.receptions,
    pgs.rec_yards,
    pgs.rec_td,
    pgs.carries,
    pgs.rush_yards,
    pgs.rush_td
FROM player_game_stats pgs
JOIN players p ON pgs.player_id = p.player_id
JOIN games g ON pgs.game_id = g.game_id
WHERE p.position IN ('QB', 'RB', 'WR', 'TE');

-- ============================================================================
-- View: defense_vs_position (DVP)
-- Description: Defense rankings by yards/TDs allowed per position
-- ============================================================================
CREATE OR REPLACE VIEW defense_vs_position AS
WITH defense_allowed AS (
    SELECT 
        g.season,
        CASE 
            WHEN pgs.team_id = g.home_team_id THEN g.away_team_id
            ELSE g.home_team_id
        END as defense_team_id,
        p.position,
        AVG(COALESCE(pgs.rec_yards, 0) + COALESCE(pgs.rush_yards, 0)) as avg_yards_allowed,
        AVG(COALESCE(pgs.rec_td, 0) + COALESCE(pgs.rush_td, 0)) as avg_td_allowed,
        AVG(pgs.fantasy_points_ppr) as avg_fantasy_allowed,
        COUNT(*) as games
    FROM player_game_stats pgs
    JOIN players p ON pgs.player_id = p.player_id
    JOIN games g ON pgs.game_id = g.game_id
    WHERE p.position IN ('QB', 'RB', 'WR', 'TE')
    GROUP BY g.season, defense_team_id, p.position
)
SELECT 
    season,
    defense_team_id,
    t.abbr as defense_team_abbr,
    position,
    avg_yards_allowed,
    avg_td_allowed,
    avg_fantasy_allowed,
    games,
    RANK() OVER (PARTITION BY season, position ORDER BY avg_fantasy_allowed ASC) as dvp_rank
FROM defense_allowed da
JOIN teams t ON da.defense_team_id = t.team_id;

-- ============================================================================
-- View: team_pace_metrics
-- Description: Team pace and pass rate metrics
-- ============================================================================
CREATE OR REPLACE VIEW team_pace_metrics AS
SELECT 
    g.season,
    tgs.team_id,
    t.abbr as team_abbr,
    AVG(tgs.pace) as avg_pace,
    AVG(tgs.pass_rate) as avg_pass_rate,
    AVG(tgs.plays) as avg_plays_per_game,
    AVG(tgs.points) as avg_points_per_game
FROM team_game_stats tgs
JOIN games g ON tgs.game_id = g.game_id
JOIN teams t ON tgs.team_id = t.team_id
GROUP BY g.season, tgs.team_id, t.abbr;

-- ============================================================================
-- View: player_usage_trends
-- Description: Player usage metrics with trends
-- ============================================================================
CREATE OR REPLACE VIEW player_usage_trends AS
SELECT 
    p.player_id,
    p.name,
    p.position,
    p.team_id,
    f.target_share,
    f.route_participation,
    f.carry_share,
    f.touch_share,
    f.red_zone_share,
    f.season_avg_target_share,
    f.season_avg_route_participation,
    f.rolling_3_snap_share_mean as avg_snap_share_3g,
    f.rolling_5_snap_share_mean as avg_snap_share_5g,
    f.trend_slope_targets_5g as target_trend,
    CASE 
        WHEN f.is_improving = 1 THEN 'Improving'
        WHEN f.is_declining = 1 THEN 'Declining'
        WHEN f.is_stable = 1 THEN 'Stable'
        ELSE 'Unknown'
    END as trend_status
FROM players p
JOIN features_player_game f ON p.player_id = f.player_id
WHERE p.status = 'Active';

-- ============================================================================
-- View: matchup_analyzer
-- Description: Combine player stats with opponent DVP for matchup analysis
-- ============================================================================
CREATE OR REPLACE VIEW matchup_analyzer AS
SELECT 
    g.game_id,
    g.season,
    g.week,
    g.kickoff_datetime,
    p.player_id,
    p.name as player_name,
    p.position,
    p.team_id as player_team_id,
    t1.abbr as player_team_abbr,
    CASE 
        WHEN g.home_team_id = p.team_id THEN g.away_team_id
        ELSE g.home_team_id
    END as opponent_team_id,
    t2.abbr as opponent_team_abbr,
    CASE 
        WHEN g.home_team_id = p.team_id THEN 1
        ELSE 0
    END as is_home,
    f.rolling_3_fantasy_ppr_mean as avg_fantasy_3g,
    f.rolling_5_fantasy_ppr_mean as avg_fantasy_5g,
    f.opponent_dvp_fantasy_rank as opp_dvp_rank,
    f.target_share,
    f.team_pace,
    f.team_pass_rate,
    f.trend_slope_fantasy_5g as fantasy_trend,
    f.volatility_fantasy_5g
FROM games g
JOIN player_game_stats pgs ON g.game_id = pgs.game_id
JOIN players p ON pgs.player_id = p.player_id
JOIN teams t1 ON p.team_id = t1.team_id
JOIN teams t2 ON CASE 
    WHEN g.home_team_id = p.team_id THEN g.away_team_id
    ELSE g.home_team_id
END = t2.team_id
LEFT JOIN features_player_game f ON p.player_id = f.player_id AND g.game_id = f.game_id
WHERE p.position IN ('QB', 'RB', 'WR', 'TE');

-- ============================================================================
-- Materialized View: player_season_stats
-- Description: Aggregated season stats (refresh nightly for performance)
-- ============================================================================
CREATE MATERIALIZED VIEW IF NOT EXISTS player_season_stats AS
SELECT 
    p.player_id,
    p.name,
    p.position,
    p.team_id,
    g.season,
    COUNT(DISTINCT pgs.game_id) as games_played,
    SUM(pgs.targets) as total_targets,
    SUM(pgs.receptions) as total_receptions,
    SUM(pgs.rec_yards) as total_rec_yards,
    SUM(pgs.rec_td) as total_rec_td,
    SUM(pgs.carries) as total_carries,
    SUM(pgs.rush_yards) as total_rush_yards,
    SUM(pgs.rush_td) as total_rush_td,
    AVG(pgs.fantasy_points_ppr) as avg_fantasy_ppr,
    AVG(pgs.snap_share) as avg_snap_share,
    MAX(pgs.fantasy_points_ppr) as max_fantasy_ppr,
    MIN(pgs.fantasy_points_ppr) as min_fantasy_ppr
FROM player_game_stats pgs
JOIN players p ON pgs.player_id = p.player_id
JOIN games g ON pgs.game_id = g.game_id
WHERE p.position IN ('QB', 'RB', 'WR', 'TE')
GROUP BY p.player_id, p.name, p.position, p.team_id, g.season;

-- Create index on materialized view for fast queries
CREATE UNIQUE INDEX IF NOT EXISTS idx_player_season_stats_player_season 
ON player_season_stats(player_id, season);

CREATE INDEX IF NOT EXISTS idx_player_season_stats_position_season 
ON player_season_stats(position, season);

-- ============================================================================
-- Materialized View: top_performers_weekly
-- Description: Top performers by position each week
-- ============================================================================
CREATE MATERIALIZED VIEW IF NOT EXISTS top_performers_weekly AS
SELECT 
    g.season,
    g.week,
    p.position,
    p.player_id,
    p.name,
    t.abbr as team_abbr,
    pgs.fantasy_points_ppr,
    pgs.targets,
    pgs.receptions,
    pgs.rec_yards,
    pgs.rec_td,
    pgs.carries,
    pgs.rush_yards,
    pgs.rush_td,
    RANK() OVER (PARTITION BY g.season, g.week, p.position ORDER BY pgs.fantasy_points_ppr DESC) as weekly_rank
FROM player_game_stats pgs
JOIN players p ON pgs.player_id = p.player_id
JOIN teams t ON p.team_id = t.team_id
JOIN games g ON pgs.game_id = g.game_id
WHERE p.position IN ('QB', 'RB', 'WR', 'TE')
    AND pgs.fantasy_points_ppr IS NOT NULL;

-- Create index on materialized view
CREATE INDEX IF NOT EXISTS idx_top_performers_season_week_pos 
ON top_performers_weekly(season, week, position);

-- ============================================================================
-- Refresh function (call this nightly)
-- ============================================================================
-- REFRESH MATERIALIZED VIEW CONCURRENTLY player_season_stats;
-- REFRESH MATERIALIZED VIEW CONCURRENTLY top_performers_weekly;

