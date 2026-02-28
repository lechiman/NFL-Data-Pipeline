-- Refresh materialized views
-- Run this nightly to update materialized views with latest data

-- Refresh player season stats (aggregated stats by season)
REFRESH MATERIALIZED VIEW CONCURRENTLY player_season_stats;

-- Refresh top performers (weekly rankings)
REFRESH MATERIALIZED VIEW CONCURRENTLY top_performers_weekly;

-- Vacuum analyze for performance
VACUUM ANALYZE features_player_game;
VACUUM ANALYZE player_game_stats;
VACUUM ANALYZE team_game_stats;

