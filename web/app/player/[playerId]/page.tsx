'use client'

import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useParams, useRouter } from 'next/navigation'
import {
  ArrowLeft,
  Sparkles,
  Star,
  DollarSign,
  Target,
  TrendingUp as TrendingUpIcon,
  Users,
  Activity,
  Wind,
  Zap,
  Eye,
} from 'lucide-react'
import { Card } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { MetricPill } from '@/components/metric-pill'
import { TrendTag } from '@/components/trend-tag'
import { MiniChart } from '@/components/mini-chart'
import { AIExplainDrawer } from '@/components/ai-explain-drawer'
import { useWatchlist } from '@/hooks/use-watchlist'
import { api, PlayerDetail, PlayerStatsResponse } from '@/lib/api'

export default function PlayerPage() {
  const params = useParams()
  const router = useRouter()
  const playerId = params.playerId as string
  const [aiDrawerOpen, setAiDrawerOpen] = useState(false)
  const { addPlayer, removePlayer, isInWatchlist } = useWatchlist()

  const { data: player, isLoading } = useQuery<PlayerDetail>({
    queryKey: ['player', playerId],
    queryFn: () => api.getPlayer(playerId),
  })

  const { data: statsResponse } = useQuery<PlayerStatsResponse>({
    queryKey: ['player-stats', playerId],
    queryFn: () => api.getPlayerStats(playerId, { last_n_games: 10 }),
    enabled: !!playerId,
  })

  // Fetch betting stats
  const { data: bettingStats } = useQuery({
    queryKey: ['betting-stats', playerId],
    queryFn: async () => {
      const res = await fetch(`http://localhost:8000/v1/betting/player/${playerId}?season=2025`)
      if (!res.ok) throw new Error('Failed to fetch betting stats')
      return res.json()
    },
    enabled: !!playerId,
  })

  const stats = statsResponse?.items || []
  const inWatchlist = player ? isInWatchlist(player.player_id.toString()) : false

  const handleWatchlistToggle = () => {
    if (!player) return
    if (inWatchlist) {
      removePlayer(player.player_id.toString())
    } else {
      addPlayer({
        id: player.player_id.toString(),
        name: player.name,
        team: player.team_abbr || '',
        position: player.position,
      })
    }
  }

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <div className="text-center">
          <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-blue-600 border-r-transparent"></div>
          <p className="mt-2 text-slate-500">Loading player...</p>
        </div>
      </div>
    )
  }

  // Chart data from actual game stats
  const chartData = stats
    .map((game) => ({
      name: `W${game.week}`,
      value: game.fantasy_points_ppr || 0,
    }))
    .reverse() // Reverse to show oldest to newest

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="border-b border-slate-200 bg-white">
        <div className="container mx-auto px-4 py-4">
          <Button variant="ghost" onClick={() => router.back()}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back
          </Button>
        </div>
      </header>

      <main className="container mx-auto px-4 py-8">
        {/* Player Header */}
        <Card className="mb-6 p-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h1 className="text-3xl font-bold text-slate-900">{player?.name}</h1>
              <div className="mt-2 flex flex-wrap gap-2">
                <MetricPill label="Position" value={player?.position || 'N/A'} />
                <MetricPill label="Team" value={player?.team_abbr || 'N/A'} variant="secondary" />
                {player?.age && <MetricPill label="Age" value={player.age} variant="secondary" />}
                {player?.trend_status && <TrendTag status={player.trend_status} />}
              </div>
            </div>
            <div className="flex gap-2">
              <Button variant={inWatchlist ? 'default' : 'outline'} onClick={handleWatchlistToggle}>
                <Star className={`mr-2 h-4 w-4 ${inWatchlist ? 'fill-current' : ''}`} />
                {inWatchlist ? 'In Watchlist' : 'Add to Watchlist'}
              </Button>
              <Button variant="outline" onClick={() => setAiDrawerOpen(true)}>
                <Sparkles className="mr-2 h-4 w-4" />
                AI Explain
              </Button>
            </div>
          </div>
        </Card>

        <Tabs defaultValue="stats" className="space-y-6">
          <TabsList className="grid w-full grid-cols-4">
            <TabsTrigger value="stats">Stats</TabsTrigger>
            <TabsTrigger value="betting">Betting</TabsTrigger>
            <TabsTrigger value="trends">Trends</TabsTrigger>
            <TabsTrigger value="matchup">Matchup</TabsTrigger>
          </TabsList>

          <TabsContent value="stats">
            {/* Position-Specific NFL Stats */}
            <div className="space-y-6">
              {/* QB Stats */}
              {player?.position === 'QB' && bettingStats && (
                <>
                  <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                    <Card className="p-6">
                      <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">
                        <Activity className="h-5 w-5 text-indigo-600" />
                        Passing Statistics
                      </h3>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <div className="text-sm text-muted-foreground">Avg Pass Yards</div>
                          <div className="text-3xl font-bold text-indigo-600">
                            {bettingStats.avg_pass_yards?.toFixed(1) || '0'}
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">per game</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">Avg Pass TDs</div>
                          <div className="text-3xl font-bold text-yellow-600">
                            {bettingStats.avg_pass_td?.toFixed(2) || '0'}
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">per game</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">Completions</div>
                          <div className="text-3xl font-bold text-teal-600">
                            {bettingStats.avg_pass_completions?.toFixed(1) || '0'}
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">per game</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">Interceptions</div>
                          <div className="text-3xl font-bold text-red-600">
                            {bettingStats.avg_interceptions?.toFixed(2) || '0'}
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">per game</div>
                        </div>
                      </div>
                    </Card>

                    {(bettingStats.avg_rush_yards || 0) > 0 && (
                      <Card className="p-6">
                        <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">
                          <Users className="h-5 w-5 text-orange-600" />
                          Rushing Statistics (Dual-Threat)
                        </h3>
                        <div className="grid grid-cols-2 gap-4">
                          <div>
                            <div className="text-sm text-muted-foreground">Avg Rush Yards</div>
                            <div className="text-3xl font-bold text-orange-600">
                              {bettingStats.avg_rush_yards?.toFixed(1) || '0'}
                            </div>
                            <div className="mt-1 text-xs text-muted-foreground">per game</div>
                          </div>
                          <div>
                            <div className="text-sm text-muted-foreground">Rush Attempts</div>
                            <div className="text-3xl font-bold text-orange-600">
                              {bettingStats.avg_rush_attempts?.toFixed(1) || '0'}
                            </div>
                            <div className="mt-1 text-xs text-muted-foreground">per game</div>
                          </div>
                        </div>
                      </Card>
                    )}
                  </div>

                  <Card className="p-6">
                    <h3 className="mb-4 text-lg font-semibold">
                      Season Summary ({bettingStats.games_played} games)
                    </h3>
                    <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
                      <div className="rounded-lg bg-indigo-50 p-3 text-center">
                        <div className="text-sm text-muted-foreground">Total Pass Yards</div>
                        <div className="text-2xl font-bold text-indigo-600">
                          {(
                            (bettingStats.avg_pass_yards || 0) * (bettingStats.games_played || 0) ||
                            0
                          ).toFixed(0)}
                        </div>
                      </div>
                      <div className="rounded-lg bg-yellow-50 p-3 text-center">
                        <div className="text-sm text-muted-foreground">Total Pass TDs</div>
                        <div className="text-2xl font-bold text-yellow-600">
                          {(
                            (bettingStats.avg_pass_td || 0) * (bettingStats.games_played || 0) || 0
                          ).toFixed(0)}
                        </div>
                      </div>
                      <div className="rounded-lg bg-teal-50 p-3 text-center">
                        <div className="text-sm text-muted-foreground">Total Completions</div>
                        <div className="text-2xl font-bold text-teal-600">
                          {(
                            (bettingStats.avg_pass_completions || 0) *
                              (bettingStats.games_played || 0) || 0
                          ).toFixed(0)}
                        </div>
                      </div>
                      <div className="rounded-lg bg-red-50 p-3 text-center">
                        <div className="text-sm text-muted-foreground">Total INTs</div>
                        <div className="text-2xl font-bold text-red-600">
                          {(
                            (bettingStats.avg_interceptions || 0) *
                              (bettingStats.games_played || 0) || 0
                          ).toFixed(0)}
                        </div>
                      </div>
                    </div>
                  </Card>
                </>
              )}

              {/* RB Stats */}
              {player?.position === 'RB' && bettingStats && (
                <>
                  <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                    <Card className="p-6">
                      <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">
                        <Users className="h-5 w-5 text-orange-600" />
                        Rushing Statistics
                      </h3>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <div className="text-sm text-muted-foreground">Avg Rush Yards</div>
                          <div className="text-3xl font-bold text-orange-600">
                            {bettingStats.avg_rush_yards?.toFixed(1) || '0'}
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">per game</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">Carries</div>
                          <div className="text-3xl font-bold text-orange-600">
                            {bettingStats.avg_rush_attempts?.toFixed(1) || '0'}
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">per game</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">YPC</div>
                          <div className="text-3xl font-bold text-orange-600">
                            {(
                              (bettingStats.avg_rush_yards || 0) /
                                (bettingStats.avg_rush_attempts || 1) || 0
                            ).toFixed(2)}
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">yards per carry</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">Rush TD Rate</div>
                          <div className="text-3xl font-bold text-amber-600">
                            {bettingStats.anytime_td_rate?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">games with TD</div>
                        </div>
                      </div>
                    </Card>

                    <Card className="p-6">
                      <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">
                        <Target className="h-5 w-5 text-purple-600" />
                        Receiving Statistics
                      </h3>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <div className="text-sm text-muted-foreground">Avg Rec Yards</div>
                          <div className="text-3xl font-bold text-purple-600">
                            {bettingStats.avg_rec_yards?.toFixed(1) || '0'}
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">per game</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">Receptions</div>
                          <div className="text-3xl font-bold text-teal-600">
                            {bettingStats.avg_receptions?.toFixed(1) || '0'}
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">per game</div>
                        </div>
                      </div>
                    </Card>
                  </div>

                  <Card className="p-6">
                    <h3 className="mb-4 text-lg font-semibold">
                      Season Summary ({bettingStats.games_played} games)
                    </h3>
                    <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
                      <div className="rounded-lg bg-orange-50 p-3 text-center">
                        <div className="text-sm text-muted-foreground">Total Rush Yards</div>
                        <div className="text-2xl font-bold text-orange-600">
                          {(
                            (bettingStats.avg_rush_yards || 0) * (bettingStats.games_played || 0) ||
                            0
                          ).toFixed(0)}
                        </div>
                      </div>
                      <div className="rounded-lg bg-purple-50 p-3 text-center">
                        <div className="text-sm text-muted-foreground">Total Rec Yards</div>
                        <div className="text-2xl font-bold text-purple-600">
                          {(
                            (bettingStats.avg_rec_yards || 0) * (bettingStats.games_played || 0) ||
                            0
                          ).toFixed(0)}
                        </div>
                      </div>
                      <div className="rounded-lg bg-pink-50 p-3 text-center">
                        <div className="text-sm text-muted-foreground">Total Yards</div>
                        <div className="text-2xl font-bold text-pink-600">
                          {(
                            ((bettingStats.avg_rush_yards || 0) +
                              (bettingStats.avg_rec_yards || 0)) *
                              (bettingStats.games_played || 0) || 0
                          ).toFixed(0)}
                        </div>
                      </div>
                      <div className="rounded-lg bg-teal-50 p-3 text-center">
                        <div className="text-sm text-muted-foreground">Total Receptions</div>
                        <div className="text-2xl font-bold text-teal-600">
                          {(
                            (bettingStats.avg_receptions || 0) * (bettingStats.games_played || 0) ||
                            0
                          ).toFixed(0)}
                        </div>
                      </div>
                    </div>
                  </Card>
                </>
              )}

              {/* WR/TE Stats */}
              {(player?.position === 'WR' || player?.position === 'TE') && bettingStats && (
                <>
                  <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                    <Card className="p-6">
                      <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">
                        <Target className="h-5 w-5 text-purple-600" />
                        Receiving Statistics
                      </h3>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <div className="text-sm text-muted-foreground">Avg Rec Yards</div>
                          <div className="text-3xl font-bold text-purple-600">
                            {bettingStats.avg_rec_yards?.toFixed(1) || '0'}
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">per game</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">Receptions</div>
                          <div className="text-3xl font-bold text-teal-600">
                            {bettingStats.avg_receptions?.toFixed(1) || '0'}
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">per game</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">YPR (Yards/Rec)</div>
                          <div className="text-3xl font-bold text-blue-600">
                            {(
                              (bettingStats.avg_rec_yards || 0) /
                                (bettingStats.avg_receptions || 1) || 0
                            ).toFixed(1)}
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">per reception</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">TD Rate</div>
                          <div className="text-3xl font-bold text-amber-600">
                            {bettingStats.anytime_td_rate?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">games with TD</div>
                        </div>
                      </div>
                    </Card>

                    <Card className="p-6">
                      <h3 className="mb-4 text-lg font-semibold">Performance Breakdown</h3>
                      <div className="space-y-4">
                        <div>
                          <div className="mb-1 flex justify-between text-sm">
                            <span className="text-muted-foreground">25+ Yard Games</span>
                            <span className="font-semibold">
                              {bettingStats.rec_yards_over_25?.toFixed(0)}%
                            </span>
                          </div>
                          <div className="h-2 w-full rounded-full bg-gray-200">
                            <div
                              className="h-2 rounded-full bg-purple-600"
                              style={{ width: `${bettingStats.rec_yards_over_25 || 0}%` }}
                            ></div>
                          </div>
                        </div>
                        <div>
                          <div className="mb-1 flex justify-between text-sm">
                            <span className="text-muted-foreground">50+ Yard Games</span>
                            <span className="font-semibold">
                              {bettingStats.rec_yards_over_50?.toFixed(0)}%
                            </span>
                          </div>
                          <div className="h-2 w-full rounded-full bg-gray-200">
                            <div
                              className="h-2 rounded-full bg-purple-600"
                              style={{ width: `${bettingStats.rec_yards_over_50 || 0}%` }}
                            ></div>
                          </div>
                        </div>
                        <div>
                          <div className="mb-1 flex justify-between text-sm">
                            <span className="text-muted-foreground">75+ Yard Games</span>
                            <span className="font-semibold">
                              {bettingStats.rec_yards_over_75?.toFixed(0)}%
                            </span>
                          </div>
                          <div className="h-2 w-full rounded-full bg-gray-200">
                            <div
                              className="h-2 rounded-full bg-purple-600"
                              style={{ width: `${bettingStats.rec_yards_over_75 || 0}%` }}
                            ></div>
                          </div>
                        </div>
                        <div>
                          <div className="mb-1 flex justify-between text-sm">
                            <span className="text-muted-foreground">100+ Yard Games</span>
                            <span className="font-semibold">
                              {bettingStats.rec_yards_over_100?.toFixed(0)}%
                            </span>
                          </div>
                          <div className="h-2 w-full rounded-full bg-gray-200">
                            <div
                              className="h-2 rounded-full bg-purple-600"
                              style={{ width: `${bettingStats.rec_yards_over_100 || 0}%` }}
                            ></div>
                          </div>
                        </div>
                      </div>
                    </Card>
                  </div>

                  <Card className="p-6">
                    <h3 className="mb-4 text-lg font-semibold">
                      Season Summary ({bettingStats.games_played} games)
                    </h3>
                    <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
                      <div className="rounded-lg bg-purple-50 p-3 text-center">
                        <div className="text-sm text-muted-foreground">Total Rec Yards</div>
                        <div className="text-2xl font-bold text-purple-600">
                          {(
                            (bettingStats.avg_rec_yards || 0) * (bettingStats.games_played || 0) ||
                            0
                          ).toFixed(0)}
                        </div>
                      </div>
                      <div className="rounded-lg bg-teal-50 p-3 text-center">
                        <div className="text-sm text-muted-foreground">Total Receptions</div>
                        <div className="text-2xl font-bold text-teal-600">
                          {(
                            (bettingStats.avg_receptions || 0) * (bettingStats.games_played || 0) ||
                            0
                          ).toFixed(0)}
                        </div>
                      </div>
                      <div className="rounded-lg bg-blue-50 p-3 text-center">
                        <div className="text-sm text-muted-foreground">Yards Per Reception</div>
                        <div className="text-2xl font-bold text-blue-600">
                          {(
                            (bettingStats.avg_rec_yards || 0) /
                              (bettingStats.avg_receptions || 1) || 0
                          ).toFixed(1)}
                        </div>
                      </div>
                      <div className="rounded-lg bg-amber-50 p-3 text-center">
                        <div className="text-sm text-muted-foreground">TD Games</div>
                        <div className="text-2xl font-bold text-amber-600">
                          {Math.round(
                            ((bettingStats.anytime_td_rate || 0) / 100) * bettingStats.games_played
                          )}
                        </div>
                      </div>
                    </div>
                  </Card>

                  {/* NextGen Stats & Usage Metrics for WR/TE */}
                  {(bettingStats.avg_air_yards ||
                    bettingStats.avg_yards_after_catch ||
                    bettingStats.avg_target_share) && (
                    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                      {/* NextGen Stats Card */}
                      {(bettingStats.avg_air_yards || bettingStats.avg_yards_after_catch) && (
                        <Card className="border-blue-200 bg-gradient-to-br from-blue-50 to-cyan-50 p-6">
                          <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold text-blue-900">
                            <Wind className="h-5 w-5 text-blue-600" />
                            NextGen Stats
                          </h3>
                          <p className="mb-4 text-sm text-blue-700">
                            Advanced tracking data from player movements and ball trajectory
                          </p>
                          <div className="grid grid-cols-2 gap-4">
                            {bettingStats.avg_air_yards && (
                              <div>
                                <div className="text-sm text-blue-700">Air Yards</div>
                                <div className="text-3xl font-bold text-blue-900">
                                  {bettingStats.avg_air_yards.toFixed(1)}
                                </div>
                                <div className="mt-1 text-xs text-blue-600">
                                  Distance ball travels in air
                                </div>
                              </div>
                            )}
                            {bettingStats.avg_yards_after_catch && (
                              <div>
                                <div className="text-sm text-blue-700">Yards After Catch</div>
                                <div className="text-3xl font-bold text-blue-900">
                                  {bettingStats.avg_yards_after_catch.toFixed(1)}
                                </div>
                                <div className="mt-1 text-xs text-blue-600">
                                  Yards gained after catch
                                </div>
                              </div>
                            )}
                          </div>
                        </Card>
                      )}

                      {/* Usage & Opportunity Card */}
                      <Card className="border-purple-200 bg-gradient-to-br from-purple-50 to-pink-50 p-6">
                        <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold text-purple-900">
                          <Activity className="h-5 w-5 text-purple-600" />
                          Usage & Opportunity
                        </h3>
                        <p className="mb-4 text-sm text-purple-700">
                          Volume metrics that indicate opportunity and involvement
                        </p>
                        <div className="grid grid-cols-2 gap-4">
                          {bettingStats.avg_target_share && (
                            <div>
                              <div className="text-sm text-purple-700">Target Share</div>
                              <div className="text-3xl font-bold text-purple-900">
                                {(bettingStats.avg_target_share * 100).toFixed(1)}%
                              </div>
                              <div className="mt-1 text-xs text-purple-600">Of team's targets</div>
                            </div>
                          )}
                          {bettingStats.avg_targets && (
                            <div>
                              <div className="text-sm text-purple-700">Avg Targets</div>
                              <div className="text-3xl font-bold text-purple-900">
                                {bettingStats.avg_targets.toFixed(1)}
                              </div>
                              <div className="mt-1 text-xs text-purple-600">per game</div>
                            </div>
                          )}
                          {bettingStats.avg_snap_share && (
                            <div>
                              <div className="text-sm text-purple-700">Snap Share</div>
                              <div className="text-3xl font-bold text-purple-900">
                                {bettingStats.avg_snap_share.toFixed(1)}%
                              </div>
                              <div className="mt-1 text-xs text-purple-600">Of offensive snaps</div>
                            </div>
                          )}
                          {bettingStats.avg_red_zone_touches && (
                            <div>
                              <div className="text-sm text-purple-700">RZ Touches</div>
                              <div className="text-3xl font-bold text-purple-900">
                                {bettingStats.avg_red_zone_touches.toFixed(1)}
                              </div>
                              <div className="mt-1 text-xs text-purple-600">per game</div>
                            </div>
                          )}
                        </div>
                      </Card>
                    </div>
                  )}
                </>
              )}

              {/* Fallback if no betting stats */}
              {!bettingStats && (
                <Card className="p-6">
                  <p className="text-center text-muted-foreground">
                    No statistics available for this player. Check the Betting tab for detailed
                    props.
                  </p>
                </Card>
              )}
            </div>
          </TabsContent>

          <TabsContent value="betting">
            {bettingStats ? (
              <div className="space-y-6">
                {/* Overview Cards */}
                <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
                  <Card className="bg-gradient-to-br from-blue-50 to-blue-100 p-6">
                    <div className="mb-2 flex items-center gap-2">
                      <Target className="h-5 w-5 text-blue-600" />
                      <h3 className="font-semibold">Consistency</h3>
                    </div>
                    <div className="text-3xl font-bold text-blue-600">
                      {bettingStats.consistency_score?.toFixed(1) || 'N/A'}
                    </div>
                    <p className="mt-1 text-sm text-muted-foreground">
                      {bettingStats.consistency_score >= 70
                        ? 'Very reliable'
                        : bettingStats.consistency_score >= 60
                          ? 'Consistent'
                          : 'Variable'}
                    </p>
                  </Card>

                  <Card className="bg-gradient-to-br from-emerald-50 to-emerald-100 p-6">
                    <div className="mb-2 flex items-center gap-2">
                      <TrendingUpIcon className="h-5 w-5 text-emerald-600" />
                      <h3 className="font-semibold">Boom Rate</h3>
                    </div>
                    <div className="text-3xl font-bold text-emerald-600">
                      {bettingStats.boom_rate?.toFixed(1) || '0'}%
                    </div>
                    <p className="mt-1 text-sm text-muted-foreground">20+ FP games</p>
                  </Card>

                  <Card className="bg-gradient-to-br from-amber-50 to-amber-100 p-6">
                    <div className="mb-2 flex items-center gap-2">
                      <Sparkles className="h-5 w-5 text-amber-600" />
                      <h3 className="font-semibold">TD Rate</h3>
                    </div>
                    <div className="text-3xl font-bold text-amber-600">
                      {bettingStats.anytime_td_rate?.toFixed(1) || '0'}%
                    </div>
                    <p className="mt-1 text-sm text-muted-foreground">Anytime TD scorer</p>
                  </Card>
                </div>

                {/* Passing Props for QBs */}
                {player?.position === 'QB' && (
                  <>
                    <Card className="p-6">
                      <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">
                        <DollarSign className="h-5 w-5 text-indigo-600" />
                        Passing Yards Props Hit Rates
                      </h3>
                      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
                        <div>
                          <div className="text-sm text-muted-foreground">O/150.5 Pass Yds</div>
                          <div className="text-2xl font-bold text-indigo-600">
                            {bettingStats.pass_yards_over_150?.toFixed(1) || '0'}%
                          </div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">O/200.5 Pass Yds</div>
                          <div className="text-2xl font-bold text-indigo-600">
                            {bettingStats.pass_yards_over_200?.toFixed(1) || '0'}%
                          </div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">O/250.5 Pass Yds</div>
                          <div className="text-2xl font-bold text-indigo-600">
                            {bettingStats.pass_yards_over_250?.toFixed(1) || '0'}%
                          </div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">O/300.5 Pass Yds</div>
                          <div className="text-2xl font-bold text-indigo-600">
                            {bettingStats.pass_yards_over_300?.toFixed(1) || '0'}%
                          </div>
                        </div>
                      </div>
                      <div className="mt-4 rounded-lg bg-indigo-50 p-4">
                        <div className="text-sm">
                          <span className="text-muted-foreground">Season Average:</span>{' '}
                          <strong className="text-indigo-600">
                            {bettingStats.avg_pass_yards?.toFixed(1) || '0'} yards/game
                          </strong>
                        </div>
                      </div>
                    </Card>

                    <Card className="p-6">
                      <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">
                        <Sparkles className="h-5 w-5 text-yellow-600" />
                        Passing TDs Props Hit Rates
                      </h3>
                      <div className="grid grid-cols-3 gap-4">
                        <div>
                          <div className="text-sm text-muted-foreground">1+ Pass TDs</div>
                          <div className="text-2xl font-bold text-yellow-600">
                            {bettingStats.pass_td_1_plus?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">Most common line</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">2+ Pass TDs</div>
                          <div className="text-2xl font-bold text-yellow-600">
                            {bettingStats.pass_td_2_plus?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">Good game target</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">3+ Pass TDs</div>
                          <div className="text-2xl font-bold text-yellow-600">
                            {bettingStats.pass_td_3_plus?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">
                            Elite performance
                          </div>
                        </div>
                      </div>
                      <div className="mt-4 rounded-lg bg-yellow-50 p-4">
                        <div className="text-sm">
                          <span className="text-muted-foreground">Season Average:</span>{' '}
                          <strong className="text-yellow-600">
                            {bettingStats.avg_pass_td?.toFixed(2) || '0'} TDs/game
                          </strong>
                        </div>
                      </div>
                    </Card>

                    <Card className="p-6">
                      <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">
                        <Target className="h-5 w-5 text-teal-600" />
                        Completions Props Hit Rates
                      </h3>
                      <div className="grid grid-cols-3 gap-4">
                        <div>
                          <div className="text-sm text-muted-foreground">15+ Completions</div>
                          <div className="text-2xl font-bold text-teal-600">
                            {bettingStats.pass_cmp_15_plus?.toFixed(1) || '0'}%
                          </div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">20+ Completions</div>
                          <div className="text-2xl font-bold text-teal-600">
                            {bettingStats.pass_cmp_20_plus?.toFixed(1) || '0'}%
                          </div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">25+ Completions</div>
                          <div className="text-2xl font-bold text-teal-600">
                            {bettingStats.pass_cmp_25_plus?.toFixed(1) || '0'}%
                          </div>
                        </div>
                      </div>
                      <div className="mt-4 rounded-lg bg-teal-50 p-4">
                        <div className="text-sm">
                          <span className="text-muted-foreground">Season Average:</span>{' '}
                          <strong className="text-teal-600">
                            {bettingStats.avg_pass_completions?.toFixed(1) || '0'} completions/game
                          </strong>
                        </div>
                      </div>
                    </Card>

                    <Card className="p-6">
                      <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">
                        <Target className="h-5 w-5 text-red-600" />
                        Interceptions Props
                      </h3>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <div className="text-sm text-muted-foreground">0.5+ INTs</div>
                          <div className="text-2xl font-bold text-red-600">
                            {bettingStats.ints_0_5_plus?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">1 or more INTs</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">1+ INTs</div>
                          <div className="text-2xl font-bold text-red-600">
                            {bettingStats.ints_1_plus?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">Same as 0.5+</div>
                        </div>
                      </div>
                      <div className="mt-4 rounded-lg bg-red-50 p-4">
                        <div className="text-sm">
                          <span className="text-muted-foreground">Season Average:</span>{' '}
                          <strong className="text-red-600">
                            {bettingStats.avg_interceptions?.toFixed(2) || '0'} INTs/game
                          </strong>
                          <span className="ml-4 text-muted-foreground">Lower is better</span>
                        </div>
                      </div>
                    </Card>

                    {/* QB Combo Props */}
                    <Card className="p-6">
                      <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">
                        <TrendingUpIcon className="h-5 w-5 text-purple-600" />
                        QB Combo Props
                      </h3>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <div className="text-sm text-muted-foreground">
                            Pass + Rush Yards 200+
                          </div>
                          <div className="text-2xl font-bold text-purple-600">
                            {bettingStats.pass_rush_yards_combined?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">
                            Dual-threat performance
                          </div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">Total TDs (Any Type)</div>
                          <div className="text-2xl font-bold text-purple-600">
                            {bettingStats.total_td_rate?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">Pass or Rush TD</div>
                        </div>
                      </div>
                      {(bettingStats.avg_rush_yards || 0) > 5 && (
                        <div className="mt-4 rounded-lg bg-purple-50 p-4">
                          <div className="text-sm">
                            <span className="text-muted-foreground">Rush Average:</span>{' '}
                            <strong className="text-purple-600">
                              {bettingStats.avg_rush_yards?.toFixed(1) || '0'} rush yds/game
                            </strong>
                            <span className="ml-2 text-muted-foreground">💪 Dual-threat QB</span>
                          </div>
                        </div>
                      )}
                    </Card>
                  </>
                )}

                {/* Receiving Props - Enhanced */}
                {player?.position !== 'QB' && (
                  <>
                    <Card className="p-6">
                      <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">
                        <Target className="h-5 w-5 text-purple-600" />
                        Receiving Yards Props Hit Rates
                      </h3>
                      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
                        <div>
                          <div className="text-sm text-muted-foreground">O/25.5 Rec Yds</div>
                          <div className="text-2xl font-bold text-purple-600">
                            {bettingStats.rec_yards_over_25?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">Safe bet</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">O/50.5 Rec Yds</div>
                          <div className="text-2xl font-bold text-purple-600">
                            {bettingStats.rec_yards_over_50?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">Common line</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">O/75.5 Rec Yds</div>
                          <div className="text-2xl font-bold text-purple-600">
                            {bettingStats.rec_yards_over_75?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">Good game</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">O/100.5 Rec Yds</div>
                          <div className="text-2xl font-bold text-purple-600">
                            {bettingStats.rec_yards_over_100?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">Elite game</div>
                        </div>
                      </div>
                      <div className="mt-4 rounded-lg bg-purple-50 p-4">
                        <div className="text-sm">
                          <span className="text-muted-foreground">Season Average:</span>{' '}
                          <strong className="text-purple-600">
                            {bettingStats.avg_rec_yards?.toFixed(1) || '0'} yards/game
                          </strong>
                        </div>
                      </div>
                    </Card>

                    <Card className="p-6">
                      <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">
                        <Target className="h-5 w-5 text-teal-600" />
                        Receptions Props Hit Rates
                      </h3>
                      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
                        <div>
                          <div className="text-sm text-muted-foreground">3+ Receptions</div>
                          <div className="text-2xl font-bold text-teal-600">
                            {bettingStats.receptions_over_3?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">Very safe</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">5+ Receptions</div>
                          <div className="text-2xl font-bold text-teal-600">
                            {bettingStats.receptions_over_5?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">Target hog</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">7+ Receptions</div>
                          <div className="text-2xl font-bold text-teal-600">
                            {bettingStats.receptions_over_7?.toFixed(1) || '0'}%
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">High volume</div>
                        </div>
                        <div>
                          <div className="text-sm text-muted-foreground">Avg Receptions</div>
                          <div className="text-2xl font-bold text-teal-600">
                            {bettingStats.avg_receptions?.toFixed(1) || '0'}
                          </div>
                          <div className="mt-1 text-xs text-muted-foreground">Per game</div>
                        </div>
                      </div>
                      <div className="mt-4 rounded-lg bg-teal-50 p-4">
                        <div className="flex gap-4 text-sm">
                          <span>
                            <span className="text-muted-foreground">O/4.5 Rec:</span>{' '}
                            <strong className="text-teal-600">
                              {bettingStats.receptions_over_4?.toFixed(1) || '0'}%
                            </strong>
                          </span>
                          <span>
                            <span className="text-muted-foreground">O/6.5 Rec:</span>{' '}
                            <strong className="text-teal-600">
                              {bettingStats.receptions_over_6?.toFixed(1) || '0'}%
                            </strong>
                          </span>
                        </div>
                      </div>
                    </Card>
                  </>
                )}

                {/* Rushing Props - Enhanced for RBs and QBs */}
                {(player?.position === 'RB' ||
                  (player?.position === 'QB' && (bettingStats.avg_rush_yards || 0) > 5)) && (
                  <Card className="p-6">
                    <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">
                      <Users className="h-5 w-5 text-orange-600" />
                      Rushing Props Hit Rates
                    </h3>
                    <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
                      <div>
                        <div className="text-sm text-muted-foreground">O/25.5 Rush Yds</div>
                        <div className="text-2xl font-bold text-orange-600">
                          {bettingStats.rush_yards_over_25?.toFixed(1) || '0'}%
                        </div>
                        <div className="mt-1 text-xs text-muted-foreground">Low bar</div>
                      </div>
                      <div>
                        <div className="text-sm text-muted-foreground">O/50.5 Rush Yds</div>
                        <div className="text-2xl font-bold text-orange-600">
                          {bettingStats.rush_yards_over_50?.toFixed(1) || '0'}%
                        </div>
                        <div className="mt-1 text-xs text-muted-foreground">Common line</div>
                      </div>
                      <div>
                        <div className="text-sm text-muted-foreground">O/75.5 Rush Yds</div>
                        <div className="text-2xl font-bold text-orange-600">
                          {bettingStats.rush_yards_over_75?.toFixed(1) || '0'}%
                        </div>
                        <div className="mt-1 text-xs text-muted-foreground">Strong game</div>
                      </div>
                      <div>
                        <div className="text-sm text-muted-foreground">O/100.5 Rush Yds</div>
                        <div className="text-2xl font-bold text-orange-600">
                          {bettingStats.rush_yards_over_100?.toFixed(1) || '0'}%
                        </div>
                        <div className="mt-1 text-xs text-muted-foreground">Century club</div>
                      </div>
                    </div>
                    <div className="mt-4 rounded-lg bg-orange-50 p-4">
                      <div className="flex gap-6 text-sm">
                        <span>
                          <span className="text-muted-foreground">Season Avg:</span>{' '}
                          <strong className="text-orange-600">
                            {bettingStats.avg_rush_yards?.toFixed(1) || '0'} yds/game
                          </strong>
                        </span>
                        <span>
                          <span className="text-muted-foreground">Avg Attempts:</span>{' '}
                          <strong className="text-orange-600">
                            {bettingStats.avg_rush_attempts?.toFixed(1) || '0'} carries/game
                          </strong>
                        </span>
                        {player?.position === 'RB' && (bettingStats.avg_rush_yards || 0) > 0 && (
                          <span>
                            <span className="text-muted-foreground">YPC:</span>{' '}
                            <strong className="text-orange-600">
                              {(
                                (bettingStats.avg_rush_yards || 0) /
                                  (bettingStats.avg_rush_attempts || 1) || 0
                              ).toFixed(2)}
                            </strong>
                          </span>
                        )}
                      </div>
                    </div>
                  </Card>
                )}

                {/* Combo Props Section */}
                {player?.position !== 'QB' && (bettingStats.rush_rec_yards_combined || 0) > 0 && (
                  <Card className="p-6">
                    <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">
                      <TrendingUpIcon className="h-5 w-5 text-pink-600" />
                      Combo Props (Multi-Skill Players)
                    </h3>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <div className="text-sm text-muted-foreground">Rush + Rec Yards 50+</div>
                        <div className="text-2xl font-bold text-pink-600">
                          {bettingStats.rush_rec_yards_combined?.toFixed(1) || '0'}%
                        </div>
                        <div className="mt-1 text-xs text-muted-foreground">
                          Dual-threat performance
                        </div>
                      </div>
                      <div>
                        <div className="text-sm text-muted-foreground">Total TDs (Any Type)</div>
                        <div className="text-2xl font-bold text-pink-600">
                          {bettingStats.total_td_rate?.toFixed(1) || '0'}%
                        </div>
                        <div className="mt-1 text-xs text-muted-foreground">Rush or Rec TD</div>
                      </div>
                    </div>
                    <div className="mt-4 rounded-lg bg-pink-50 p-4">
                      <div className="text-sm">
                        <span className="text-muted-foreground">Combined Avg:</span>{' '}
                        <strong className="text-pink-600">
                          {(
                            (bettingStats.avg_rush_yards || 0) +
                              (bettingStats.avg_rec_yards || 0) || 0
                          ).toFixed(1)}{' '}
                          total yds/game
                        </strong>
                        <span className="ml-4 text-muted-foreground">
                          ({bettingStats.avg_rush_yards?.toFixed(1) || '0'} rush +{' '}
                          {bettingStats.avg_rec_yards?.toFixed(1) || '0'} rec)
                        </span>
                      </div>
                    </div>
                  </Card>
                )}

                {/* Fantasy Props */}
                <Card className="p-6">
                  <h3 className="mb-4 text-lg font-semibold">Fantasy Props Hit Rates (PPR)</h3>
                  <div className="grid grid-cols-3 gap-4">
                    <div>
                      <div className="text-sm text-muted-foreground">O/10.5 FP</div>
                      <div className="text-2xl font-bold">
                        {bettingStats.fantasy_over_10_rate?.toFixed(1) || '0'}%
                      </div>
                    </div>
                    <div>
                      <div className="text-sm text-muted-foreground">O/15.5 FP</div>
                      <div className="text-2xl font-bold">
                        {bettingStats.fantasy_over_15_rate?.toFixed(1) || '0'}%
                      </div>
                    </div>
                    <div>
                      <div className="text-sm text-muted-foreground">O/20.5 FP</div>
                      <div className="text-2xl font-bold">
                        {bettingStats.fantasy_over_20_rate?.toFixed(1) || '0'}%
                      </div>
                    </div>
                  </div>
                  <div className="mt-4 rounded-lg bg-slate-50 p-4">
                    <div className="flex justify-between text-sm">
                      <span>
                        Season Avg:{' '}
                        <strong>{bettingStats.avg_fantasy_ppr?.toFixed(1) || '0'} FP</strong>
                      </span>
                      <span>
                        Games: <strong>{bettingStats.games_played}</strong>
                      </span>
                      <span>
                        Bust Rate (&lt;5 FP):{' '}
                        <strong>{bettingStats.bust_rate?.toFixed(1) || '0'}%</strong>
                      </span>
                    </div>
                  </div>
                </Card>

                {/* TD Props */}
                <Card className="p-6">
                  <h3 className="mb-4 text-lg font-semibold">Touchdown Props</h3>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <div className="text-sm text-muted-foreground">Anytime TD</div>
                      <div className="text-2xl font-bold text-amber-600">
                        {bettingStats.anytime_td_rate?.toFixed(1) || '0'}%
                      </div>
                      <div className="mt-1 text-xs text-muted-foreground">
                        Hits in{' '}
                        {Math.round(
                          ((bettingStats.anytime_td_rate || 0) / 100) * bettingStats.games_played
                        )}{' '}
                        of {bettingStats.games_played} games
                      </div>
                    </div>
                    <div>
                      <div className="text-sm text-muted-foreground">2+ TDs</div>
                      <div className="text-2xl font-bold text-amber-600">
                        {bettingStats.two_plus_td_rate?.toFixed(1) || '0'}%
                      </div>
                      <div className="mt-1 text-xs text-muted-foreground">Multi-TD games</div>
                    </div>
                  </div>
                </Card>

                {/* Insights */}
                <Card className="border-blue-200 bg-gradient-to-r from-blue-50 to-purple-50 p-6">
                  <h3 className="mb-2 flex items-center gap-2 font-semibold">
                    <Sparkles className="h-4 w-4" />
                    Betting Insights
                  </h3>
                  <ul className="space-y-1 text-sm text-muted-foreground">
                    {bettingStats.consistency_score >= 70 && (
                      <li>• High consistency - reliable for cash game props</li>
                    )}
                    {bettingStats.boom_rate >= 30 && (
                      <li>• High boom rate - good for tournament plays and parlays</li>
                    )}
                    {bettingStats.anytime_td_rate >= 50 && (
                      <li>• Scores frequently - strong anytime TD bet</li>
                    )}
                    {bettingStats.bust_rate <= 10 && (
                      <li>• Low bust rate - safe floor for props</li>
                    )}
                    {/* QB-specific insights */}
                    {player?.position === 'QB' && (bettingStats.pass_yards_over_220 || 0) >= 60 && (
                      <li>• Consistently hits 220+ passing yards - strong yardage bet</li>
                    )}
                    {player?.position === 'QB' && (bettingStats.pass_td_2_plus || 0) >= 50 && (
                      <li>• High multi-TD rate - reliable for 2+ TD props</li>
                    )}
                    {player?.position === 'QB' && (bettingStats.pass_cmp_20_plus || 0) >= 70 && (
                      <li>• Consistently hits 20+ completions</li>
                    )}
                    {player?.position === 'QB' && (bettingStats.avg_interceptions || 0) < 0.5 && (
                      <li>• Low INT rate - safe against "QB throws INT" props</li>
                    )}
                    {player?.position === 'QB' &&
                      (bettingStats.pass_rush_yards_combined || 0) >= 60 && (
                        <li>• Strong dual-threat - combo props are valuable</li>
                      )}
                    {/* Non-QB insights - Enhanced */}
                    {/* Receiving insights */}
                    {(bettingStats.rec_yards_over_25 || 0) >= 80 && (
                      <li>• Safe bet for 25+ receiving yards - very consistent floor</li>
                    )}
                    {(bettingStats.rec_yards_over_50 || 0) >= 70 && (
                      <li>• Reliable 50+ receiving yards - strong prop target</li>
                    )}
                    {(bettingStats.rec_yards_over_75 || 0) >= 60 && (
                      <li>• Consistently hits 75+ receiving yards - elite yardage prop</li>
                    )}
                    {(bettingStats.rec_yards_over_100 || 0) >= 40 && (
                      <li>• Strong chance at 100+ yards - boom potential</li>
                    )}
                    {(bettingStats.receptions_over_3 || 0) >= 80 && (
                      <li>• 3+ receptions nearly guaranteed - safest prop</li>
                    )}
                    {(bettingStats.receptions_over_5 || 0) >= 70 && (
                      <li>• High volume receiver - 5+ receptions very likely</li>
                    )}
                    {(bettingStats.receptions_over_7 || 0) >= 50 && (
                      <li>• Target monster - 7+ receptions hits often</li>
                    )}
                    {/* Rushing insights */}
                    {(bettingStats.rush_yards_over_25 || 0) >= 80 && (
                      <li>• 25+ rush yards nearly automatic - safe floor</li>
                    )}
                    {(bettingStats.rush_yards_over_50 || 0) >= 70 && (
                      <li>• Reliable 50+ rusher - workhorse back</li>
                    )}
                    {(bettingStats.rush_yards_over_75 || 0) >= 60 && (
                      <li>• Consistently hits 75+ rushing yards - elite prop</li>
                    )}
                    {(bettingStats.rush_yards_over_100 || 0) >= 40 && (
                      <li>• 100+ yard game potential - century club member</li>
                    )}
                    {(bettingStats.avg_rush_attempts || 0) >= 15 && (
                      <li>
                        • High-volume rusher - {bettingStats.avg_rush_attempts?.toFixed(1)}{' '}
                        attempts/game
                      </li>
                    )}
                    {/* Combo insights */}
                    {(bettingStats.rush_rec_yards_combined || 0) >= 70 &&
                      player?.position !== 'QB' && (
                        <li>• Excellent dual-threat - rush+rec combo props are gold</li>
                      )}
                    {(bettingStats.rush_rec_yards_combined || 0) >= 50 &&
                      (bettingStats.rush_rec_yards_combined || 0) < 70 &&
                      player?.position !== 'QB' && (
                        <li>• Decent dual-threat - consider combo props</li>
                      )}
                    {player?.position === 'RB' && (bettingStats.avg_receptions || 0) >= 4 && (
                      <li>• Pass-catching RB - receiving props add value</li>
                    )}
                    {(bettingStats.total_td_rate || 0) >= 70 && player?.position !== 'QB' && (
                      <li>• Scores nearly every game - any TD prop is strong</li>
                    )}
                  </ul>
                </Card>
              </div>
            ) : (
              <Card className="p-6">
                <p className="text-center text-muted-foreground">
                  No betting statistics available for this player
                </p>
              </Card>
            )}
          </TabsContent>

          <TabsContent value="trends">
            <Card className="p-6">
              <h3 className="mb-4 text-lg font-semibold">Performance Trends</h3>
              <div className="space-y-6">
                <div>
                  <h4 className="mb-3 font-medium text-slate-700">Scoring</h4>
                  <div className="flex items-center gap-4">
                    <TrendTag direction="up" label="Hot Streak" value="5 games" />
                    <span className="text-sm text-slate-500">
                      Averaging 24.2 PPG over last 5 games
                    </span>
                  </div>
                </div>
                <div>
                  <h4 className="mb-3 font-medium text-slate-700">Usage</h4>
                  <div className="flex items-center gap-4">
                    <TrendTag direction="up" label="Increased" value="+4.2%" />
                    <span className="text-sm text-slate-500">
                      Usage rate up from 22.3% to 26.5%
                    </span>
                  </div>
                </div>
                <div>
                  <h4 className="mb-3 font-medium text-slate-700">Efficiency</h4>
                  <div className="flex items-center gap-4">
                    <TrendTag direction="neutral" label="Stable" />
                    <span className="text-sm text-slate-500">Consistent FG% around 47%</span>
                  </div>
                </div>
              </div>
            </Card>
          </TabsContent>

          <TabsContent value="matchup">
            <Card className="p-6">
              <h3 className="mb-4 text-lg font-semibold">Next Matchup Outlook</h3>
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-slate-700">Opponent Defense Rank</span>
                  <MetricPill label="DVP" value="#28" variant="success" />
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-700">Expected Pace</span>
                  <MetricPill label="Pace" value="Fast" variant="warning" />
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-700">Historical vs Opponent</span>
                  <MetricPill label="Avg" value="21.5 PPG" variant="secondary" />
                </div>
              </div>
              <Button
                variant="outline"
                className="mt-6 w-full"
                onClick={() => setAiDrawerOpen(true)}
              >
                <Sparkles className="mr-2 h-4 w-4" />
                Get AI Matchup Analysis
              </Button>
            </Card>
          </TabsContent>
        </Tabs>
      </main>

      <AIExplainDrawer
        open={aiDrawerOpen}
        onClose={() => setAiDrawerOpen(false)}
        title={`Analysis for ${player?.name}`}
        context="Player performance and matchup insights"
      />
    </div>
  )
}
