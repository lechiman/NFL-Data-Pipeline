'use client'

import { useState, useEffect, useCallback } from 'react'
import {
  TrendingUp,
  AlertCircle,
  Info,
  BarChart3,
  Target,
  ArrowUpDown,
  Activity,
  Award,
  Grid3x3,
  List,
  Download,
  Sparkles,
  ChevronRight,
} from 'lucide-react'
import { api } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { GameEnvironmentBadge } from '@/components/game-environment-badge'
import Link from 'next/link'

interface GameEnvironment {
  spread?: number
  over_under?: number
  implied_total?: number
  opponent_implied_total?: number
  temperature?: number
  wind_speed?: number
  is_dome?: boolean
  precipitation?: string
  weather_description?: string
}

interface Projection {
  player_id: number
  player_name: string
  position: string
  team_abbr: string
  opponent_abbr: string
  is_home: boolean
  projected_yards: number
  confidence_interval_lower: number
  confidence_interval_upper: number
  model_type: string
  recent_form?: {
    avg_fantasy_l3?: number
    avg_targets_l3?: number
    avg_rec_yards_l3?: number
    avg_rush_yards_l3?: number
  }
  matchup_context?: {
    opponent_dvp?: number
    team_pace?: number
    implied_plays?: number
  }
  game_environment?: GameEnvironment
}

interface ModelPerformance {
  model_id: string
  position: string
  model_type: string
  train_mae: number
  train_rmse: number
  train_r2: number
  n_train_samples: number
  trained_at: string
}

type SortField = 'name' | 'projected_yards' | 'confidence_range' | 'recent_form'
type SortDirection = 'asc' | 'desc'
type ViewMode = 'table' | 'cards'

// Position color mapping
const positionColors: Record<string, { bg: string; text: string; border: string }> = {
  QB: { bg: 'bg-red-100', text: 'text-red-700', border: 'border-red-300' },
  RB: { bg: 'bg-green-100', text: 'text-green-700', border: 'border-green-300' },
  WR: { bg: 'bg-blue-100', text: 'text-blue-700', border: 'border-blue-300' },
  TE: { bg: 'bg-orange-100', text: 'text-orange-700', border: 'border-orange-300' },
}

export default function ProjectionsPage() {
  const [week, setWeek] = useState(10)
  const [season, setSeason] = useState(2025)
  const [position, setPosition] = useState<string>('')
  const [modelType, setModelType] = useState('xgboost')
  const [projections, setProjections] = useState<Projection[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [modelPerformance, setModelPerformance] = useState<ModelPerformance[]>([])
  const [sortField, setSortField] = useState<SortField>('projected_yards')
  const [sortDirection, setSortDirection] = useState<SortDirection>('desc')
  const [searchTerm, setSearchTerm] = useState('')
  const [viewMode, setViewMode] = useState<ViewMode>('table')

  const loadProjections = useCallback(async () => {
    setLoading(true)
    setError(null)

    try {
      const response = await api.getProjections({
        week,
        season,
        position: position || undefined,
        model_type: modelType,
      })
      setProjections(response.projections || [])
    } catch (err: any) {
      setError(err.message || 'Failed to load projections')
    } finally {
      setLoading(false)
    }
  }, [week, season, position, modelType])

  const loadModelPerformance = useCallback(async () => {
    try {
      const response = await fetch('/v1/projections/models')
      const data = await response.json()
      setModelPerformance(data.models || [])
    } catch (err) {
      console.error('Failed to load model performance:', err)
    }
  }, [])

  useEffect(() => {
    loadProjections()
  }, [loadProjections])

  useEffect(() => {
    loadModelPerformance()
  }, [loadModelPerformance])

  const handleSearch = () => {
    loadProjections()
  }

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc')
    } else {
      setSortField(field)
      setSortDirection('desc')
    }
  }

  // Filter and sort projections
  const filteredAndSortedProjections = projections
    .filter(
      (proj) =>
        searchTerm === '' || proj.player_name.toLowerCase().includes(searchTerm.toLowerCase())
    )
    .sort((a, b) => {
      let comparison = 0
      switch (sortField) {
        case 'name':
          comparison = a.player_name.localeCompare(b.player_name)
          break
        case 'projected_yards':
          comparison = a.projected_yards - b.projected_yards
          break
        case 'confidence_range':
          const rangeA = a.confidence_interval_upper - a.confidence_interval_lower
          const rangeB = b.confidence_interval_upper - b.confidence_interval_lower
          comparison = rangeA - rangeB
          break
        case 'recent_form':
          const formA = a.recent_form?.avg_rec_yards_l3 || a.recent_form?.avg_rush_yards_l3 || 0
          const formB = b.recent_form?.avg_rec_yards_l3 || b.recent_form?.avg_rush_yards_l3 || 0
          comparison = formA - formB
          break
      }
      return sortDirection === 'asc' ? comparison : -comparison
    })

  // Get current model's performance
  const currentModelPerf = modelPerformance.find(
    (m) => m.model_type === modelType && (position === '' || m.position === position)
  )

  // Get position styling
  const getPositionStyle = (pos: string) => {
    return (
      positionColors[pos] || {
        bg: 'bg-slate-100',
        text: 'text-slate-700',
        border: 'border-slate-300',
      }
    )
  }

  // Calculate summary stats
  const summaryStats = {
    avgProjection:
      projections.length > 0
        ? (
            projections.reduce((sum, p) => sum + (p.projected_yards || 0), 0) /
              projections.length || 0
          ).toFixed(1)
        : '0',
    highestProjection:
      projections.length > 0
        ? (Math.max(...projections.map((p) => p.projected_yards || 0)) || 0).toFixed(1)
        : '0',
    totalPlayers: projections.length,
  }

  // Helper component for confidence interval visualization
  const ConfidenceBar = ({ projection }: { projection: Projection }) => {
    const range =
      (projection.confidence_interval_upper || 0) - (projection.confidence_interval_lower || 0)
    const midpoint = projection.projected_yards || 0
    const lower = projection.confidence_interval_lower || 0
    const upper = projection.confidence_interval_upper || 0

    return (
      <div className="w-full">
        <div className="relative h-8 rounded bg-slate-100">
          <div
            className="absolute h-full rounded bg-gradient-to-r from-blue-200 via-blue-400 to-blue-200"
            style={{
              left: '0%',
              width: '100%',
            }}
          />
          <div
            className="absolute top-1/2 h-full w-0.5 -translate-y-1/2 bg-blue-700"
            style={{ left: '50%' }}
          />
        </div>
        <div className="mt-1 flex justify-between text-xs text-slate-600">
          <span>{(lower ?? 0).toFixed(1)}</span>
          <span className="font-semibold">{(midpoint ?? 0).toFixed(1)}</span>
          <span>{(upper ?? 0).toFixed(1)}</span>
        </div>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Header */}
      <div className="mb-6">
        <div className="mb-2 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <TrendingUp className="h-8 w-8 text-blue-500" />
            <h1 className="text-3xl font-bold text-slate-900">Player Projections</h1>
          </div>
          {/* Quick Actions */}
          <div className="flex gap-2">
            <Link
              href="/projections/accuracy"
              className="inline-flex h-10 items-center justify-center gap-2 whitespace-nowrap rounded-md border border-input bg-background px-4 py-2 text-sm font-medium ring-offset-background transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
            >
              <Target className="h-4 w-4" />
              Model Accuracy
            </Link>
            <Link
              href="/projections/models"
              className="inline-flex h-10 items-center justify-center gap-2 whitespace-nowrap rounded-md border border-input bg-background px-4 py-2 text-sm font-medium ring-offset-background transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
            >
              <Award className="h-4 w-4" />
              All Models
            </Link>
          </div>
        </div>
        <p className="text-slate-600">
          ML-based projections for player performance using Ridge and XGBoost models.
        </p>
      </div>

      {/* Navigation Cards */}
      <div className="mb-6 grid grid-cols-1 gap-3 md:grid-cols-2">
        <Link href="/projections/accuracy">
          <div className="group cursor-pointer rounded-lg border border-slate-200 bg-gradient-to-br from-blue-50 to-white p-4 shadow-sm transition-all hover:border-blue-300 hover:shadow-md">
            <div className="flex items-center gap-3">
              <div className="rounded-lg bg-blue-100 p-2 transition-colors group-hover:bg-blue-200">
                <Target className="h-5 w-5 text-blue-600" />
              </div>
              <div>
                <h3 className="font-semibold text-slate-900">Model Accuracy Dashboard</h3>
                <p className="text-sm text-slate-600">
                  Track model performance, trends, and accuracy metrics
                </p>
              </div>
            </div>
          </div>
        </Link>

        <Link href="/projections/models">
          <div className="group cursor-pointer rounded-lg border border-slate-200 bg-gradient-to-br from-purple-50 to-white p-4 shadow-sm transition-all hover:border-purple-300 hover:shadow-md">
            <div className="flex items-center gap-3">
              <div className="rounded-lg bg-purple-100 p-2 transition-colors group-hover:bg-purple-200">
                <Award className="h-5 w-5 text-purple-600" />
              </div>
              <div>
                <h3 className="font-semibold text-slate-900">All Models</h3>
                <p className="text-sm text-slate-600">
                  View all trained models and their performance metrics
                </p>
              </div>
            </div>
          </div>
        </Link>
      </div>

      {/* Model Performance Cards */}
      {modelPerformance.length > 0 && (
        <div className="mb-6 grid grid-cols-1 gap-4 md:grid-cols-3">
          {modelPerformance
            .filter(
              (m) => m.model_type === modelType && (position === '' || m.position === position)
            )
            .slice(0, 3)
            .map((model) => (
              <div
                key={model.model_id}
                className="rounded-lg border border-blue-200 bg-gradient-to-br from-blue-50 to-white p-4"
              >
                <div className="mb-2 flex items-center gap-2">
                  <BarChart3 className="h-4 w-4 text-blue-600" />
                  <span className="font-semibold text-slate-900">
                    {model.position} - {model.model_type.toUpperCase()}
                  </span>
                </div>
                <div className="space-y-1 text-sm">
                  <div className="flex justify-between">
                    <span className="text-slate-600">R² Score:</span>
                    <span className="font-semibold text-green-700">
                      {model.train_r2 != null && !isNaN(model.train_r2)
                        ? model.train_r2.toFixed(3)
                        : 'N/A'}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-600">MAE:</span>
                    <span className="font-semibold text-slate-900">
                      {model.train_mae != null && !isNaN(model.train_mae)
                        ? model.train_mae.toFixed(2)
                        : 'N/A'}{' '}
                      yards
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-600">Samples:</span>
                    <span className="text-slate-700">{model.n_train_samples}</span>
                  </div>
                </div>
              </div>
            ))}
        </div>
      )}

      {/* Summary Stats */}
      {!loading && projections.length > 0 && (
        <div className="mb-6 grid grid-cols-1 gap-4 md:grid-cols-3">
          <div className="rounded-lg border border-blue-200 bg-gradient-to-br from-blue-50 to-white p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-slate-600">Total Players</p>
                <p className="mt-1 text-3xl font-bold text-slate-900">
                  {summaryStats.totalPlayers}
                </p>
              </div>
              <Target className="h-8 w-8 text-blue-500" />
            </div>
          </div>
          <div className="rounded-lg border border-green-200 bg-gradient-to-br from-green-50 to-white p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-slate-600">Avg Projection</p>
                <p className="mt-1 text-3xl font-bold text-slate-900">
                  {summaryStats.avgProjection}
                </p>
              </div>
              <Activity className="h-8 w-8 text-green-500" />
            </div>
          </div>
          <div className="rounded-lg border border-purple-200 bg-gradient-to-br from-purple-50 to-white p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-slate-600">Top Projection</p>
                <p className="mt-1 text-3xl font-bold text-slate-900">
                  {summaryStats.highestProjection}
                </p>
              </div>
              <Sparkles className="h-8 w-8 text-purple-500" />
            </div>
          </div>
        </div>
      )}

      {/* Disclaimer Banner */}
      <div className="mb-6 rounded-lg border border-amber-200 bg-amber-50 p-4">
        <div className="flex items-start gap-3">
          <AlertCircle className="mt-0.5 h-5 w-5 flex-shrink-0 text-amber-600" />
          <div className="text-sm text-amber-900">
            <p className="mb-1 font-semibold">Educational Use Only</p>
            <p>
              Projections are for educational and entertainment purposes only. Not financial or
              betting advice. Past performance does not guarantee future results.
            </p>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="mb-6 rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center justify-between">
          <h3 className="text-lg font-semibold text-slate-900">Filters & Settings</h3>
          <Button onClick={handleSearch} disabled={loading} size="sm" className="gap-2">
            {loading ? (
              <>
                <div className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
                Loading...
              </>
            ) : (
              <>
                <TrendingUp className="h-4 w-4" />
                Get Projections
              </>
            )}
          </Button>
        </div>

        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">Week</label>
            <input
              type="number"
              value={week}
              onChange={(e) => setWeek(parseInt(e.target.value))}
              min={1}
              max={18}
              className="w-full rounded-md border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">Season</label>
            <input
              type="number"
              value={season}
              onChange={(e) => setSeason(parseInt(e.target.value))}
              min={2020}
              max={2025}
              className="w-full rounded-md border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div className="md:col-span-2">
            <label className="mb-2 block text-sm font-medium text-slate-700">Model Type</label>
            <div className="flex gap-2">
              <button
                onClick={() => setModelType('xgboost')}
                className={`flex-1 rounded-md border px-4 py-2 text-sm font-medium transition-colors ${
                  modelType === 'xgboost'
                    ? 'border-blue-500 bg-blue-50 text-blue-700'
                    : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                }`}
              >
                XGBoost
              </button>
              <button
                onClick={() => setModelType('ridge')}
                className={`flex-1 rounded-md border px-4 py-2 text-sm font-medium transition-colors ${
                  modelType === 'ridge'
                    ? 'border-blue-500 bg-blue-50 text-blue-700'
                    : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                }`}
              >
                Ridge
              </button>
            </div>
          </div>
        </div>

        <div className="mt-4">
          <label className="mb-2 block text-sm font-medium text-slate-700">
            Quick Position Filter
          </label>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => setPosition('')}
              className={`rounded-md border px-4 py-2 text-sm font-medium transition-colors ${
                position === ''
                  ? 'border-slate-700 bg-slate-700 text-white'
                  : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
              }`}
            >
              All Positions
            </button>
            {['QB', 'RB', 'WR', 'TE'].map((pos) => {
              const style = getPositionStyle(pos)
              return (
                <button
                  key={pos}
                  onClick={() => setPosition(pos)}
                  className={`rounded-md border px-4 py-2 text-sm font-medium transition-colors ${
                    position === pos
                      ? `${style.bg} ${style.border} ${style.text}`
                      : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  {pos}
                </button>
              )
            })}
          </div>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="mb-6 rounded-lg border border-red-200 bg-red-50 p-4">
          <p className="text-sm text-red-800">{error}</p>
        </div>
      )}

      {/* Search and Stats Bar */}
      {!loading && projections.length > 0 && (
        <div className="mb-4 rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
            <div className="flex-1">
              <div className="relative">
                <input
                  type="text"
                  placeholder="Search players..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full rounded-md border border-slate-300 px-4 py-2 pl-10 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
                <Target className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-2 text-sm text-slate-600">
                <span>
                  Showing{' '}
                  <strong className="text-slate-900">{filteredAndSortedProjections.length}</strong>{' '}
                  of <strong className="text-slate-900">{projections.length}</strong>
                </span>
              </div>
              <div className="h-6 w-px bg-slate-300" />
              <div className="flex gap-1 rounded-md border border-slate-300 p-1">
                <button
                  onClick={() => setViewMode('table')}
                  className={`rounded p-1.5 transition-colors ${
                    viewMode === 'table'
                      ? 'bg-blue-100 text-blue-700'
                      : 'text-slate-600 hover:bg-slate-100'
                  }`}
                  title="Table View"
                >
                  <List className="h-4 w-4" />
                </button>
                <button
                  onClick={() => setViewMode('cards')}
                  className={`rounded p-1.5 transition-colors ${
                    viewMode === 'cards'
                      ? 'bg-blue-100 text-blue-700'
                      : 'text-slate-600 hover:bg-slate-100'
                  }`}
                  title="Card View"
                >
                  <Grid3x3 className="h-4 w-4" />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Projections - Table View */}
      {!loading && projections.length > 0 && viewMode === 'table' && (
        <div className="overflow-hidden rounded-lg border border-slate-200 bg-white shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="border-b border-slate-200 bg-slate-50">
                <tr>
                  <th
                    className="cursor-pointer px-4 py-3 text-left text-xs font-medium text-slate-700 hover:bg-slate-100"
                    onClick={() => handleSort('name')}
                  >
                    <div className="flex items-center gap-1">
                      Player
                      <ArrowUpDown className="h-3 w-3" />
                      {sortField === 'name' && (
                        <span className="text-blue-600">{sortDirection === 'asc' ? '↑' : '↓'}</span>
                      )}
                    </div>
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                    Position
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                    Matchup
                  </th>
                  <th
                    className="cursor-pointer px-4 py-3 text-left text-xs font-medium text-slate-700 hover:bg-slate-100"
                    onClick={() => handleSort('projected_yards')}
                  >
                    <div className="flex items-center gap-1">
                      Projected Yards
                      <ArrowUpDown className="h-3 w-3" />
                      {sortField === 'projected_yards' && (
                        <span className="text-blue-600">{sortDirection === 'asc' ? '↑' : '↓'}</span>
                      )}
                    </div>
                  </th>
                  <th className="min-w-[200px] px-4 py-3 text-left text-xs font-medium text-slate-700">
                    Confidence Range (80% CI)
                  </th>
                  <th
                    className="cursor-pointer px-4 py-3 text-left text-xs font-medium text-slate-700 hover:bg-slate-100"
                    onClick={() => handleSort('recent_form')}
                  >
                    <div className="flex items-center gap-1">
                      Recent Form
                      <ArrowUpDown className="h-3 w-3" />
                      {sortField === 'recent_form' && (
                        <span className="text-blue-600">{sortDirection === 'asc' ? '↑' : '↓'}</span>
                      )}
                    </div>
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {filteredAndSortedProjections.map((proj) => {
                  const posStyle = getPositionStyle(proj.position)
                  return (
                    <tr key={proj.player_id} className="transition-colors hover:bg-slate-50">
                      <td className="px-4 py-3">
                        <Link
                          href={`/player/${proj.player_id}`}
                          className="group inline-block hover:text-blue-600"
                        >
                          <div className="font-medium text-slate-900 group-hover:text-blue-600">
                            {proj.player_name}
                          </div>
                          <div className="text-xs text-slate-500">{proj.team_abbr}</div>
                        </Link>
                      </td>
                      <td className="px-4 py-3">
                        <span
                          className={`inline-flex rounded-full px-2 py-1 text-xs font-semibold ${posStyle.bg} ${posStyle.text}`}
                        >
                          {proj.position}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <div className="mb-1 text-sm font-medium text-slate-900">
                          {proj.is_home ? 'vs' : '@'} {proj.opponent_abbr}
                        </div>
                        <div className="mb-2 text-xs text-slate-500">
                          {proj.is_home ? 'Home' : 'Away'}
                        </div>
                        <GameEnvironmentBadge environment={proj.game_environment} compact={true} />
                      </td>
                      <td className="px-4 py-3">
                        <div className="text-xl font-bold text-blue-600">
                          {(proj.projected_yards ?? 0).toFixed(1)}
                        </div>
                        <div className="text-xs text-slate-500">yards</div>
                      </td>
                      <td className="px-4 py-3">
                        <ConfidenceBar projection={proj} />
                      </td>
                      <td className="px-4 py-3">
                        {proj.recent_form && (
                          <div className="text-sm">
                            {proj.position === 'WR' || proj.position === 'TE' ? (
                              <>
                                <div className="font-medium text-slate-700">
                                  {(proj.recent_form.avg_rec_yards_l3 ?? 0).toFixed(1)} ypg
                                </div>
                                <div className="text-xs text-slate-500">
                                  {(proj.recent_form.avg_targets_l3 ?? 0).toFixed(1)} targets
                                </div>
                              </>
                            ) : proj.position === 'RB' ? (
                              <div className="font-medium text-slate-700">
                                {(proj.recent_form.avg_rush_yards_l3 ?? 0).toFixed(1)} ypg
                              </div>
                            ) : (
                              <div className="font-medium text-slate-700">
                                {(proj.recent_form.avg_fantasy_l3 ?? 0).toFixed(1)} fpts
                              </div>
                            )}
                          </div>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          {/* Footer */}
          <div className="border-t border-slate-200 bg-slate-50 px-4 py-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Info className="h-4 w-4 text-slate-500" />
                <p className="text-xs text-slate-600">
                  Showing {filteredAndSortedProjections.length} of {projections.length} projections
                  for Week {week}, {season}
                </p>
              </div>
              <div className="text-xs text-slate-600">
                Model: <span className="font-semibold">{modelType.toUpperCase()}</span>
                {currentModelPerf && (
                  <span className="ml-2">
                    | R²:{' '}
                    <span className="font-semibold text-green-700">
                      {currentModelPerf.train_r2 != null && !isNaN(currentModelPerf.train_r2)
                        ? currentModelPerf.train_r2.toFixed(3)
                        : 'N/A'}
                    </span>
                  </span>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Projections - Card View */}
      {!loading && projections.length > 0 && viewMode === 'cards' && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {filteredAndSortedProjections.map((proj) => {
              const posStyle = getPositionStyle(proj.position)
              return (
                <div
                  key={proj.player_id}
                  className="group rounded-lg border border-slate-200 bg-white p-5 shadow-sm transition-all hover:border-blue-300 hover:shadow-md"
                >
                  {/* Header */}
                  <div className="mb-4 flex items-start justify-between">
                    <div className="flex-1">
                      <Link
                        href={`/player/${proj.player_id}`}
                        className="text-lg font-semibold text-slate-900 hover:text-blue-600"
                      >
                        {proj.player_name}
                      </Link>
                      <div className="mt-1 flex items-center gap-2">
                        <span className="text-sm text-slate-600">{proj.team_abbr}</span>
                        <span
                          className={`inline-flex rounded-full px-2 py-0.5 text-xs font-semibold ${posStyle.bg} ${posStyle.text}`}
                        >
                          {proj.position}
                        </span>
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-3xl font-bold text-blue-600">
                        {(proj.projected_yards ?? 0).toFixed(1)}
                      </div>
                      <div className="text-xs text-slate-500">yards</div>
                    </div>
                  </div>

                  {/* Matchup */}
                  <div className="mb-3 rounded-md bg-slate-50 p-3">
                    <div className="mb-1 flex items-center justify-between">
                      <span className="text-sm font-medium text-slate-900">
                        {proj.is_home ? 'vs' : '@'} {proj.opponent_abbr}
                      </span>
                      <span className="text-xs text-slate-500">
                        {proj.is_home ? 'Home' : 'Away'}
                      </span>
                    </div>
                    <GameEnvironmentBadge environment={proj.game_environment} compact={true} />
                  </div>

                  {/* Confidence Range */}
                  <div className="mb-3">
                    <div className="mb-1 text-xs font-medium text-slate-700">
                      Confidence Range (80% CI)
                    </div>
                    <ConfidenceBar projection={proj} />
                  </div>

                  {/* Recent Form */}
                  {proj.recent_form && (
                    <div className="rounded-md border border-slate-200 bg-slate-50 p-3">
                      <div className="mb-1 text-xs font-medium text-slate-700">
                        Recent Form (L3)
                      </div>
                      {proj.position === 'WR' || proj.position === 'TE' ? (
                        <>
                          <div className="font-semibold text-slate-900">
                            {(proj.recent_form.avg_rec_yards_l3 ?? 0).toFixed(1)} ypg
                          </div>
                          <div className="text-xs text-slate-600">
                            {(proj.recent_form.avg_targets_l3 ?? 0).toFixed(1)} targets/game
                          </div>
                        </>
                      ) : proj.position === 'RB' ? (
                        <div className="font-semibold text-slate-900">
                          {(proj.recent_form.avg_rush_yards_l3 ?? 0).toFixed(1)} ypg
                        </div>
                      ) : (
                        <div className="font-semibold text-slate-900">
                          {(proj.recent_form.avg_fantasy_l3 ?? 0).toFixed(1)} fpts/game
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            })}
          </div>

          {/* Footer */}
          <div className="rounded-lg border border-slate-200 bg-slate-50 px-4 py-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Info className="h-4 w-4 text-slate-500" />
                <p className="text-xs text-slate-600">
                  Showing {filteredAndSortedProjections.length} of {projections.length} projections
                  for Week {week}, {season}
                </p>
              </div>
              <div className="text-xs text-slate-600">
                Model: <span className="font-semibold">{modelType.toUpperCase()}</span>
                {currentModelPerf && (
                  <span className="ml-2">
                    | R²:{' '}
                    <span className="font-semibold text-green-700">
                      {currentModelPerf.train_r2 != null && !isNaN(currentModelPerf.train_r2)
                        ? currentModelPerf.train_r2.toFixed(3)
                        : 'N/A'}
                    </span>
                  </span>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Loading State */}
      {loading && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="animate-pulse rounded-lg border border-slate-200 bg-white p-4"
              >
                <div className="h-8 w-20 rounded bg-slate-200"></div>
                <div className="mt-3 h-10 w-full rounded bg-slate-200"></div>
              </div>
            ))}
          </div>
          <div className="space-y-3">
            {[1, 2, 3, 4, 5].map((i) => (
              <div
                key={i}
                className="animate-pulse rounded-lg border border-slate-200 bg-white p-4"
              >
                <div className="flex items-center gap-4">
                  <div className="h-12 w-32 rounded bg-slate-200"></div>
                  <div className="h-12 w-16 rounded bg-slate-200"></div>
                  <div className="h-12 flex-1 rounded bg-slate-200"></div>
                  <div className="h-12 w-24 rounded bg-slate-200"></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Empty State */}
      {!loading && projections.length === 0 && !error && (
        <div className="rounded-lg border border-slate-200 bg-gradient-to-br from-slate-50 to-white p-12 text-center shadow-sm">
          <TrendingUp className="mx-auto mb-4 h-16 w-16 text-slate-400" />
          <h3 className="mb-2 text-xl font-semibold text-slate-900">No projections available</h3>
          <p className="mb-6 text-slate-600">
            Try different filters or check that models are trained for the selected week
          </p>
          <div className="flex flex-col gap-3 sm:flex-row sm:justify-center">
            <Button onClick={handleSearch} className="gap-2">
              <TrendingUp className="h-4 w-4" />
              Refresh Projections
            </Button>
            <Link
              href="/projections/models"
              className="inline-flex h-10 w-full items-center justify-center gap-2 whitespace-nowrap rounded-md border border-input bg-background px-4 py-2 text-sm font-medium ring-offset-background transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 sm:w-auto"
            >
              <Award className="h-4 w-4" />
              View Models
            </Link>
          </div>
        </div>
      )}

      {/* Info Section */}
      <div className="mt-8 rounded-lg border border-slate-200 bg-slate-50 p-6">
        <h3 className="mb-3 font-semibold text-slate-900">About Projections</h3>
        <div className="space-y-2 text-sm text-slate-600">
          <p>
            <strong>Models:</strong> Ridge and XGBoost regression models trained on historical data
          </p>
          <p>
            <strong>Features:</strong> Rolling averages (3/5 games), opponent DVP, team pace/pass
            rate, player usage metrics, home/away, implied plays
          </p>
          <p>
            <strong>Target:</strong> Projected yards (receiving for WR/TE, rushing for RB, passing
            for QB)
          </p>
          <p>
            <strong>Confidence Intervals:</strong> 80% confidence intervals based on model residuals
          </p>
          <p>
            <strong>Evaluation:</strong> Models are backtested on holdout data. View model
            performance metrics{' '}
            <a href="/projections/models" className="text-blue-600 hover:underline">
              here
            </a>
            .
          </p>
        </div>
      </div>
    </div>
  )
}
