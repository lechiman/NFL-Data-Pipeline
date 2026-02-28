'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { useQuery } from '@tanstack/react-query'
import {
  TrendingUp,
  Target,
  Zap,
  Shield,
  DollarSign,
  BarChart3,
  Activity,
  Users,
  Search,
  X,
  Cloud,
  CloudRain,
  Wind,
  Thermometer,
  Sun,
} from 'lucide-react'
import { Card } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { formatGameTime, formatGameTimeShort } from '@/lib/utils'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { EnhancedBettingPlayerCard } from '@/components/enhanced-betting-player-card'

interface BettingLeaderboard {
  player_id: number
  player_name: string
  position: string
  team_abbr: string | null
  season: number
  value: number
  games_played: number

  // Extended stats for enhanced display
  consistency_score?: number | null
  anytime_td_rate?: number | null
  avg_fantasy_ppr?: number | null
  boom_rate?: number | null
  bust_rate?: number | null
  ceiling_25th?: number | null
  floor_25th?: number | null

  [key: string]: any
}

const SEASON = 2025
const DEFAULT_WEEK = 13 // Current week of 2025 NFL season

interface PlayerSearchResult {
  player_id: number
  player_name: string
  position: string
  team_abbr: string | null
  season: number
  games_played: number
  consistency_score: number | null
  anytime_td_rate: number | null
  avg_fantasy_ppr: number | null
  boom_rate?: number | null
  bust_rate?: number | null
  ceiling_25th?: number | null
  floor_25th?: number | null

  // All prop rates for expanded view
  [key: string]: any
}

interface Game {
  game_id: number
  season: number
  week: number
  kickoff_datetime: string
  home_team_id: number
  away_team_id: number
  home_team_abbr: string
  home_team_name: string
  away_team_abbr: string
  away_team_name: string
  venue: string | null
}

interface GameEnvironment {
  spread: number | null
  over_under: number | null
  implied_total: number | null
  opponent_implied_total: number | null
  temperature: number | null
  wind_speed: number | null
  is_dome: boolean | null
  precipitation: string | null
  weather_description: string | null
}

export default function BettingPage() {
  const router = useRouter()
  const [selectedPosition, setSelectedPosition] = useState<string | null>(null)
  const [selectedTab, setSelectedTab] = useState('overview')
  const [searchQuery, setSearchQuery] = useState('')
  const [searchResults, setSearchResults] = useState<PlayerSearchResult[]>([])
  const [isSearching, setIsSearching] = useState(false)
  const [selectedWeek, setSelectedWeek] = useState(DEFAULT_WEEK)

  // Fetch upcoming games for this week
  const { data: upcomingGames, isLoading: loadingGames } = useQuery<{ items: Game[] }>({
    queryKey: ['upcoming-games', SEASON, selectedWeek],
    queryFn: async () => {
      const res = await fetch(
        `http://localhost:8000/v1/games?season=${SEASON}&week=${selectedWeek}&limit=20`
      )
      if (!res.ok) throw new Error('Failed to fetch games')
      return res.json()
    },
  })

  // Fetch game environments for all games
  const { data: gameEnvironments } = useQuery<Record<number, GameEnvironment>>({
    queryKey: ['game-environments', upcomingGames?.items],
    enabled: !!upcomingGames?.items && upcomingGames.items.length > 0,
    queryFn: async () => {
      if (!upcomingGames?.items) return {}

      const environments: Record<number, GameEnvironment> = {}

      // Fetch environment data for each game
      await Promise.all(
        upcomingGames.items.map(async (game) => {
          try {
            const res = await fetch(
              `http://localhost:8000/v1/projections/game-environment/${game.game_id}`
            )
            if (res.ok) {
              environments[game.game_id] = await res.json()
            }
          } catch (error) {
            console.log(`No environment data for game ${game.game_id}`)
          }
        })
      )

      return environments
    },
  })

  // Fetch consistency leaders
  const { data: consistencyLeaders, isLoading: loadingConsistency } = useQuery<
    PlayerSearchResult[]
  >({
    queryKey: ['betting-consistency', SEASON, selectedPosition],
    queryFn: async () => {
      const params = new URLSearchParams({ season: SEASON.toString(), limit: '10' })
      if (selectedPosition) params.append('position', selectedPosition)
      const res = await fetch(`http://localhost:8000/v1/betting/leaderboard/consistency?${params}`)
      if (!res.ok) throw new Error('Failed to fetch consistency leaders')
      return res.json()
    },
  })

  // Fetch rec yards leaders
  const { data: recYardsLeaders, isLoading: loadingRecYards } = useQuery<PlayerSearchResult[]>({
    queryKey: ['betting-rec-yards', SEASON],
    queryFn: async () => {
      const res = await fetch(
        `http://localhost:8000/v1/betting/leaderboard/rec-yards-over-75?season=${SEASON}&limit=10`
      )
      if (!res.ok) throw new Error('Failed to fetch rec yards leaders')
      return res.json()
    },
  })

  // Fetch TD leaders
  const { data: tdLeaders, isLoading: loadingTD } = useQuery<PlayerSearchResult[]>({
    queryKey: ['betting-td', SEASON, selectedPosition],
    queryFn: async () => {
      const params = new URLSearchParams({ season: SEASON.toString(), limit: '10' })
      if (selectedPosition) params.append('position', selectedPosition)
      const res = await fetch(`http://localhost:8000/v1/betting/leaderboard/anytime-td?${params}`)
      if (!res.ok) throw new Error('Failed to fetch TD leaders')
      return res.json()
    },
  })

  // Fetch boom rate leaders
  const { data: boomLeaders, isLoading: loadingBoom } = useQuery<PlayerSearchResult[]>({
    queryKey: ['betting-boom', SEASON, selectedPosition],
    queryFn: async () => {
      const params = new URLSearchParams({ season: SEASON.toString(), limit: '10' })
      if (selectedPosition) params.append('position', selectedPosition)
      const res = await fetch(`http://localhost:8000/v1/betting/leaderboard/boom-rate?${params}`)
      if (!res.ok) throw new Error('Failed to fetch boom leaders')
      return res.json()
    },
  })

  // NEW: Fetch passing props leaders
  const { data: passYardsLeaders, isLoading: loadingPassYards } = useQuery<BettingLeaderboard[]>({
    queryKey: ['betting-pass-yards', SEASON],
    queryFn: async () => {
      const res = await fetch(
        `http://localhost:8000/v1/betting/leaderboard/pass-yards-220?season=${SEASON}&limit=10`
      )
      if (!res.ok) throw new Error('Failed to fetch pass yards leaders')
      return res.json()
    },
  })

  const { data: passTdLeaders, isLoading: loadingPassTd } = useQuery<BettingLeaderboard[]>({
    queryKey: ['betting-pass-td', SEASON],
    queryFn: async () => {
      const res = await fetch(
        `http://localhost:8000/v1/betting/leaderboard/pass-td-2-plus?season=${SEASON}&limit=10`
      )
      if (!res.ok) throw new Error('Failed to fetch pass TD leaders')
      return res.json()
    },
  })

  // NEW: Fetch rushing props leaders
  const { data: rushYardsLeaders, isLoading: loadingRushYards } = useQuery<BettingLeaderboard[]>({
    queryKey: ['betting-rush-yards', SEASON, selectedPosition],
    queryFn: async () => {
      const params = new URLSearchParams({ season: SEASON.toString(), limit: '10' })
      if (selectedPosition) params.append('position', selectedPosition)
      const res = await fetch(
        `http://localhost:8000/v1/betting/leaderboard/rush-yards-50?${params}`
      )
      if (!res.ok) throw new Error('Failed to fetch rush yards leaders')
      return res.json()
    },
  })

  // NEW: Fetch receptions leaders
  const { data: receptionsLeaders, isLoading: loadingReceptions } = useQuery<PlayerSearchResult[]>({
    queryKey: ['betting-receptions', SEASON],
    queryFn: async () => {
      const res = await fetch(
        `http://localhost:8000/v1/betting/leaderboard/receptions-5?season=${SEASON}&limit=10`
      )
      if (!res.ok) throw new Error('Failed to fetch receptions leaders')
      return res.json()
    },
  })

  const positions = ['QB', 'RB', 'WR', 'TE']

  // Search function
  const handleSearch = async () => {
    if (!searchQuery.trim()) {
      setSearchResults([])
      return
    }

    setIsSearching(true)
    try {
      // First, search for players
      const playersRes = await fetch(
        `http://localhost:8000/v1/players?name=${encodeURIComponent(searchQuery)}&limit=10`
      )
      const playersData = await playersRes.json()

      // Then fetch betting stats for each player
      const playerIds = playersData.items?.map((p: any) => p.player_id) || []

      const results: PlayerSearchResult[] = []
      for (const playerId of playerIds.slice(0, 5)) {
        try {
          const bettingRes = await fetch(
            `http://localhost:8000/v1/betting/player/${playerId}?season=${SEASON}`
          )
          if (bettingRes.ok) {
            const bettingData = await bettingRes.json()
            results.push(bettingData)
          }
        } catch (error) {
          console.log(`No betting stats for player ${playerId}`)
        }
      }

      setSearchResults(results)
    } catch (error) {
      console.error('Search error:', error)
    } finally {
      setIsSearching(false)
    }
  }

  const clearSearch = () => {
    setSearchQuery('')
    setSearchResults([])
  }

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Header */}
      <div className="mb-8">
        <div className="mb-2 flex items-center gap-3">
          <div className="rounded-lg bg-emerald-100 p-2">
            <DollarSign className="h-6 w-6 text-emerald-600" />
          </div>
          <h1 className="text-3xl font-bold">Betting Analytics</h1>
        </div>
        <p className="text-muted-foreground">
          Prop bet analysis, hit rates, and value indicators for {SEASON} season
        </p>
      </div>

      {/* Player Search */}
      <Card className="mb-6 p-4">
        <div className="flex items-center gap-2">
          <Search className="h-5 w-5 text-muted-foreground" />
          <Input
            type="text"
            placeholder="Search for a player (e.g., Patrick Mahomes, Josh Allen)..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
            className="flex-1"
          />
          {searchQuery && (
            <Button variant="ghost" size="sm" onClick={clearSearch}>
              <X className="h-4 w-4" />
            </Button>
          )}
          <Button onClick={handleSearch} disabled={isSearching}>
            {isSearching ? 'Searching...' : 'Search'}
          </Button>
        </div>

        {/* Search Results */}
        {searchResults.length > 0 && (
          <div className="mt-4 space-y-3">
            <div className="mb-2 text-sm font-medium text-muted-foreground">
              Found {searchResults.length} player{searchResults.length !== 1 ? 's' : ''} with
              betting stats:
            </div>
            {searchResults.map((player) => (
              <EnhancedBettingPlayerCard
                key={player.player_id}
                player={player as any}
                showEnhanced={true}
              />
            ))}
          </div>
        )}

        {searchQuery && searchResults.length === 0 && !isSearching && (
          <div className="mt-4 text-center text-sm text-muted-foreground">
            No players found with betting stats. Try a different search term.
          </div>
        )}
      </Card>

      {/* Game Environment Section */}
      {upcomingGames && upcomingGames.items.length > 0 && (
        <Card className="mb-6 p-6">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Sun className="h-5 w-5 text-amber-600" />
              <h2 className="text-xl font-semibold">Week {selectedWeek} Game Environment</h2>
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setSelectedWeek(Math.max(1, selectedWeek - 1))}
                disabled={selectedWeek <= 1}
              >
                <ChevronLeft className="h-4 w-4" />
              </Button>
              <select
                value={selectedWeek}
                onChange={(e) => setSelectedWeek(Number(e.target.value))}
                className="h-9 w-24 rounded-md border border-input bg-background px-3 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-ring"
              >
                {Array.from({ length: 18 }, (_, i) => i + 1).map((week) => (
                  <option key={week} value={week}>
                    Week {week}
                  </option>
                ))}
              </select>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setSelectedWeek(Math.min(18, selectedWeek + 1))}
                disabled={selectedWeek >= 18}
              >
                <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
          <p className="mb-4 text-sm text-muted-foreground">
            Vegas lines and weather conditions for upcoming games
          </p>

          {loadingGames ? (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
              {[...Array(6)].map((_, i) => (
                <Skeleton key={i} className="h-48 w-full" />
              ))}
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
              {upcomingGames.items.slice(0, 9).map((game) => {
                const env = gameEnvironments?.[game.game_id]
                const hasWeatherImpact =
                  env &&
                  !env.is_dome &&
                  ((env.wind_speed && env.wind_speed >= 15) ||
                    (env.precipitation &&
                      env.precipitation !== 'none' &&
                      env.precipitation !== 'clear'))

                return (
                  <div key={game.game_id} className="rounded-lg border bg-secondary/30 p-4">
                    {/* Matchup */}
                    <div className="mb-3">
                      <div className="text-center text-sm font-medium">
                        {game.away_team_abbr} @ {game.home_team_abbr}
                      </div>
                      <div className="text-center text-xs text-muted-foreground">
                        {formatGameTimeShort(game.kickoff_datetime)}
                      </div>
                    </div>

                    {env ? (
                      <>
                        {/* Vegas Lines */}
                        {(env.spread !== null || env.over_under !== null) && (
                          <div className="mb-3 border-b border-border pb-3">
                            <div className="grid grid-cols-2 gap-2 text-xs">
                              {env.spread !== null && (
                                <div>
                                  <div className="text-muted-foreground">Spread</div>
                                  <div className="font-semibold">
                                    {env.spread > 0 ? '+' : ''}
                                    {env.spread}
                                  </div>
                                </div>
                              )}
                              {env.over_under !== null && (
                                <div>
                                  <div className="text-muted-foreground">O/U</div>
                                  <div className="font-semibold">{env.over_under}</div>
                                </div>
                              )}
                              {env.implied_total !== null && (
                                <div>
                                  <div className="text-muted-foreground">Team Total</div>
                                  <div className="font-semibold">
                                    {env.implied_total != null
                                      ? env.implied_total.toFixed(1)
                                      : 'N/A'}
                                  </div>
                                </div>
                              )}
                              {env.opponent_implied_total !== null && (
                                <div>
                                  <div className="text-muted-foreground">Opp Total</div>
                                  <div className="font-semibold">
                                    {env.opponent_implied_total != null
                                      ? env.opponent_implied_total.toFixed(1)
                                      : 'N/A'}
                                  </div>
                                </div>
                              )}
                            </div>
                          </div>
                        )}

                        {/* Weather */}
                        <div className="space-y-2">
                          {env.is_dome ? (
                            <Badge variant="secondary" className="w-full justify-center">
                              <Sun className="mr-1 h-3 w-3" />
                              Indoor Dome
                            </Badge>
                          ) : (
                            <>
                              <div className="flex items-center justify-between text-xs">
                                {env.temperature !== null && (
                                  <div className="flex items-center gap-1">
                                    <Thermometer className="h-3 w-3" />
                                    <span>{env.temperature}°F</span>
                                  </div>
                                )}
                                {env.wind_speed !== null && (
                                  <div className="flex items-center gap-1">
                                    <Wind className="h-3 w-3" />
                                    <span>{env.wind_speed} mph</span>
                                  </div>
                                )}
                              </div>

                              {env.precipitation && env.precipitation !== 'none' && (
                                <Badge variant="outline" className="w-full justify-center text-xs">
                                  <CloudRain className="mr-1 h-3 w-3" />
                                  {env.precipitation}
                                </Badge>
                              )}

                              {hasWeatherImpact && (
                                <Badge
                                  variant="destructive"
                                  className="w-full justify-center text-xs"
                                >
                                  ⚠️ Weather Impact
                                </Badge>
                              )}
                            </>
                          )}
                        </div>
                      </>
                    ) : (
                      <div className="py-2 text-center text-xs text-muted-foreground">
                        Environment data loading...
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          )}
        </Card>
      )}

      {/* Position Filter */}
      <div className="mb-6 flex flex-wrap gap-2">
        <button
          onClick={() => setSelectedPosition(null)}
          className={`rounded-lg px-4 py-2 font-medium transition-colors ${
            selectedPosition === null
              ? 'bg-primary text-primary-foreground'
              : 'bg-secondary text-secondary-foreground hover:bg-secondary/80'
          }`}
        >
          All Positions
        </button>
        {positions.map((pos) => (
          <button
            key={pos}
            onClick={() => setSelectedPosition(pos)}
            className={`rounded-lg px-4 py-2 font-medium transition-colors ${
              selectedPosition === pos
                ? 'bg-primary text-primary-foreground'
                : 'bg-secondary text-secondary-foreground hover:bg-secondary/80'
            }`}
          >
            {pos}
          </button>
        ))}
      </div>

      {/* Tabs for Different Prop Types */}
      <Tabs value={selectedTab} onValueChange={setSelectedTab} className="mb-6">
        <TabsList className="grid w-full grid-cols-5 lg:grid-cols-6">
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="environment">Environment</TabsTrigger>
          <TabsTrigger value="passing">Passing</TabsTrigger>
          <TabsTrigger value="rushing">Rushing</TabsTrigger>
          <TabsTrigger value="receiving">Receiving</TabsTrigger>
          <TabsTrigger value="td">Touchdowns</TabsTrigger>
        </TabsList>

        {/* Overview Tab */}
        <TabsContent value="overview">
          {/* Leaderboards Grid */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            {/* Consistency Leaders */}
            <Card className="p-6">
              <div className="mb-4 flex items-center gap-2">
                <Shield className="h-5 w-5 text-blue-600" />
                <h2 className="text-xl font-semibold">Most Consistent</h2>
              </div>
              <p className="mb-4 text-sm text-muted-foreground">
                Players with the most predictable performances - safest prop bets
              </p>
              {loadingConsistency ? (
                <div className="space-y-3">
                  {[...Array(5)].map((_, i) => (
                    <Skeleton key={i} className="h-16 w-full" />
                  ))}
                </div>
              ) : (
                <div className="space-y-2">
                  {consistencyLeaders?.map((player, index) => (
                    <EnhancedBettingPlayerCard
                      key={player.player_id}
                      player={
                        {
                          ...player,
                          consistency_score: player.value,
                        } as any
                      }
                      rank={index + 1}
                      compact={true}
                      showEnhanced={false}
                    />
                  ))}
                </div>
              )}
            </Card>

            {/* Rec Yards O/75.5 Leaders */}
            <Card className="p-6">
              <div className="mb-4 flex items-center gap-2">
                <Target className="h-5 w-5 text-purple-600" />
                <h2 className="text-xl font-semibold">Rec Yards Over 75</h2>
              </div>
              <p className="mb-4 text-sm text-muted-foreground">
                Most likely to hit receiving yards over 75.5
              </p>
              {loadingRecYards ? (
                <div className="space-y-3">
                  {[...Array(5)].map((_, i) => (
                    <Skeleton key={i} className="h-16 w-full" />
                  ))}
                </div>
              ) : (
                <div className="space-y-2">
                  {recYardsLeaders?.map((player, index) => (
                    <EnhancedBettingPlayerCard
                      key={player.player_id}
                      player={
                        {
                          ...player,
                          rec_yards_over_75: player.value,
                        } as any
                      }
                      rank={index + 1}
                      compact={true}
                      showEnhanced={false}
                    />
                  ))}
                </div>
              )}
            </Card>

            {/* Anytime TD Leaders */}
            <Card className="p-6">
              <div className="mb-4 flex items-center gap-2">
                <Zap className="h-5 w-5 text-amber-600" />
                <h2 className="text-xl font-semibold">Anytime TD Scorers</h2>
              </div>
              <p className="mb-4 text-sm text-muted-foreground">
                Players most likely to score a touchdown
              </p>
              {loadingTD ? (
                <div className="space-y-3">
                  {[...Array(5)].map((_, i) => (
                    <Skeleton key={i} className="h-16 w-full" />
                  ))}
                </div>
              ) : (
                <div className="space-y-2">
                  {tdLeaders?.map((player, index) => (
                    <EnhancedBettingPlayerCard
                      key={player.player_id}
                      player={
                        {
                          ...player,
                          anytime_td_rate: player.value,
                        } as any
                      }
                      rank={index + 1}
                      compact={true}
                      showEnhanced={false}
                    />
                  ))}
                </div>
              )}
            </Card>

            {/* Boom Rate Leaders */}
            <Card className="p-6">
              <div className="mb-4 flex items-center gap-2">
                <TrendingUp className="h-5 w-5 text-emerald-600" />
                <h2 className="text-xl font-semibold">Boom Players (20+ FP)</h2>
              </div>
              <p className="mb-4 text-sm text-muted-foreground">
                Highest upside - best for DFS tournaments and parlays
              </p>
              {loadingBoom ? (
                <div className="space-y-3">
                  {[...Array(5)].map((_, i) => (
                    <Skeleton key={i} className="h-16 w-full" />
                  ))}
                </div>
              ) : (
                <div className="space-y-2">
                  {boomLeaders?.map((player, index) => (
                    <EnhancedBettingPlayerCard
                      key={player.player_id}
                      player={
                        {
                          ...player,
                          boom_rate: player.value,
                        } as any
                      }
                      rank={index + 1}
                      compact={true}
                      showEnhanced={false}
                    />
                  ))}
                </div>
              )}
            </Card>
          </div>
        </TabsContent>

        {/* Environment Tab */}
        <TabsContent value="environment">
          <div className="space-y-6">
            {/* Explanation Card */}
            <Card className="border-amber-200 bg-gradient-to-r from-amber-50 to-orange-50 p-6">
              <div className="flex items-start gap-3">
                <Sun className="mt-0.5 h-5 w-5 text-amber-600" />
                <div>
                  <h3 className="mb-2 font-semibold">Understanding Game Environment</h3>
                  <p className="mb-3 text-sm text-muted-foreground">
                    Vegas lines and weather conditions provide critical context for prop betting
                    decisions.
                  </p>
                  <div className="grid grid-cols-1 gap-4 text-sm md:grid-cols-2">
                    <div>
                      <h4 className="mb-1 font-medium">🎲 Vegas Lines</h4>
                      <ul className="space-y-1 text-xs text-muted-foreground">
                        <li>
                          • <strong>High O/U</strong>: More scoring opportunities
                        </li>
                        <li>
                          • <strong>Large Spread</strong>: Potential for garbage time
                        </li>
                        <li>
                          • <strong>Implied Totals</strong>: Expected team scoring
                        </li>
                      </ul>
                    </div>
                    <div>
                      <h4 className="mb-1 font-medium">🌤️ Weather Impact</h4>
                      <ul className="space-y-1 text-xs text-muted-foreground">
                        <li>
                          • <strong>Wind 15+ mph</strong>: Reduces passing accuracy
                        </li>
                        <li>
                          • <strong>Rain/Snow</strong>: Favors rushing attacks
                        </li>
                        <li>
                          • <strong>Cold &lt;32°F</strong>: Affects ball handling
                        </li>
                        <li>
                          • <strong>Dome Games</strong>: No weather impact
                        </li>
                      </ul>
                    </div>
                  </div>
                </div>
              </div>
            </Card>

            {/* Game Environment Cards - Expanded View */}
            {loadingGames ? (
              <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
                {[...Array(4)].map((_, i) => (
                  <Skeleton key={i} className="h-64 w-full" />
                ))}
              </div>
            ) : upcomingGames && upcomingGames.items.length > 0 ? (
              <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
                {upcomingGames.items.map((game) => {
                  const env = gameEnvironments?.[game.game_id]
                  const hasWeatherImpact =
                    env &&
                    !env.is_dome &&
                    ((env.wind_speed && env.wind_speed >= 15) ||
                      (env.precipitation &&
                        env.precipitation !== 'none' &&
                        env.precipitation !== 'clear'))
                  const hasVegasData = env && (env.spread !== null || env.over_under !== null)

                  return (
                    <Card key={game.game_id} className="p-6">
                      {/* Matchup Header */}
                      <div className="mb-4 border-b pb-4">
                        <div className="mb-1 text-center text-lg font-bold">
                          {game.away_team_abbr} @ {game.home_team_abbr}
                        </div>
                        <div className="text-center text-sm text-muted-foreground">
                          {formatGameTime(game.kickoff_datetime)}
                        </div>
                        {game.venue && (
                          <div className="mt-1 text-center text-xs text-muted-foreground">
                            {game.venue}
                          </div>
                        )}
                      </div>

                      {env ? (
                        <div className="space-y-4">
                          {/* Vegas Lines Section */}
                          <div>
                            <div className="mb-2 flex items-center gap-2">
                              <DollarSign className="h-4 w-4 text-emerald-600" />
                              <h4 className="text-sm font-semibold">Vegas Lines</h4>
                            </div>
                            {hasVegasData ? (
                              <div className="grid grid-cols-2 gap-3">
                                {env.spread !== null && (
                                  <div className="rounded bg-secondary/50 p-2">
                                    <div className="text-xs text-muted-foreground">Spread</div>
                                    <div className="text-lg font-bold">
                                      {env.spread > 0 ? '+' : ''}
                                      {env.spread}
                                    </div>
                                  </div>
                                )}
                                {env.over_under !== null && (
                                  <div className="rounded bg-secondary/50 p-2">
                                    <div className="text-xs text-muted-foreground">Over/Under</div>
                                    <div className="text-lg font-bold">{env.over_under}</div>
                                  </div>
                                )}
                                {env.implied_total !== null && (
                                  <div className="rounded bg-secondary/50 p-2">
                                    <div className="text-xs text-muted-foreground">Home Total</div>
                                    <div className="text-lg font-bold">
                                      {env.implied_total != null
                                        ? env.implied_total.toFixed(1)
                                        : 'N/A'}
                                    </div>
                                  </div>
                                )}
                                {env.opponent_implied_total !== null && (
                                  <div className="rounded bg-secondary/50 p-2">
                                    <div className="text-xs text-muted-foreground">Away Total</div>
                                    <div className="text-lg font-bold">
                                      {env.opponent_implied_total != null
                                        ? env.opponent_implied_total.toFixed(1)
                                        : 'N/A'}
                                    </div>
                                  </div>
                                )}
                              </div>
                            ) : (
                              <div className="text-sm text-muted-foreground">
                                Vegas lines not yet available
                              </div>
                            )}
                          </div>

                          {/* Weather Section */}
                          <div>
                            <div className="mb-2 flex items-center gap-2">
                              <Cloud className="h-4 w-4 text-blue-600" />
                              <h4 className="text-sm font-semibold">Weather</h4>
                            </div>
                            {env.is_dome ? (
                              <Badge variant="secondary" className="w-full justify-center py-2">
                                <Sun className="mr-2 h-4 w-4" />
                                Indoor Dome - No Weather Impact
                              </Badge>
                            ) : (
                              <div className="space-y-2">
                                <div className="grid grid-cols-2 gap-3">
                                  {env.temperature !== null && (
                                    <div className="rounded bg-secondary/50 p-2">
                                      <div className="mb-1 flex items-center gap-1 text-xs text-muted-foreground">
                                        <Thermometer className="h-3 w-3" />
                                        Temperature
                                      </div>
                                      <div className="text-lg font-bold">{env.temperature}°F</div>
                                    </div>
                                  )}
                                  {env.wind_speed !== null && (
                                    <div className="rounded bg-secondary/50 p-2">
                                      <div className="mb-1 flex items-center gap-1 text-xs text-muted-foreground">
                                        <Wind className="h-3 w-3" />
                                        Wind Speed
                                      </div>
                                      <div className="text-lg font-bold">{env.wind_speed} mph</div>
                                    </div>
                                  )}
                                </div>

                                {env.precipitation &&
                                  env.precipitation !== 'none' &&
                                  env.precipitation !== 'clear' && (
                                    <Badge variant="outline" className="w-full justify-center py-2">
                                      <CloudRain className="mr-2 h-4 w-4" />
                                      {env.precipitation}
                                    </Badge>
                                  )}

                                {env.weather_description && (
                                  <p className="text-center text-xs text-muted-foreground">
                                    {env.weather_description}
                                  </p>
                                )}

                                {hasWeatherImpact && (
                                  <Badge
                                    variant="destructive"
                                    className="w-full justify-center py-2"
                                  >
                                    ⚠️ Significant Weather Impact Expected
                                  </Badge>
                                )}
                              </div>
                            )}
                          </div>
                        </div>
                      ) : (
                        <div className="py-8 text-center text-muted-foreground">
                          Loading environment data...
                        </div>
                      )}
                    </Card>
                  )
                })}
              </div>
            ) : (
              <Card className="p-8 text-center">
                <p className="text-muted-foreground">No games available for Week {selectedWeek}</p>
              </Card>
            )}
          </div>
        </TabsContent>

        {/* NextGen Stats Tab */}
        <TabsContent value="nextgen">
          <div className="space-y-6">
            {/* Explanation Card */}
            <Card className="border-blue-200 bg-gradient-to-r from-blue-50 to-cyan-50 p-6">
              <div className="flex items-start gap-3">
                <Wind className="mt-0.5 h-5 w-5 text-blue-600" />
                <div>
                  <h3 className="mb-2 font-semibold">NextGen Stats - Advanced Receiving Metrics</h3>
                  <p className="mb-3 text-sm text-muted-foreground">
                    NextGen Stats powered by player tracking data provide deeper insights into
                    receiving performance
                  </p>
                  <div className="grid grid-cols-1 gap-4 text-sm md:grid-cols-2">
                    <div>
                      <h4 className="mb-1 font-medium">🎯 Air Yards</h4>
                      <ul className="space-y-1 text-xs text-muted-foreground">
                        <li>• Distance ball travels in air before catch</li>
                        <li>• Higher = more downfield targets</li>
                        <li>• Indicates team trust and role</li>
                      </ul>
                    </div>
                    <div>
                      <h4 className="mb-1 font-medium">🏃 Yards After Catch (YAC)</h4>
                      <ul className="space-y-1 text-xs text-muted-foreground">
                        <li>• Yards gained after the catch</li>
                        <li>• Shows playmaking ability</li>
                        <li>• Important for PPR and total yards</li>
                      </ul>
                    </div>
                  </div>
                </div>
              </div>
            </Card>

            {/* Note about data availability */}
            <Card className="border-amber-200 bg-amber-50 p-4">
              <div className="flex items-start gap-2">
                <Activity className="mt-0.5 h-4 w-4 text-amber-600" />
                <div className="text-sm">
                  <span className="font-medium text-amber-900">Data Availability:</span>
                  <span className="ml-1 text-amber-700">
                    NextGen stats are currently available for 2,105 player-game records in the 2025
                    season across all 18 weeks of the regular season.
                  </span>
                </div>
              </div>
            </Card>

            {/* Info: Use search to find specific players */}
            <Card className="p-6">
              <div className="text-center">
                <Wind className="mx-auto mb-3 h-12 w-12 text-blue-500" />
                <h3 className="mb-2 text-lg font-semibold">Search for Players with NextGen Data</h3>
                <p className="mb-4 text-sm text-muted-foreground">
                  Use the search bar above to find specific wide receivers and tight ends. Players
                  with NextGen data will show a blue "NextGen" badge and display their air yards and
                  YAC stats.
                </p>
                <div className="mx-auto max-w-md rounded-lg border border-blue-200 bg-blue-50 p-4">
                  <h4 className="mb-2 text-sm font-semibold text-blue-900">
                    Top Air Yards Leaders (2025)
                  </h4>
                  <ul className="space-y-1 text-sm text-blue-700">
                    <li>1. Jaxon Smith-Njigba - 857.0 air yards</li>
                    <li>2. Davante Adams - 798.0 air yards</li>
                    <li>3. Emeka Egbuka - 744.0 air yards</li>
                    <li>4. George Pickens - 722.0 air yards</li>
                    <li>5. Chris Olave - 713.0 air yards</li>
                  </ul>
                  <p className="mt-3 text-xs text-blue-600">
                    💡 Search for these players to see their full NextGen profile
                  </p>
                </div>
              </div>
            </Card>
          </div>
        </TabsContent>

        {/* Passing Props Tab */}
        <TabsContent value="passing">
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            {/* Pass Yards 220+ Leaders */}
            <Card className="p-6">
              <div className="mb-4 flex items-center gap-2">
                <Activity className="h-5 w-5 text-indigo-600" />
                <h2 className="text-xl font-semibold">Pass Yards 220+</h2>
              </div>
              <p className="mb-4 text-sm text-muted-foreground">
                QBs most likely to hit 220+ passing yards
              </p>
              {loadingPassYards ? (
                <div className="space-y-3">
                  {[...Array(5)].map((_, i) => (
                    <Skeleton key={i} className="h-16 w-full" />
                  ))}
                </div>
              ) : (
                <div className="space-y-2">
                  {passYardsLeaders?.map((player, index) => (
                    <div
                      key={player.player_id}
                      className="flex cursor-pointer items-center justify-between rounded-lg bg-secondary/50 p-3 transition-colors hover:bg-secondary/70"
                      onClick={() => router.push(`/player/${player.player_id}`)}
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-6 text-lg font-bold text-muted-foreground">
                          {index + 1}
                        </div>
                        <div>
                          <div className="font-semibold">{player.player_name}</div>
                          <div className="text-sm text-muted-foreground">
                            {player.position} • {player.team_abbr} • {player.games_played}G
                          </div>
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-lg font-bold text-indigo-600">
                          {player.value != null && typeof player.value === 'number'
                            ? player.value.toFixed(1)
                            : '0.0'}
                          %
                        </div>
                        <div className="text-xs text-muted-foreground">hit rate</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>

            {/* Pass TDs 2+ Leaders */}
            <Card className="p-6">
              <div className="mb-4 flex items-center gap-2">
                <Zap className="h-5 w-5 text-yellow-600" />
                <h2 className="text-xl font-semibold">Pass TDs 2+</h2>
              </div>
              <p className="mb-4 text-sm text-muted-foreground">
                QBs most likely to throw 2+ touchdowns
              </p>
              {loadingPassTd ? (
                <div className="space-y-3">
                  {[...Array(5)].map((_, i) => (
                    <Skeleton key={i} className="h-16 w-full" />
                  ))}
                </div>
              ) : (
                <div className="space-y-2">
                  {passTdLeaders?.map((player, index) => (
                    <div
                      key={player.player_id}
                      className="flex cursor-pointer items-center justify-between rounded-lg bg-secondary/50 p-3 transition-colors hover:bg-secondary/70"
                      onClick={() => router.push(`/player/${player.player_id}`)}
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-6 text-lg font-bold text-muted-foreground">
                          {index + 1}
                        </div>
                        <div>
                          <div className="font-semibold">{player.player_name}</div>
                          <div className="text-sm text-muted-foreground">
                            {player.position} • {player.team_abbr} • {player.games_played}G
                          </div>
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-lg font-bold text-yellow-600">
                          {player.value != null && typeof player.value === 'number'
                            ? player.value.toFixed(1)
                            : '0.0'}
                          %
                        </div>
                        <div className="text-xs text-muted-foreground">hit rate</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </TabsContent>

        {/* Rushing Props Tab */}
        <TabsContent value="rushing">
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            {/* Rush Yards 50+ Leaders */}
            <Card className="p-6">
              <div className="mb-4 flex items-center gap-2">
                <Users className="h-5 w-5 text-orange-600" />
                <h2 className="text-xl font-semibold">Rush Yards 50+</h2>
              </div>
              <p className="mb-4 text-sm text-muted-foreground">
                Players most likely to hit 50+ rushing yards
              </p>
              {loadingRushYards ? (
                <div className="space-y-3">
                  {[...Array(5)].map((_, i) => (
                    <Skeleton key={i} className="h-16 w-full" />
                  ))}
                </div>
              ) : (
                <div className="space-y-2">
                  {rushYardsLeaders?.map((player, index) => (
                    <div
                      key={player.player_id}
                      className="flex cursor-pointer items-center justify-between rounded-lg bg-secondary/50 p-3 transition-colors hover:bg-secondary/70"
                      onClick={() => router.push(`/player/${player.player_id}`)}
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-6 text-lg font-bold text-muted-foreground">
                          {index + 1}
                        </div>
                        <div>
                          <div className="font-semibold">{player.player_name}</div>
                          <div className="text-sm text-muted-foreground">
                            {player.position} • {player.team_abbr} • {player.games_played}G
                          </div>
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-lg font-bold text-orange-600">
                          {player.value != null && typeof player.value === 'number'
                            ? player.value.toFixed(1)
                            : '0.0'}
                          %
                        </div>
                        <div className="text-xs text-muted-foreground">hit rate</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>

            {/* Anytime TD Scorers */}
            <Card className="p-6">
              <div className="mb-4 flex items-center gap-2">
                <Zap className="h-5 w-5 text-amber-600" />
                <h2 className="text-xl font-semibold">Anytime TD (Rushing)</h2>
              </div>
              <p className="mb-4 text-sm text-muted-foreground">
                Players most likely to score a rushing TD
              </p>
              {loadingTD ? (
                <div className="space-y-3">
                  {[...Array(5)].map((_, i) => (
                    <Skeleton key={i} className="h-16 w-full" />
                  ))}
                </div>
              ) : (
                <div className="space-y-2">
                  {tdLeaders
                    ?.slice(0, 10)
                    .filter((p) => ['RB', 'QB'].includes(p.position))
                    .map((player, index) => (
                      <div
                        key={player.player_id}
                        className="flex cursor-pointer items-center justify-between rounded-lg bg-secondary/50 p-3 transition-colors hover:bg-secondary/70"
                        onClick={() => router.push(`/player/${player.player_id}`)}
                      >
                        <div className="flex items-center gap-3">
                          <div className="w-6 text-lg font-bold text-muted-foreground">
                            {index + 1}
                          </div>
                          <div>
                            <div className="font-semibold">{player.player_name}</div>
                            <div className="text-sm text-muted-foreground">
                              {player.position} • {player.team_abbr} • {player.games_played}G
                            </div>
                          </div>
                        </div>
                        <div className="text-right">
                          <div className="text-lg font-bold text-amber-600">
                            {player.value != null && typeof player.value === 'number'
                              ? player.value.toFixed(1)
                              : '0.0'}
                            %
                          </div>
                          <div className="text-xs text-muted-foreground">TD rate</div>
                        </div>
                      </div>
                    ))}
                </div>
              )}
            </Card>
          </div>
        </TabsContent>

        {/* Receiving Props Tab */}
        <TabsContent value="receiving">
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            {/* Rec Yards 75+ Leaders */}
            <Card className="p-6">
              <div className="mb-4 flex items-center gap-2">
                <Target className="h-5 w-5 text-purple-600" />
                <h2 className="text-xl font-semibold">Rec Yards 75+</h2>
              </div>
              <p className="mb-4 text-sm text-muted-foreground">
                Most likely to hit receiving yards over 75.5
              </p>
              {loadingRecYards ? (
                <div className="space-y-3">
                  {[...Array(5)].map((_, i) => (
                    <Skeleton key={i} className="h-16 w-full" />
                  ))}
                </div>
              ) : (
                <div className="space-y-2">
                  {recYardsLeaders?.map((player, index) => (
                    <div
                      key={player.player_id}
                      className="flex cursor-pointer items-center justify-between rounded-lg bg-secondary/50 p-3 transition-colors hover:bg-secondary/70"
                      onClick={() => router.push(`/player/${player.player_id}`)}
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-6 text-lg font-bold text-muted-foreground">
                          {index + 1}
                        </div>
                        <div>
                          <div className="font-semibold">{player.player_name}</div>
                          <div className="text-sm text-muted-foreground">
                            {player.position} • {player.team_abbr} • {player.games_played}G
                          </div>
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-lg font-bold text-purple-600">
                          {player.value != null && typeof player.value === 'number'
                            ? player.value.toFixed(1)
                            : '0.0'}
                          %
                        </div>
                        <div className="text-xs text-muted-foreground">hit rate</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>

            {/* Receptions 5+ Leaders */}
            <Card className="p-6">
              <div className="mb-4 flex items-center gap-2">
                <Target className="h-5 w-5 text-teal-600" />
                <h2 className="text-xl font-semibold">Receptions 5+</h2>
              </div>
              <p className="mb-4 text-sm text-muted-foreground">Most likely to catch 5+ passes</p>
              {loadingReceptions ? (
                <div className="space-y-3">
                  {[...Array(5)].map((_, i) => (
                    <Skeleton key={i} className="h-16 w-full" />
                  ))}
                </div>
              ) : (
                <div className="space-y-2">
                  {receptionsLeaders?.map((player, index) => (
                    <div
                      key={player.player_id}
                      className="flex cursor-pointer items-center justify-between rounded-lg bg-secondary/50 p-3 transition-colors hover:bg-secondary/70"
                      onClick={() => router.push(`/player/${player.player_id}`)}
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-6 text-lg font-bold text-muted-foreground">
                          {index + 1}
                        </div>
                        <div>
                          <div className="font-semibold">{player.player_name}</div>
                          <div className="text-sm text-muted-foreground">
                            {player.position} • {player.team_abbr} • {player.games_played}G
                          </div>
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-lg font-bold text-teal-600">
                          {player.value != null && typeof player.value === 'number'
                            ? player.value.toFixed(1)
                            : '0.0'}
                          %
                        </div>
                        <div className="text-xs text-muted-foreground">hit rate</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </TabsContent>

        {/* Touchdowns Tab */}
        <TabsContent value="td">
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            {/* Anytime TD Leaders */}
            <Card className="p-6">
              <div className="mb-4 flex items-center gap-2">
                <Zap className="h-5 w-5 text-amber-600" />
                <h2 className="text-xl font-semibold">Anytime TD Scorers</h2>
              </div>
              <p className="mb-4 text-sm text-muted-foreground">
                Players most likely to score a touchdown
              </p>
              {loadingTD ? (
                <div className="space-y-3">
                  {[...Array(5)].map((_, i) => (
                    <Skeleton key={i} className="h-16 w-full" />
                  ))}
                </div>
              ) : (
                <div className="space-y-2">
                  {tdLeaders?.map((player, index) => (
                    <div
                      key={player.player_id}
                      className="flex cursor-pointer items-center justify-between rounded-lg bg-secondary/50 p-3 transition-colors hover:bg-secondary/70"
                      onClick={() => router.push(`/player/${player.player_id}`)}
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-6 text-lg font-bold text-muted-foreground">
                          {index + 1}
                        </div>
                        <div>
                          <div className="font-semibold">{player.player_name}</div>
                          <div className="text-sm text-muted-foreground">
                            {player.position} • {player.team_abbr} • {player.games_played}G
                          </div>
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-lg font-bold text-amber-600">
                          {player.value != null && typeof player.value === 'number'
                            ? player.value.toFixed(1)
                            : '0.0'}
                          %
                        </div>
                        <div className="text-xs text-muted-foreground">TD rate</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>

            {/* Boom Rate Leaders */}
            <Card className="p-6">
              <div className="mb-4 flex items-center gap-2">
                <TrendingUp className="h-5 w-5 text-emerald-600" />
                <h2 className="text-xl font-semibold">Boom Players (20+ FP)</h2>
              </div>
              <p className="mb-4 text-sm text-muted-foreground">
                Highest upside - best for DFS tournaments and parlays
              </p>
              {loadingBoom ? (
                <div className="space-y-3">
                  {[...Array(5)].map((_, i) => (
                    <Skeleton key={i} className="h-16 w-full" />
                  ))}
                </div>
              ) : (
                <div className="space-y-2">
                  {boomLeaders?.map((player, index) => (
                    <div
                      key={player.player_id}
                      className="flex cursor-pointer items-center justify-between rounded-lg bg-secondary/50 p-3 transition-colors hover:bg-secondary/70"
                      onClick={() => router.push(`/player/${player.player_id}`)}
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-6 text-lg font-bold text-muted-foreground">
                          {index + 1}
                        </div>
                        <div>
                          <div className="font-semibold">{player.player_name}</div>
                          <div className="text-sm text-muted-foreground">
                            {player.position} • {player.team_abbr} • {player.games_played}G
                          </div>
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-lg font-bold text-emerald-600">
                          {player.value != null && typeof player.value === 'number'
                            ? player.value.toFixed(1)
                            : '0.0'}
                          %
                        </div>
                        <div className="text-xs text-muted-foreground">boom rate</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </TabsContent>
      </Tabs>

      {/* Info Card */}
      <Card className="mt-8 border-blue-200 bg-gradient-to-r from-blue-50 to-purple-50 p-6">
        <div className="flex items-start gap-3">
          <BarChart3 className="mt-0.5 h-5 w-5 text-blue-600" />
          <div>
            <h3 className="mb-2 font-semibold">How to Use Betting Analytics</h3>
            <ul className="space-y-1 text-sm text-muted-foreground">
              <li>
                • <strong>NextGen Stats</strong>: Air yards and YAC provide deeper insights into
                receiving roles
              </li>
              <li>
                • <strong>Target Share</strong>: Higher % = more opportunities and safer prop bets
              </li>
              <li>
                • <strong>Game Environment</strong>: Vegas lines and weather conditions affect prop
                values
              </li>
              <li>
                • <strong>Weather Impact</strong>: Wind 15+ mph and precipitation reduce passing
                efficiency
              </li>
              <li>
                • <strong>Vegas Lines</strong>: High O/U = more opportunities, spread indicates game
                pace
              </li>
              <li>
                • <strong>Passing Props</strong>: QBs hitting yard/TD/completion thresholds
              </li>
              <li>
                • <strong>Rushing Props</strong>: RBs and dual-threat QBs hitting rush yard targets
              </li>
              <li>
                • <strong>Receiving Props</strong>: WRs/TEs hitting reception and yard benchmarks
              </li>
              <li>
                • <strong>Hit Rates</strong>: % of games player exceeds the threshold
              </li>
              <li>
                • <strong>Consistency Score</strong>: Higher = more predictable (safer bets)
              </li>
              <li>• Click any player to see detailed prop analysis with NextGen data</li>
            </ul>
          </div>
        </div>
      </Card>
    </div>
  )
}
