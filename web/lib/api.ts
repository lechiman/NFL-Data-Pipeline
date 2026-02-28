const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

export interface Game {
  game_id: number
  season: number
  week: number
  kickoff_datetime: string
  home_team_id: number
  away_team_id: number
  venue?: string
  home_team_abbr?: string
  home_team_name?: string
  away_team_abbr?: string
  away_team_name?: string
  home_score?: number
  away_score?: number
}

export interface Player {
  player_id: number
  name: string
  position: string
  age?: number
  height?: number
  weight?: number
  rookie_year?: number
  status?: string
  team_id?: number
  team_abbr?: string
  team_name?: string
}

export interface PlayerDetail extends Player {
  created_at: string
  updated_at: string
  last_game_fantasy?: number
  avg_3_game_fantasy?: number
  avg_5_game_fantasy?: number
  fantasy_trend?: number
  target_share?: number
  route_participation?: number
  carry_share?: number
  trend_status?: string
}

export interface PlayerGameStat {
  game_id: number
  season: number
  week: number
  kickoff_datetime?: string
  snap_share?: number
  targets?: number
  receptions?: number
  rec_yards?: number
  rec_td?: number
  carries?: number
  rush_yards?: number
  rush_td?: number
  pass_att?: number
  pass_cmp?: number
  pass_yards?: number
  pass_td?: number
  ints?: number
  red_zone_touches?: number
  fantasy_points_ppr?: number
  fantasy_points_half_ppr?: number
  fantasy_points_standard?: number
}

export interface PlayerStatsResponse {
  player_id: number
  items: PlayerGameStat[]
  total_games: number
}

export interface PlayerSeasonStats {
  player_id: number
  player_name: string
  position: string
  team: string
  games_played: number
  total_targets?: number
  total_receptions?: number
  total_rec_yards?: number
  total_rec_td?: number
  total_carries?: number
  total_rush_yards?: number
  total_rush_td?: number
  avg_fantasy_ppr?: number
  avg_snap_share?: number
  max_fantasy_ppr?: number
  min_fantasy_ppr?: number
}

export interface TeamStats {
  team_id: string
  team_name: string
  games_played: number
  wins: number
  losses: number
  points_avg: number
  pace?: number
  pass_rate?: number
  offensive_rating?: number
  defensive_rating?: number
}

export interface TeamWithStats {
  team_id: number
  name: string
  abbr: string
  conference?: string
  division?: string
  avg_pace?: number
  avg_pass_rate?: number
  avg_plays_per_game?: number
  avg_points_per_game?: number
  dvp_qb_rank?: number
  dvp_rb_rank?: number
  dvp_wr_rank?: number
  dvp_te_rank?: number
  off_rank?: number
  def_rank?: number
}

export interface TeamDetail extends TeamWithStats {
  total_points?: number
  total_yards?: number
  total_pass_attempts?: number
  total_rush_attempts?: number
  total_points_allowed?: number
  total_yards_allowed?: number
  avg_turnovers_forced?: number
  season?: number
  games_played?: number
}

export interface TeamListResponse {
  items: TeamWithStats[]
  total: number
  season: number
}

export interface MatchupData {
  home_team: TeamStats
  away_team: TeamStats
  position_edges?: Record<string, { home: number; away: number }>
}

async function fetchAPI(endpoint: string, options?: RequestInit) {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  })

  if (!response.ok) {
    throw new Error(`API error: ${response.statusText}`)
  }

  return response.json()
}

export const api = {
  // Games
  getGames: async (params?: { date?: string; week?: string }) => {
    const query = new URLSearchParams(params as any).toString()
    return fetchAPI(`/v1/games${query ? `?${query}` : ""}`)
  },

  getGame: async (gameId: string) => {
    return fetchAPI(`/v1/games/${gameId}`)
  },

  // Matchups
  getMatchup: async (homeTeam: string, awayTeam: string) => {
    return fetchAPI(`/v1/matchups/${homeTeam}/${awayTeam}`)
  },

  // Players
  getPlayers: async (params?: { position?: string; team?: string; limit?: number }): Promise<{ items: Player[] }> => {
    const query = new URLSearchParams(params as any).toString()
    return fetchAPI(`/v1/players${query ? `?${query}` : ""}`)
  },

  getPlayer: async (playerId: string): Promise<PlayerDetail> => {
    return fetchAPI(`/v1/players/${playerId}`)
  },

  getPlayerStats: async (playerId: string, params?: { last_n_games?: number }): Promise<PlayerStatsResponse> => {
    const query = new URLSearchParams(params as any).toString()
    return fetchAPI(`/v1/players/${playerId}/stats${query ? `?${query}` : ""}`)
  },

  // Compare
  comparePlayers: async (playerIds: string[]) => {
    return fetchAPI(`/v1/compare/players?ids=${playerIds.join(",")}`)
  },

  // Stats
  getStats: async (params?: { 
    position?: string
    team?: string
    season?: string
    sort_by?: string
    limit?: number 
  }): Promise<{ items: PlayerSeasonStats[]; total: number; season: string }> => {
    const query = new URLSearchParams(params as any).toString()
    return fetchAPI(`/v1/stats${query ? `?${query}` : ""}`)
  },

  // AI Features
  explainView: async (data: {
    player_id: number
    metrics: Array<{ name: string; value: number; avg?: number; trend?: string }>
    time_window: number
    opponent_id?: number
  }) => {
    return fetchAPI(`/v1/ai/explain`, {
      method: "POST",
      body: JSON.stringify(data),
    })
  },

  comparePlayersAI: async (data: {
    player_1_id: number
    player_2_id: number
    metrics: string[]
    time_window: number
  }) => {
    return fetchAPI(`/v1/ai/compare`, {
      method: "POST",
      body: JSON.stringify(data),
    })
  },

  naturalLanguageQuery: async (data: {
    question: string
    max_results?: number
    position_filter?: string
  }) => {
    return fetchAPI(`/v1/ai/nlq`, {
      method: "POST",
      body: JSON.stringify(data),
    })
  },

  explainProjection: async (playerId: number, gameId: number) => {
    return fetchAPI(`/v1/ai/explain-projection/${playerId}/${gameId}`)
  },

  // Projections
  getProjections: async (params: {
    week: number
    season?: number
    position?: string
    model_type?: string
  }) => {
    const query = new URLSearchParams(params as any).toString()
    return fetchAPI(`/v1/projections?${query}`)
  },

  getModelPerformance: async () => {
    return fetchAPI(`/v1/projections/models`)
  },

  // Teams
  getTeams: async (params?: {
    season?: number
    conference?: string
    division?: string
  }): Promise<TeamListResponse> => {
    // Filter out undefined values before creating query string
    const filteredParams: Record<string, string> = {}
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          filteredParams[key] = String(value)
        }
      })
    }
    const query = new URLSearchParams(filteredParams).toString()
    return fetchAPI(`/v1/teams${query ? `?${query}` : ""}`)
  },

  getTeam: async (teamId: string, params?: { season?: number }): Promise<TeamDetail> => {
    const query = new URLSearchParams(params as any).toString()
    return fetchAPI(`/v1/teams/${teamId}${query ? `?${query}` : ""}`)
  },
}

