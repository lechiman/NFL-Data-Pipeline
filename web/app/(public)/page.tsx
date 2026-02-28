'use client'

import { useEffect, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import Link from 'next/link'
import {
  Calendar,
  Target,
  TrendingUp,
  Sparkles,
  DollarSign,
  Users,
  BarChart3,
  Activity,
  Zap,
  Star,
  ArrowRight,
  RefreshCw,
} from 'lucide-react'
import { Card } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { MetricPill } from '@/components/metric-pill'
import { Navigation } from '@/components/layout/nav'
import { api, Game } from '@/lib/api'
import { format, parseISO } from 'date-fns'
import { formatInEasternTime } from '@/lib/utils'

const CURRENT_SEASON = 2025
const CURRENT_WEEK = 13 // Current week of 2025 NFL season

export default function HomePage() {
  const [mounted, setMounted] = useState(false)

  useEffect(() => {
    setMounted(true)
  }, [])

  // Fetch recent games
  const { data: recentGamesResponse } = useQuery({
    queryKey: ['recent-games', CURRENT_SEASON],
    queryFn: () => api.getGames({ season: CURRENT_SEASON, limit: 10 }),
  })

  // Fetch platform stats
  const { data: platformStats } = useQuery({
    queryKey: ['platform-stats'],
    queryFn: async () => {
      const res = await fetch('http://localhost:8000/v1/platform-stats')
      if (!res.ok) return null
      return res.json()
    },
    refetchInterval: 60000, // Refresh every minute
  })

  // Fetch top performers - use a more robust endpoint
  const { data: topPerformers } = useQuery({
    queryKey: ['top-performers', CURRENT_SEASON],
    queryFn: async () => {
      // Try featured players endpoint first
      try {
        const res = await fetch(
          `http://localhost:8000/v1/betting/leaderboard/featured-players?season=${CURRENT_SEASON}&limit=12`
        )
        if (res.ok) {
          const data = await res.json()
          if (data && data.length > 0) return data
        }
      } catch (e) {
        console.log('Featured players endpoint not available, using fallback')
      }

      // Fallback to fantasy leaders with proper filters
      const fallbackRes = await fetch(
        `http://localhost:8000/v1/betting/leaderboard/boom-rate?season=${CURRENT_SEASON}&limit=12`
      )
      if (!fallbackRes.ok) return []
      return fallbackRes.json()
    },
  })

  const recentGames = recentGamesResponse?.items || []
  const completedGames = recentGames.filter((g: Game) => g.home_score !== undefined)

  if (!mounted) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-50 to-blue-50">
        <div className="text-center">
          <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-blue-600 border-r-transparent"></div>
          <p className="mt-2 text-slate-500">Loading...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50">
      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/95 backdrop-blur supports-[backdrop-filter]:bg-white/60">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-xl font-bold text-slate-900 sm:text-2xl">
                🏈 Sports Analytics Pro
              </h1>
              <p className="hidden text-sm text-slate-500 sm:block">
                Advanced NFL Analytics & Betting Intelligence
              </p>
            </div>
            <Navigation />
          </div>
        </div>
      </header>

      <main className="container mx-auto px-4 py-8">
        {/* Hero Section */}
        <div className="mb-8 rounded-2xl bg-gradient-to-r from-blue-600 to-purple-600 p-8 text-white shadow-2xl">
          <div className="flex flex-col items-center justify-between gap-6 lg:flex-row">
            <div className="max-w-2xl">
              <h2 className="mb-3 text-3xl font-bold sm:text-4xl">
                NFL {CURRENT_SEASON} Season Analytics
              </h2>
              <p className="mb-6 text-lg text-blue-100">
                Advanced player stats, ML-powered projections, betting analytics, and NextGen
                tracking data. All in one platform.
              </p>
              <div className="flex flex-wrap gap-3">
                <Link href="/projections">
                  <Button size="lg" variant="secondary" className="gap-2">
                    <Sparkles className="h-5 w-5" />
                    View Projections
                  </Button>
                </Link>
                <Link href="/betting">
                  <Button
                    size="lg"
                    variant="outline"
                    className="gap-2 bg-white/10 text-white hover:bg-white/20"
                  >
                    <DollarSign className="h-5 w-5" />
                    Betting Analytics
                  </Button>
                </Link>
              </div>
            </div>
            <div className="flex flex-col gap-4">
              <Card className="border-white/20 bg-white/10 p-4 backdrop-blur">
                <div className="text-center">
                  <div className="text-sm text-blue-100">Current Week</div>
                  <div className="text-4xl font-bold">{CURRENT_WEEK}</div>
                </div>
              </Card>
              <Card className="border-white/20 bg-white/10 p-4 backdrop-blur">
                <div className="text-center">
                  <div className="text-sm text-blue-100">Season</div>
                  <div className="text-4xl font-bold">{CURRENT_SEASON}</div>
                </div>
              </Card>
            </div>
          </div>
        </div>

        {/* Platform Stats */}
        {platformStats && (
          <div className="mb-8 grid grid-cols-2 gap-4 lg:grid-cols-4">
            <Card className="p-6">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-blue-100 p-3">
                  <BarChart3 className="h-6 w-6 text-blue-600" />
                </div>
                <div>
                  <div className="text-sm text-muted-foreground">Total Games</div>
                  <div className="text-2xl font-bold">{platformStats.total_games || 272}</div>
                </div>
              </div>
            </Card>
            <Card className="p-6">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-purple-100 p-3">
                  <Users className="h-6 w-6 text-purple-600" />
                </div>
                <div>
                  <div className="text-sm text-muted-foreground">Players Tracked</div>
                  <div className="text-2xl font-bold">{platformStats.total_players || '471'}</div>
                </div>
              </div>
            </Card>
            <Card className="p-6">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-emerald-100 p-3">
                  <Activity className="h-6 w-6 text-emerald-600" />
                </div>
                <div>
                  <div className="text-sm text-muted-foreground">Player Stats</div>
                  <div className="text-2xl font-bold">{platformStats.total_stats || '2.1K'}</div>
                </div>
              </div>
            </Card>
            <Card className="p-6">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-amber-100 p-3">
                  <Zap className="h-6 w-6 text-amber-600" />
                </div>
                <div>
                  <div className="text-sm text-muted-foreground">Last Updated</div>
                  <div className="flex items-center gap-1 text-sm font-semibold text-emerald-600">
                    <RefreshCw className="h-3 w-3" />
                    Live
                  </div>
                </div>
              </div>
            </Card>
          </div>
        )}

        {/* Quick Actions */}
        <div className="mb-8 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          <Link href="/projections">
            <Card className="group cursor-pointer p-6 transition-all hover:border-blue-300 hover:shadow-lg">
              <div className="flex items-start justify-between">
                <div className="rounded-lg bg-blue-100 p-3 transition-transform group-hover:scale-110">
                  <Sparkles className="h-6 w-6 text-blue-600" />
                </div>
                <ArrowRight className="h-5 w-5 text-muted-foreground transition-transform group-hover:translate-x-1" />
              </div>
              <h3 className="mb-2 mt-4 text-xl font-bold">ML Projections</h3>
              <p className="text-sm text-muted-foreground">
                XGBoost-powered predictions for WR, RB, and TE with 80% confidence intervals
              </p>
              <Badge className="mt-3" variant="secondary">
                AI-Powered
              </Badge>
            </Card>
          </Link>

          <Link href="/betting">
            <Card className="group cursor-pointer p-6 transition-all hover:border-emerald-300 hover:shadow-lg">
              <div className="flex items-start justify-between">
                <div className="rounded-lg bg-emerald-100 p-3 transition-transform group-hover:scale-110">
                  <DollarSign className="h-6 w-6 text-emerald-600" />
                </div>
                <ArrowRight className="h-5 w-5 text-muted-foreground transition-transform group-hover:translate-x-1" />
              </div>
              <h3 className="mb-2 mt-4 text-xl font-bold">Betting Analytics</h3>
              <p className="text-sm text-muted-foreground">
                Prop hit rates, consistency scores, boom/bust analysis, and NextGen stats
              </p>
              <Badge className="mt-3" variant="secondary">
                2025 Season
              </Badge>
            </Card>
          </Link>

          <Link href="/browse">
            <Card className="group cursor-pointer p-6 transition-all hover:border-purple-300 hover:shadow-lg">
              <div className="flex items-start justify-between">
                <div className="rounded-lg bg-purple-100 p-3 transition-transform group-hover:scale-110">
                  <Target className="h-6 w-6 text-purple-600" />
                </div>
                <ArrowRight className="h-5 w-5 text-muted-foreground transition-transform group-hover:translate-x-1" />
              </div>
              <h3 className="mb-2 mt-4 text-xl font-bold">Player Browser</h3>
              <p className="text-sm text-muted-foreground">
                Search and filter players by position, team, and performance metrics
              </p>
              <Badge className="mt-3" variant="secondary">
                Advanced Filters
              </Badge>
            </Card>
          </Link>
        </div>

        {/* Top Performers */}
        {topPerformers && topPerformers.length > 0 && (
          <div className="mb-8">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h2 className="text-2xl font-bold">
                  <span className="mr-2">🔥</span>
                  Top Performers
                </h2>
                <p className="text-sm text-muted-foreground">
                  Elite fantasy producers with high upside (min 4 games played)
                </p>
              </div>
              <Link href="/betting">
                <Button variant="ghost" size="sm" className="gap-2">
                  View All
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
            </div>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
              {topPerformers.slice(0, 6).map((player: any, index: number) => {
                // Get position-specific key prop
                const keyProp =
                  player.position === 'QB'
                    ? player.pass_yards_over_220 || player.value || player.boom_rate
                    : player.position === 'RB'
                      ? player.rush_yards_over_50 || player.value || player.boom_rate
                      : player.position === 'WR'
                        ? player.rec_yards_over_75 || player.value || player.boom_rate
                        : player.rec_yards_over_50 || player.value || player.boom_rate // TE

                const keyPropLabel =
                  player.position === 'QB'
                    ? '220+ Pass Yds'
                    : player.position === 'RB'
                      ? '50+ Rush Yds'
                      : player.position === 'WR'
                        ? '75+ Rec Yds'
                        : '50+ Rec Yds'

                return (
                  <Link key={player.player_id} href={`/player/${player.player_id}`}>
                    <Card className="cursor-pointer p-4 transition-all hover:border-blue-300 hover:shadow-lg">
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <div className="mb-2 flex items-center gap-2">
                            <Badge className="h-6 w-6 items-center justify-center rounded-full bg-gradient-to-r from-blue-600 to-purple-600 p-0 text-xs font-bold text-white">
                              {index + 1}
                            </Badge>
                            <h3 className="font-semibold">{player.player_name}</h3>
                          </div>
                          <div className="mb-3 flex gap-2">
                            <Badge variant="outline">{player.position}</Badge>
                            <Badge variant="secondary">{player.team_abbr}</Badge>
                          </div>
                          <div className="grid grid-cols-2 gap-3 text-sm">
                            <div>
                              <div className="text-xs text-muted-foreground">Avg Fantasy</div>
                              <div className="text-lg font-bold text-emerald-600">
                                {player.avg_fantasy_ppr?.toFixed(1) || 'N/A'}
                              </div>
                            </div>
                            <div>
                              <div className="text-xs text-muted-foreground">{keyPropLabel}</div>
                              <div className="text-lg font-bold text-blue-600">
                                {keyProp?.toFixed(0) || 0}%
                              </div>
                            </div>
                          </div>
                          <div className="mt-2 text-xs text-muted-foreground">
                            {player.games_played} games • {player.anytime_td_rate?.toFixed(0) || 0}%
                            TD rate
                          </div>
                        </div>
                        <Star className="h-5 w-5 text-amber-500" />
                      </div>
                    </Card>
                  </Link>
                )
              })}
            </div>
          </div>
        )}

        {/* Recent Games */}
        {completedGames.length > 0 && (
          <div className="mb-8">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-2xl font-bold">
                <Calendar className="mr-2 inline h-6 w-6" />
                Recent Games
              </h2>
              <Badge variant="secondary">{CURRENT_SEASON} Season</Badge>
            </div>
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              {completedGames.slice(0, 4).map((game: Game) => (
                <RecentGameCard key={game.id} game={game} />
              ))}
            </div>
          </div>
        )}

        {/* Features Grid */}
        <div className="mb-8">
          <h2 className="mb-4 text-2xl font-bold">Platform Features</h2>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
            <Card className="p-4">
              <Activity className="mb-2 h-8 w-8 text-blue-600" />
              <h3 className="mb-1 font-semibold">NextGen Stats</h3>
              <p className="text-sm text-muted-foreground">
                Air yards, YAC, and advanced tracking data
              </p>
            </Card>
            <Card className="p-4">
              <TrendingUp className="mb-2 h-8 w-8 text-emerald-600" />
              <h3 className="mb-1 font-semibold">Trend Analysis</h3>
              <p className="text-sm text-muted-foreground">
                Rolling averages and performance trends
              </p>
            </Card>
            <Card className="p-4">
              <Users className="mb-2 h-8 w-8 text-purple-600" />
              <h3 className="mb-1 font-semibold">Team Analytics</h3>
              <p className="text-sm text-muted-foreground">Offensive & defensive rankings</p>
            </Card>
            <Card className="p-4">
              <Zap className="mb-2 h-8 w-8 text-amber-600" />
              <h3 className="mb-1 font-semibold">Live Updates</h3>
              <p className="text-sm text-muted-foreground">Auto-refreshing data every Tuesday</p>
            </Card>
          </div>
        </div>

        {/* Footer CTA */}
        <Card className="border-blue-200 bg-gradient-to-r from-blue-50 to-purple-50 p-8 text-center">
          <h3 className="mb-2 text-2xl font-bold">Ready to dive deeper?</h3>
          <p className="mb-6 text-muted-foreground">
            Explore our complete suite of analytics tools and make data-driven decisions
          </p>
          <div className="flex flex-wrap justify-center gap-3">
            <Link href="/projections">
              <Button size="lg" className="gap-2">
                <Sparkles className="h-5 w-5" />
                Start with Projections
              </Button>
            </Link>
            <Link href="/guide">
              <Button size="lg" variant="outline" className="gap-2">
                <BarChart3 className="h-5 w-5" />
                View Guide
              </Button>
            </Link>
          </div>
        </Card>
      </main>
    </div>
  )
}

function RecentGameCard({ game }: { game: Game }) {
  const gameTime = game.kickoff_datetime
    ? formatInEasternTime(game.kickoff_datetime, 'MMM d, h:mm a')
    : 'TBD'

  const awayWon = (game.away_score || 0) > (game.home_score || 0)
  const homeWon = (game.home_score || 0) > (game.away_score || 0)

  return (
    <Link href={`/matchup/${game.away_team_abbr}/${game.home_team_abbr}`}>
      <Card className="cursor-pointer p-4 transition-all hover:border-blue-300 hover:shadow-lg">
        <div className="mb-3 flex items-center justify-between">
          <Badge variant="outline">Week {game.week}</Badge>
          <span className="text-xs text-muted-foreground">{gameTime}</span>
        </div>
        <div className="space-y-3">
          {/* Away Team */}
          <div className={`flex items-center justify-between ${awayWon ? 'font-bold' : ''}`}>
            <div className="flex items-center gap-2">
              <span className="text-lg">{game.away_team_abbr}</span>
              {awayWon && (
                <Badge variant="default" className="bg-emerald-600">
                  W
                </Badge>
              )}
            </div>
            <span className="text-2xl font-bold">{game.away_score}</span>
          </div>
          {/* Home Team */}
          <div className={`flex items-center justify-between ${homeWon ? 'font-bold' : ''}`}>
            <div className="flex items-center gap-2">
              <span className="text-lg">{game.home_team_abbr}</span>
              {homeWon && (
                <Badge variant="default" className="bg-emerald-600">
                  W
                </Badge>
              )}
            </div>
            <span className="text-2xl font-bold">{game.home_score}</span>
          </div>
        </div>
        <div className="mt-3 flex items-center justify-center gap-2 text-sm text-blue-600">
          <Target className="h-4 w-4" />
          View Full Matchup Analysis
        </div>
      </Card>
    </Link>
  )
}
