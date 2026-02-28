'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import {
  Flame,
  TrendingUp,
  Target,
  Zap,
  ChevronDown,
  ChevronUp,
  Wind,
  Activity,
  Eye,
  MapPin,
} from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { Card } from '@/components/ui/card'

interface PlayerBettingStats {
  player_id: number
  player_name: string
  position: string
  team_abbr: string | null
  season: number
  games_played: number

  // Key metrics
  consistency_score?: number | null
  anytime_td_rate?: number | null
  avg_fantasy_ppr?: number | null
  boom_rate?: number | null
  bust_rate?: number | null

  // Position-specific props
  pass_yards_over_220?: number | null
  pass_td_2_plus?: number | null
  pass_cmp_20_plus?: number | null
  rush_yards_over_50?: number | null
  rush_rec_yards_combined?: number | null
  rec_yards_over_75?: number | null
  receptions_over_5?: number | null

  // NextGen Stats
  avg_air_yards?: number | null
  avg_yards_after_catch?: number | null

  // Usage Metrics
  avg_targets?: number | null
  avg_routes?: number | null
  avg_snap_share?: number | null
  avg_target_share?: number | null
  avg_red_zone_touches?: number | null
  total_games?: number | null

  // Averages
  avg_rec_yards?: number | null
  avg_receptions?: number | null
  avg_rush_yards?: number | null
  avg_rush_attempts?: number | null
  avg_pass_yards?: number | null

  [key: string]: any
}

interface EnhancedBettingPlayerCardProps {
  player: PlayerBettingStats
  rank?: number
  compact?: boolean
  showEnhanced?: boolean
}

export function EnhancedBettingPlayerCard({
  player,
  rank,
  compact = false,
  showEnhanced = true,
}: EnhancedBettingPlayerCardProps) {
  const router = useRouter()
  const [expanded, setExpanded] = useState(false)

  const getPositionMetrics = () => {
    switch (player.position) {
      case 'QB':
        return [
          {
            label: 'Pass 220+',
            value: player.pass_yards_over_220,
            color: 'text-blue-600',
            bg: 'bg-blue-50',
          },
          {
            label: '2+ Pass TD',
            value: player.pass_td_2_plus,
            color: 'text-purple-600',
            bg: 'bg-purple-50',
          },
          {
            label: '20+ Comp',
            value: player.pass_cmp_20_plus,
            color: 'text-indigo-600',
            bg: 'bg-indigo-50',
          },
        ]
      case 'RB':
        return [
          {
            label: 'Rush 50+',
            value: player.rush_yards_over_50,
            color: 'text-orange-600',
            bg: 'bg-orange-50',
          },
          {
            label: 'Rush+Rec 75+',
            value: player.rush_rec_yards_combined,
            color: 'text-amber-600',
            bg: 'bg-amber-50',
          },
          {
            label: 'TD Rate',
            value: player.anytime_td_rate,
            color: 'text-red-600',
            bg: 'bg-red-50',
          },
        ]
      case 'WR':
      case 'TE':
        return [
          {
            label: 'Rec 75+',
            value: player.rec_yards_over_75,
            color: 'text-green-600',
            bg: 'bg-green-50',
          },
          {
            label: 'Rec 5+',
            value: player.receptions_over_5,
            color: 'text-teal-600',
            bg: 'bg-teal-50',
          },
          {
            label: 'TD Rate',
            value: player.anytime_td_rate,
            color: 'text-red-600',
            bg: 'bg-red-50',
          },
        ]
      default:
        return [
          {
            label: 'Consistency',
            value: player.consistency_score,
            color: 'text-blue-600',
            bg: 'bg-blue-50',
          },
          {
            label: 'TD Rate',
            value: player.anytime_td_rate,
            color: 'text-amber-600',
            bg: 'bg-amber-50',
          },
          {
            label: 'Avg FP',
            value: player.avg_fantasy_ppr,
            color: 'text-purple-600',
            bg: 'bg-purple-50',
            isPlain: true,
          },
        ]
    }
  }

  const metrics = getPositionMetrics()
  const hasHotStreak = (player.boom_rate ?? 0) > 30
  const hasNextGenStats = player.avg_air_yards !== null && player.avg_air_yards !== undefined
  const hasUsageData = player.avg_target_share !== null && player.avg_target_share !== undefined

  // Compact version
  if (compact && !expanded) {
    return (
      <div
        className="group relative cursor-pointer rounded-lg border bg-card p-3 transition-all hover:shadow-md"
        onClick={() => setExpanded(true)}
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            {rank && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/10 text-sm font-bold text-primary">
                {rank}
              </div>
            )}
            <div>
              <div className="flex items-center gap-2">
                <span className="font-semibold">{player.player_name}</span>
                {hasHotStreak && <Flame className="h-3 w-3 text-orange-500" title="Hot Streak!" />}
                {hasNextGenStats && (
                  <Wind className="h-3 w-3 text-blue-500" title="NextGen Data Available" />
                )}
              </div>
              <div className="text-sm text-muted-foreground">
                {player.position} • {player.team_abbr} • {player.games_played}G
              </div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className="flex gap-4 text-sm">
              {metrics.slice(0, 2).map(
                (metric: any, idx: number) =>
                  metric.value != null &&
                  typeof metric.value === 'number' && (
                    <div key={idx} className="text-right">
                      <div className="text-xs text-muted-foreground">{metric.label}</div>
                      <div className={`font-semibold ${metric.color}`}>
                        {metric.isPlain ? metric.value.toFixed(1) : `${metric.value.toFixed(1)}%`}
                      </div>
                    </div>
                  )
              )}
            </div>
            <ChevronDown className="h-4 w-4 text-muted-foreground transition-transform group-hover:text-primary" />
          </div>
        </div>
      </div>
    )
  }

  // Enhanced expanded version
  return (
    <Card className="p-4 transition-all hover:shadow-md">
      <div className="space-y-4">
        {/* Header */}
        <div className="flex items-start justify-between">
          <div className="flex items-start gap-3">
            {rank && (
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-primary/10 text-lg font-bold text-primary">
                {rank}
              </div>
            )}

            <div className="flex-1">
              <div className="mb-2 flex flex-wrap items-center gap-2">
                <h3
                  className="cursor-pointer font-semibold hover:text-primary"
                  onClick={() => router.push(`/player/${player.player_id}`)}
                >
                  {player.player_name}
                </h3>
                <Badge variant="outline">{player.position}</Badge>
                <Badge variant="secondary">{player.team_abbr}</Badge>
                {hasHotStreak && (
                  <Badge variant="destructive" className="bg-orange-500">
                    <Flame className="mr-1 h-3 w-3" />
                    Hot
                  </Badge>
                )}
                {hasNextGenStats && (
                  <Badge variant="outline" className="border-blue-500 text-blue-600">
                    <Wind className="mr-1 h-3 w-3" />
                    NextGen
                  </Badge>
                )}
              </div>

              <div className="text-sm text-muted-foreground">
                {player.games_played} games played • {player.season} season
              </div>
            </div>

            {compact && (
              <button
                onClick={() => setExpanded(false)}
                className="text-muted-foreground hover:text-primary"
              >
                <ChevronUp className="h-4 w-4" />
              </button>
            )}
          </div>
        </div>

        {/* Main Props */}
        <div className="grid grid-cols-3 gap-3">
          {metrics.map(
            (metric: any, idx: number) =>
              metric.value != null &&
              typeof metric.value === 'number' && (
                <div key={idx} className={`rounded-lg p-3 ${metric.bg}`}>
                  <div className="mb-1 text-xs font-medium text-muted-foreground">
                    {metric.label}
                  </div>
                  {!metric.isPlain && <Progress value={metric.value} className="mb-2 h-1.5" />}
                  <div className={`text-lg font-bold ${metric.color}`}>
                    {metric.isPlain ? metric.value.toFixed(1) : `${metric.value.toFixed(1)}%`}
                  </div>
                </div>
              )
          )}
        </div>

        {/* NextGen Stats Section - WR/TE Only */}
        {showEnhanced && hasNextGenStats && ['WR', 'TE'].includes(player.position) && (
          <div className="rounded-lg border border-blue-200 bg-blue-50/50 p-3">
            <div className="mb-2 flex items-center gap-2">
              <Wind className="h-4 w-4 text-blue-600" />
              <h4 className="text-sm font-semibold text-blue-900">NextGen Stats</h4>
            </div>
            <div className="grid grid-cols-2 gap-3">
              {player.avg_air_yards !== null && player.avg_air_yards !== undefined && (
                <div>
                  <div className="text-xs text-blue-700">Avg Air Yards</div>
                  <div className="text-lg font-bold text-blue-900">
                    {player.avg_air_yards.toFixed(1)}
                  </div>
                </div>
              )}
              {player.avg_yards_after_catch !== null &&
                player.avg_yards_after_catch !== undefined && (
                  <div>
                    <div className="text-xs text-blue-700">Avg YAC</div>
                    <div className="text-lg font-bold text-blue-900">
                      {player.avg_yards_after_catch.toFixed(1)}
                    </div>
                  </div>
                )}
            </div>
          </div>
        )}

        {/* Usage Metrics Section - WR/TE/RB Only */}
        {showEnhanced && hasUsageData && ['WR', 'TE', 'RB'].includes(player.position) && (
          <div className="rounded-lg border border-purple-200 bg-purple-50/50 p-3">
            <div className="mb-2 flex items-center gap-2">
              <Activity className="h-4 w-4 text-purple-600" />
              <h4 className="text-sm font-semibold text-purple-900">Usage & Opportunity</h4>
            </div>
            <div className="grid grid-cols-3 gap-2 text-xs">
              {player.avg_target_share !== null && player.avg_target_share !== undefined && (
                <div>
                  <div className="text-purple-700">Target Share</div>
                  <div className="text-sm font-bold text-purple-900">
                    {(player.avg_target_share * 100).toFixed(1)}%
                  </div>
                </div>
              )}
              {player.avg_snap_share !== null && player.avg_snap_share !== undefined && (
                <div>
                  <div className="text-purple-700">Snap Share</div>
                  <div className="text-sm font-bold text-purple-900">
                    {player.avg_snap_share.toFixed(1)}%
                  </div>
                </div>
              )}
              {player.avg_red_zone_touches !== null &&
                player.avg_red_zone_touches !== undefined && (
                  <div>
                    <div className="text-purple-700">RZ Touches</div>
                    <div className="text-sm font-bold text-purple-900">
                      {player.avg_red_zone_touches.toFixed(1)}/G
                    </div>
                  </div>
                )}
            </div>
          </div>
        )}

        {/* Consistency & Volatility */}
        {showEnhanced &&
          player.consistency_score !== null &&
          player.consistency_score !== undefined && (
            <div className="flex gap-2">
              {player.boom_rate !== null && player.boom_rate !== undefined && (
                <div className="flex-1 rounded-lg border border-emerald-200 bg-emerald-50/50 p-2 text-center">
                  <div className="flex items-center justify-center gap-1 text-xs text-emerald-700">
                    <TrendingUp className="h-3 w-3" />
                    Boom Rate
                  </div>
                  <div className="text-sm font-bold text-emerald-900">
                    {player.boom_rate.toFixed(1)}%
                  </div>
                </div>
              )}
              {player.bust_rate !== null && player.bust_rate !== undefined && (
                <div className="flex-1 rounded-lg border border-red-200 bg-red-50/50 p-2 text-center">
                  <div className="text-xs text-red-700">Bust Rate</div>
                  <div className="text-sm font-bold text-red-900">
                    {player.bust_rate.toFixed(1)}%
                  </div>
                </div>
              )}
              <div className="flex-1 rounded-lg border border-blue-200 bg-blue-50/50 p-2 text-center">
                <div className="text-xs text-blue-700">Consistency</div>
                <div className="text-sm font-bold text-blue-900">
                  {player.consistency_score.toFixed(1)}/100
                </div>
              </div>
            </div>
          )}

        {/* View Details Button */}
        <button
          onClick={() => router.push(`/player/${player.player_id}`)}
          className="w-full rounded-lg border border-primary/20 bg-primary/5 py-2 text-sm font-medium text-primary transition-colors hover:bg-primary/10"
        >
          <div className="flex items-center justify-center gap-2">
            <Eye className="h-4 w-4" />
            View Full Player Profile
          </div>
        </button>
      </div>
    </Card>
  )
}





