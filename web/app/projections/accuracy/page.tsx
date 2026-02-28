'use client'

import { useState, useEffect } from 'react'
import {
  BarChart3,
  TrendingUp,
  Target,
  Award,
  Activity,
  AlertCircle,
  RefreshCw,
  Download,
  Filter,
  ChevronRight,
  Zap,
  Eye,
  TrendingDown,
  Calendar,
  Users,
  ArrowLeft,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import Link from 'next/link'

interface ModelAccuracy {
  model_id: string
  position: string
  model_type: string
  mae: number
  rmse: number
  r2: number
  within_ci_pct: number
  n_predictions: number
  mean_abs_percent_error?: number
}

interface TrendPoint {
  week: number
  mae: number
  rmse: number
  within_ci_pct: number
  n_predictions: number
}

interface LeaderboardEntry {
  rank: number
  model_id: string
  position: string
  model_type: string
  mae: number
  rmse: number
  r2: number
  within_ci_pct: number
  n_predictions: number
}

interface PositionBreakdown {
  position: string
  model_type: string
  mae: number
  rmse: number
  r2: number
  within_ci_pct: number
  n_predictions: number
}

export default function ProjectionAccuracyPage() {
  // Basic filters
  const [season, setSeason] = useState(2025)
  const [modelType, setModelType] = useState<string>('xgboost')
  const [position, setPosition] = useState<string>('')

  // Advanced filters
  const [minWeek, setMinWeek] = useState(1)
  const [maxWeek, setMaxWeek] = useState(18)
  const [minR2, setMinR2] = useState(0)
  const [minPredictions, setMinPredictions] = useState(0)
  const [sortMetric, setSortMetric] = useState<'mae' | 'rmse' | 'r2' | 'within_ci_pct'>('mae')
  const [sortDirection, setSortDirection] = useState<'asc' | 'desc'>('asc')

  // Data state
  const [summary, setSummary] = useState<ModelAccuracy[]>([])
  const [leaderboard, setLeaderboard] = useState<LeaderboardEntry[]>([])
  const [positionBreakdown, setPositionBreakdown] = useState<PositionBreakdown[]>([])
  const [trends, setTrends] = useState<TrendPoint[]>([])
  const [selectedModel, setSelectedModel] = useState<string>('WR_yards_xgboost')

  // UI state
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [viewMode, setViewMode] = useState<'cards' | 'table'>('cards')
  const [showFilters, setShowFilters] = useState(true)
  const [animateCards, setAnimateCards] = useState(false)

  useEffect(() => {
    loadAllData()
    // Trigger animation after mount
    setTimeout(() => setAnimateCards(true), 100)
  }, [])

  const loadAllData = async () => {
    setLoading(true)
    setError(null)

    try {
      await Promise.all([
        loadSummary(),
        loadLeaderboard(),
        loadPositionBreakdown(),
        loadTrends(selectedModel),
      ])
    } catch (err: any) {
      setError(err.message || 'Failed to load accuracy data')
    } finally {
      setLoading(false)
    }
  }

  const loadSummary = async () => {
    try {
      const params = new URLSearchParams({
        season: season.toString(),
        min_week: minWeek.toString(),
        max_week: maxWeek.toString(),
        ...(modelType && { model_type: modelType }),
        ...(position && { position: position }),
      })

      const response = await fetch(`/v1/projection-accuracy/summary?${params}`)
      const data = await response.json()

      // Apply client-side filters
      let filteredModels = data.models || []

      // Filter by minimum R²
      if (minR2 > 0) {
        filteredModels = filteredModels.filter((m: ModelAccuracy) => m.r2 >= minR2)
      }

      // Filter by minimum predictions
      if (minPredictions > 0) {
        filteredModels = filteredModels.filter(
          (m: ModelAccuracy) => m.n_predictions >= minPredictions
        )
      }

      // Sort results
      filteredModels.sort((a: ModelAccuracy, b: ModelAccuracy) => {
        const aVal = a[sortMetric]
        const bVal = b[sortMetric]
        const comparison = aVal < bVal ? -1 : aVal > bVal ? 1 : 0
        return sortDirection === 'asc' ? comparison : -comparison
      })

      setSummary(filteredModels)
    } catch (err) {
      console.error('Failed to load summary:', err)
    }
  }

  const loadLeaderboard = async () => {
    try {
      const params = new URLSearchParams({
        season: season.toString(),
        metric: 'mae',
        ...(position && { position: position }),
      })

      const response = await fetch(`/v1/projection-accuracy/leaderboard?${params}`)
      const data = await response.json()
      setLeaderboard(data.leaderboard || [])
    } catch (err) {
      console.error('Failed to load leaderboard:', err)
    }
  }

  const loadPositionBreakdown = async () => {
    try {
      const params = new URLSearchParams({
        season: season.toString(),
        model_type: modelType,
      })

      const response = await fetch(`/v1/projection-accuracy/position-breakdown?${params}`)
      const data = await response.json()
      setPositionBreakdown(data.breakdown || [])
    } catch (err) {
      console.error('Failed to load position breakdown:', err)
    }
  }

  const loadTrends = async (modelId: string) => {
    try {
      const params = new URLSearchParams({
        model_id: modelId,
        season: season.toString(),
      })

      const response = await fetch(`/v1/projection-accuracy/trends?${params}`)
      const data = await response.json()
      setTrends(data.trends || [])
    } catch (err) {
      console.error('Failed to load trends:', err)
    }
  }

  const handleRefresh = () => {
    setAnimateCards(false)
    setTimeout(() => {
      loadAllData()
      setAnimateCards(true)
    }, 100)
  }

  const handleExportData = () => {
    // Create CSV export
    const csvContent = [
      ['Model ID', 'Position', 'Model Type', 'MAE', 'RMSE', 'R²', 'Within CI %', 'Predictions'],
      ...summary.map((m) => [
        m.model_id,
        m.position,
        m.model_type,
        m.mae.toFixed(2),
        m.rmse.toFixed(2),
        m.r2.toFixed(3),
        m.within_ci_pct.toFixed(1),
        m.n_predictions.toString(),
      ]),
    ]
      .map((row) => row.join(','))
      .join('\n')

    const blob = new Blob([csvContent], { type: 'text/csv' })
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `projection-accuracy-${season}.csv`
    a.click()
  }

  const handleQuickFilter = (filterPosition: string) => {
    setPosition(filterPosition)
    setTimeout(() => loadAllData(), 100)
  }

  const handleModelSelect = (modelId: string) => {
    setSelectedModel(modelId)
    loadTrends(modelId)
  }

  // Helper to get color based on accuracy
  const getAccuracyColor = (r2: number) => {
    if (r2 >= 0.8) return 'text-green-700 bg-green-50'
    if (r2 >= 0.7) return 'text-blue-700 bg-blue-50'
    if (r2 >= 0.6) return 'text-yellow-700 bg-yellow-50'
    return 'text-orange-700 bg-orange-50'
  }

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Back Navigation */}
      <div className="mb-4">
        <Link href="/projections">
          <Button variant="ghost" className="gap-2 text-slate-600 hover:text-slate-900">
            <ArrowLeft className="h-4 w-4" />
            Back to Projections
          </Button>
        </Link>
      </div>

      {/* Header */}
      <div className="animate-fade-in mb-8">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-gradient-to-br from-blue-500 to-blue-600 p-3 shadow-lg">
              <Target className="h-8 w-8 text-white" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-900">Projection Accuracy Dashboard</h1>
              <p className="text-sm text-slate-600">
                Real-time model performance tracking and analysis
              </p>
            </div>
          </div>
          <div className="flex gap-2">
            <Button
              onClick={handleExportData}
              variant="outline"
              className="gap-2"
              disabled={summary.length === 0}
            >
              <Download className="h-4 w-4" />
              Export
            </Button>
            <Button onClick={handleRefresh} variant="outline" className="gap-2" disabled={loading}>
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
          </div>
        </div>

        {/* Quick Stats Bar */}
        <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
          <div className="rounded-lg border border-slate-200 bg-white p-3 shadow-sm transition-shadow hover:shadow-md">
            <div className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-blue-500" />
              <span className="text-xs font-medium text-slate-600">Active Models</span>
            </div>
            <p className="mt-1 text-2xl font-bold text-slate-900">{summary.length}</p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-white p-3 shadow-sm transition-shadow hover:shadow-md">
            <div className="flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-green-500" />
              <span className="text-xs font-medium text-slate-600">Avg R² Score</span>
            </div>
            <p className="mt-1 text-2xl font-bold text-slate-900">
              {summary.length > 0
                ? (summary.reduce((acc, m) => acc + m.r2, 0) / summary.length).toFixed(3)
                : '0.000'}
            </p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-white p-3 shadow-sm transition-shadow hover:shadow-md">
            <div className="flex items-center gap-2">
              <Target className="h-4 w-4 text-orange-500" />
              <span className="text-xs font-medium text-slate-600">Avg MAE</span>
            </div>
            <p className="mt-1 text-2xl font-bold text-slate-900">
              {summary.length > 0
                ? (summary.reduce((acc, m) => acc + m.mae, 0) / summary.length).toFixed(1)
                : '0.0'}
            </p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-white p-3 shadow-sm transition-shadow hover:shadow-md">
            <div className="flex items-center gap-2">
              <Zap className="h-4 w-4 text-purple-500" />
              <span className="text-xs font-medium text-slate-600">Total Predictions</span>
            </div>
            <p className="mt-1 text-2xl font-bold text-slate-900">
              {summary.reduce((acc, m) => acc + m.n_predictions, 0)}
            </p>
          </div>
        </div>
      </div>

      {/* Quick Position Filters */}
      <div className="mb-6 flex items-center justify-between rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex items-center gap-2">
          <Users className="h-5 w-5 text-slate-600" />
          <span className="font-medium text-slate-700">Quick Filters:</span>
        </div>
        <div className="flex gap-2">
          {['All', 'QB', 'RB', 'WR', 'TE'].map((pos) => (
            <button
              key={pos}
              onClick={() => handleQuickFilter(pos === 'All' ? '' : pos)}
              className={`rounded-md px-4 py-2 text-sm font-medium transition-all ${
                (pos === 'All' && position === '') || position === pos
                  ? 'bg-blue-500 text-white shadow-md'
                  : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
              }`}
            >
              {pos}
            </button>
          ))}
        </div>
      </div>

      {/* Filters */}
      <div className="mb-6 rounded-lg border border-slate-200 bg-white shadow-sm">
        <button
          onClick={() => setShowFilters(!showFilters)}
          className="flex w-full items-center justify-between p-4 hover:bg-slate-50"
        >
          <div className="flex items-center gap-2">
            <Filter className="h-5 w-5 text-slate-600" />
            <span className="font-semibold text-slate-900">Advanced Filters</span>
          </div>
          <ChevronRight
            className={`h-5 w-5 text-slate-600 transition-transform ${showFilters ? 'rotate-90' : ''}`}
          />
        </button>

        {showFilters && (
          <div className="border-t border-slate-200 p-6">
            {/* Basic Filters Row */}
            <div className="mb-6">
              <h3 className="mb-3 text-sm font-semibold text-slate-900">Basic Filters</h3>
              <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
                <div>
                  <label className="mb-2 block text-sm font-medium text-slate-700">
                    <Calendar className="mr-1 inline h-3 w-3" />
                    Season
                  </label>
                  <input
                    type="number"
                    value={season}
                    onChange={(e) => setSeason(parseInt(e.target.value))}
                    min={2020}
                    max={2025}
                    className="w-full rounded-md border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  />
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium text-slate-700">
                    Model Type
                  </label>
                  <select
                    value={modelType}
                    onChange={(e) => setModelType(e.target.value)}
                    className="w-full rounded-md border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  >
                    <option value="">All Models</option>
                    <option value="ridge">Ridge</option>
                    <option value="xgboost">XGBoost</option>
                  </select>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium text-slate-700">Position</label>
                  <select
                    value={position}
                    onChange={(e) => setPosition(e.target.value)}
                    className="w-full rounded-md border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  >
                    <option value="">All Positions</option>
                    <option value="QB">QB</option>
                    <option value="RB">RB</option>
                    <option value="WR">WR</option>
                    <option value="TE">TE</option>
                  </select>
                </div>

                <div className="flex items-end">
                  <Button onClick={handleRefresh} disabled={loading} className="w-full">
                    {loading ? 'Loading...' : 'Apply Filters'}
                  </Button>
                </div>
              </div>
            </div>

            {/* Advanced Filters Row */}
            <div className="border-t border-slate-100 pt-6">
              <h3 className="mb-3 text-sm font-semibold text-slate-900">Advanced Filters</h3>
              <div className="grid grid-cols-1 gap-4 md:grid-cols-6">
                {/* Week Range */}
                <div>
                  <label className="mb-2 block text-sm font-medium text-slate-700">Min Week</label>
                  <input
                    type="number"
                    value={minWeek}
                    onChange={(e) => setMinWeek(parseInt(e.target.value))}
                    min={1}
                    max={18}
                    className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  />
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium text-slate-700">Max Week</label>
                  <input
                    type="number"
                    value={maxWeek}
                    onChange={(e) => setMaxWeek(parseInt(e.target.value))}
                    min={1}
                    max={18}
                    className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  />
                </div>

                {/* Quality Thresholds */}
                <div>
                  <label className="mb-2 block text-sm font-medium text-slate-700">
                    Min R² Score
                  </label>
                  <input
                    type="number"
                    value={minR2}
                    onChange={(e) => setMinR2(parseFloat(e.target.value))}
                    min={0}
                    max={1}
                    step={0.1}
                    className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  />
                  <p className="mt-1 text-xs text-slate-500">0 = show all</p>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium text-slate-700">
                    Min Predictions
                  </label>
                  <input
                    type="number"
                    value={minPredictions}
                    onChange={(e) => setMinPredictions(parseInt(e.target.value))}
                    min={0}
                    className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  />
                  <p className="mt-1 text-xs text-slate-500">Sample size filter</p>
                </div>

                {/* Sort Options */}
                <div>
                  <label className="mb-2 block text-sm font-medium text-slate-700">Sort By</label>
                  <select
                    value={sortMetric}
                    onChange={(e) => setSortMetric(e.target.value as any)}
                    className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  >
                    <option value="mae">MAE</option>
                    <option value="rmse">RMSE</option>
                    <option value="r2">R² Score</option>
                    <option value="within_ci_pct">CI %</option>
                  </select>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium text-slate-700">Direction</label>
                  <select
                    value={sortDirection}
                    onChange={(e) => setSortDirection(e.target.value as any)}
                    className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  >
                    <option value="asc">Ascending</option>
                    <option value="desc">Descending</option>
                  </select>
                </div>
              </div>

              {/* Active Filters Summary */}
              <div className="mt-4 flex flex-wrap gap-2">
                {minWeek > 1 && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-blue-100 px-3 py-1 text-xs font-medium text-blue-700">
                    Week ≥ {minWeek}
                    <button onClick={() => setMinWeek(1)} className="hover:text-blue-900">
                      ×
                    </button>
                  </span>
                )}
                {maxWeek < 18 && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-blue-100 px-3 py-1 text-xs font-medium text-blue-700">
                    Week ≤ {maxWeek}
                    <button onClick={() => setMaxWeek(18)} className="hover:text-blue-900">
                      ×
                    </button>
                  </span>
                )}
                {minR2 > 0 && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-green-100 px-3 py-1 text-xs font-medium text-green-700">
                    R² ≥ {minR2.toFixed(1)}
                    <button onClick={() => setMinR2(0)} className="hover:text-green-900">
                      ×
                    </button>
                  </span>
                )}
                {minPredictions > 0 && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-purple-100 px-3 py-1 text-xs font-medium text-purple-700">
                    Predictions ≥ {minPredictions}
                    <button onClick={() => setMinPredictions(0)} className="hover:text-purple-900">
                      ×
                    </button>
                  </span>
                )}
                {(minWeek > 1 || maxWeek < 18 || minR2 > 0 || minPredictions > 0) && (
                  <button
                    onClick={() => {
                      setMinWeek(1)
                      setMaxWeek(18)
                      setMinR2(0)
                      setMinPredictions(0)
                    }}
                    className="inline-flex items-center gap-1 rounded-full bg-slate-200 px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-300"
                  >
                    Clear All Filters
                  </button>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Error */}
      {error && (
        <div className="mb-6 rounded-lg border border-red-200 bg-red-50 p-4">
          <p className="text-sm text-red-800">{error}</p>
        </div>
      )}

      {/* Results Count */}
      {!loading && (
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="rounded-md bg-slate-100 px-3 py-1.5">
              <span className="text-sm font-medium text-slate-900">
                {summary.length} {summary.length === 1 ? 'model' : 'models'} found
              </span>
            </div>
            {(minWeek > 1 ||
              maxWeek < 18 ||
              minR2 > 0 ||
              minPredictions > 0 ||
              position ||
              modelType) && <span className="text-xs text-slate-500">(filtered)</span>}
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setViewMode('cards')}
              className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                viewMode === 'cards'
                  ? 'bg-blue-100 text-blue-700'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              Cards
            </button>
            <button
              onClick={() => setViewMode('table')}
              className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                viewMode === 'table'
                  ? 'bg-blue-100 text-blue-700'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              Table
            </button>
          </div>
        </div>
      )}

      {/* Summary Cards */}
      {!loading && summary.length > 0 && viewMode === 'cards' && (
        <div className="mb-6 grid grid-cols-1 gap-4 md:grid-cols-3">
          {summary.map((model, index) => (
            <div
              key={model.model_id}
              className={`group cursor-pointer rounded-lg border p-6 shadow-sm transition-all hover:shadow-lg ${
                selectedModel === model.model_id
                  ? 'scale-105 border-blue-500 bg-gradient-to-br from-blue-50 to-white'
                  : 'border-slate-200 bg-white hover:-translate-y-1 hover:border-blue-300'
              } ${animateCards ? 'animate-slide-up' : 'opacity-0'}`}
              style={{ animationDelay: `${index * 100}ms` }}
              onClick={() => handleModelSelect(model.model_id)}
            >
              <div className="mb-4 flex items-center justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <h3 className="font-semibold text-slate-900">
                      {model.position} - {model.model_type.toUpperCase()}
                    </h3>
                    {selectedModel === model.model_id && (
                      <span className="animate-pulse rounded-full bg-blue-500 px-2 py-0.5 text-xs font-medium text-white">
                        Active
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-2 text-xs text-slate-500">
                    <Activity className="h-3 w-3" />
                    <span>{model.n_predictions} predictions</span>
                  </div>
                </div>
                <div
                  className={`rounded-full px-3 py-1 text-sm font-semibold shadow-sm ${getAccuracyColor(model.r2)}`}
                >
                  R² {model.r2.toFixed(3)}
                </div>
              </div>

              <div className="mb-4 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-blue-400 to-blue-600 transition-all duration-1000"
                  style={{ width: `${model.r2 * 100}%` }}
                />
              </div>

              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-slate-600">MAE:</span>
                  <span className="font-semibold">{model.mae.toFixed(2)} yds</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-600">RMSE:</span>
                  <span className="font-semibold">{model.rmse.toFixed(2)} yds</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-600">Within CI:</span>
                  <span className="font-semibold text-green-700">
                    {model.within_ci_pct.toFixed(1)}%
                  </span>
                </div>

                <button
                  className="mt-4 flex w-full items-center justify-center gap-1 rounded-md bg-slate-100 px-3 py-2 text-sm font-medium text-slate-700 opacity-0 transition-all hover:bg-slate-200 group-hover:opacity-100"
                  onClick={(e) => {
                    e.stopPropagation()
                    handleModelSelect(model.model_id)
                  }}
                >
                  View Trends
                  <ChevronRight className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Table View */}
      {!loading && summary.length > 0 && viewMode === 'table' && (
        <div className="mb-6 overflow-hidden rounded-lg border border-slate-200 bg-white shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="border-b border-slate-200 bg-slate-50">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                    Model ID
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                    Position
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">Type</th>
                  <th className="px-4 py-3 text-right text-xs font-medium text-slate-700">MAE</th>
                  <th className="px-4 py-3 text-right text-xs font-medium text-slate-700">RMSE</th>
                  <th className="px-4 py-3 text-right text-xs font-medium text-slate-700">R²</th>
                  <th className="px-4 py-3 text-right text-xs font-medium text-slate-700">
                    Within CI
                  </th>
                  <th className="px-4 py-3 text-right text-xs font-medium text-slate-700">
                    Predictions
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {summary.map((model) => (
                  <tr
                    key={model.model_id}
                    className="cursor-pointer transition-colors hover:bg-slate-50"
                    onClick={() => handleModelSelect(model.model_id)}
                  >
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-slate-900">{model.model_id}</span>
                        {selectedModel === model.model_id && (
                          <span className="rounded-full bg-blue-500 px-2 py-0.5 text-xs font-medium text-white">
                            Selected
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <span className="rounded bg-slate-100 px-2 py-1 text-sm font-medium">
                        {model.position}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-700">
                      {model.model_type.toUpperCase()}
                    </td>
                    <td className="px-4 py-3 text-right font-semibold text-slate-900">
                      {model.mae.toFixed(2)}
                    </td>
                    <td className="px-4 py-3 text-right text-slate-700">{model.rmse.toFixed(2)}</td>
                    <td className="px-4 py-3 text-right">
                      <span className={`font-semibold ${getAccuracyColor(model.r2)}`}>
                        {model.r2.toFixed(3)}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right font-semibold text-green-700">
                      {model.within_ci_pct.toFixed(1)}%
                    </td>
                    <td className="px-4 py-3 text-right text-slate-600">{model.n_predictions}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* No Results */}
      {!loading && summary.length === 0 && (
        <div className="mb-6 rounded-lg border border-slate-200 bg-white p-12 text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-slate-100">
            <AlertCircle className="h-8 w-8 text-slate-400" />
          </div>
          <h3 className="mb-2 text-lg font-semibold text-slate-900">No models found</h3>
          <p className="mb-4 text-sm text-slate-600">
            Try adjusting your filters to see more results.
          </p>
          <Button
            onClick={() => {
              setPosition('')
              setModelType('xgboost')
              setMinWeek(1)
              setMaxWeek(18)
              setMinR2(0)
              setMinPredictions(0)
              handleRefresh()
            }}
            variant="outline"
          >
            Reset All Filters
          </Button>
        </div>
      )}

      {/* Trends Chart */}
      {!loading && trends.length > 0 && (
        <div className="animate-fade-in mb-6 rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Activity className="h-5 w-5 text-blue-600" />
              <h2 className="text-lg font-semibold text-slate-900">Weekly Accuracy Trends</h2>
              <span className="rounded-md bg-slate-100 px-2 py-1 text-xs font-medium text-slate-600">
                {selectedModel}
              </span>
            </div>
            <div className="flex gap-2">
              <button className="rounded-md bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-200">
                Last 4 Weeks
              </button>
              <button className="rounded-md bg-blue-500 px-3 py-1 text-xs font-medium text-white hover:bg-blue-600">
                All Weeks
              </button>
            </div>
          </div>

          <div className="overflow-x-auto">
            <div className="min-w-[600px]">
              {/* Simple ASCII-style chart */}
              <div className="space-y-2">
                {trends.map((trend, idx) => (
                  <div
                    key={trend.week}
                    className="group flex cursor-pointer items-center gap-3 rounded-md p-2 transition-colors hover:bg-slate-50"
                    style={{ animationDelay: `${idx * 50}ms` }}
                  >
                    <div className="flex w-16 items-center gap-1 text-sm font-medium text-slate-600">
                      <Calendar className="h-3 w-3" />
                      <span>Wk {trend.week}</span>
                    </div>
                    <div className="relative h-8 flex-1 overflow-hidden rounded-full bg-slate-100 shadow-inner">
                      <div
                        className="flex h-full items-center justify-end rounded-full bg-gradient-to-r from-blue-400 via-blue-500 to-blue-600 pr-2 transition-all duration-500 group-hover:shadow-md"
                        style={{
                          width: `${Math.min((50 / Math.max(...trends.map((t) => t.mae))) * trend.mae, 100)}%`,
                        }}
                      >
                        <span className="text-xs font-bold text-white drop-shadow">
                          {trend.mae.toFixed(1)}
                        </span>
                      </div>
                      <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-white/10 to-transparent" />
                    </div>
                    <div className="flex w-24 items-center gap-1 text-xs">
                      <Target className="h-3 w-3 text-green-600" />
                      <span className="font-medium text-slate-700">
                        {trend.within_ci_pct.toFixed(1)}%
                      </span>
                    </div>
                    <ChevronRight className="h-4 w-4 text-slate-400 opacity-0 transition-opacity group-hover:opacity-100" />
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="mt-4 text-xs text-slate-500">
            Bar length represents MAE (Mean Absolute Error). Lower is better.
          </div>
        </div>
      )}

      {/* Model Leaderboard */}
      {!loading && leaderboard.length > 0 && (
        <div className="mb-6 overflow-hidden rounded-lg border border-slate-200 bg-white">
          <div className="border-b border-slate-200 p-6">
            <div className="flex items-center gap-2">
              <Award className="h-5 w-5 text-amber-500" />
              <h2 className="text-lg font-semibold text-slate-900">Model Leaderboard</h2>
            </div>
            <p className="mt-1 text-sm text-slate-600">
              Ranked by Mean Absolute Error (lower is better)
            </p>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="border-b border-slate-200 bg-slate-50">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">Rank</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">Model</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                    Position
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">MAE</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">RMSE</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">R²</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                    Within CI
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                    Predictions
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {leaderboard.map((entry) => (
                  <tr key={entry.model_id} className="transition-colors hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <div
                        className={`flex h-8 w-8 items-center justify-center rounded-full font-bold ${
                          entry.rank === 1
                            ? 'bg-amber-100 text-amber-700'
                            : entry.rank === 2
                              ? 'bg-slate-200 text-slate-700'
                              : entry.rank === 3
                                ? 'bg-orange-100 text-orange-700'
                                : 'bg-slate-100 text-slate-600'
                        }`}
                      >
                        {entry.rank}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-900">
                        {entry.model_type.toUpperCase()}
                      </div>
                      <div className="text-xs text-slate-500">{entry.model_id}</div>
                    </td>
                    <td className="px-4 py-3">
                      <span className="rounded bg-slate-100 px-2 py-1 text-sm font-medium">
                        {entry.position}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span className="font-semibold text-slate-900">{entry.mae.toFixed(2)}</span>
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-slate-700">{entry.rmse.toFixed(2)}</span>
                    </td>
                    <td className="px-4 py-3">
                      <span className={`font-semibold ${getAccuracyColor(entry.r2)}`}>
                        {entry.r2.toFixed(3)}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span className="font-semibold text-green-700">
                        {entry.within_ci_pct.toFixed(1)}%
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-slate-600">{entry.n_predictions}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Position Breakdown */}
      {!loading && positionBreakdown.length > 0 && (
        <div className="overflow-hidden rounded-lg border border-slate-200 bg-white">
          <div className="border-b border-slate-200 p-6">
            <div className="flex items-center gap-2">
              <BarChart3 className="h-5 w-5 text-blue-600" />
              <h2 className="text-lg font-semibold text-slate-900">Position Breakdown</h2>
            </div>
            <p className="mt-1 text-sm text-slate-600">
              Accuracy metrics by position for {modelType.toUpperCase()} models
            </p>
          </div>

          <div className="p-6">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
              {positionBreakdown.map((pos) => (
                <div key={pos.position} className="rounded-lg border border-slate-200 p-4">
                  <div className="mb-3 flex items-center justify-between">
                    <h3 className="text-lg font-bold text-slate-900">{pos.position}</h3>
                    <div
                      className={`rounded px-2 py-1 text-xs font-semibold ${getAccuracyColor(pos.r2)}`}
                    >
                      R² {pos.r2.toFixed(2)}
                    </div>
                  </div>

                  <div className="space-y-2 text-sm">
                    <div className="flex justify-between">
                      <span className="text-slate-600">MAE:</span>
                      <span className="font-semibold">{pos.mae.toFixed(1)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-600">RMSE:</span>
                      <span className="font-semibold">{pos.rmse.toFixed(1)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-600">Within CI:</span>
                      <span className="font-semibold text-green-700">
                        {pos.within_ci_pct.toFixed(1)}%
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-600">Samples:</span>
                      <span className="text-slate-700">{pos.n_predictions}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Info Section */}
      <div className="mt-8 rounded-lg border border-slate-200 bg-slate-50 p-6">
        <h3 className="mb-3 font-semibold text-slate-900">Metric Definitions</h3>
        <div className="grid grid-cols-1 gap-4 text-sm text-slate-600 md:grid-cols-2">
          <div>
            <p className="mb-1 font-medium text-slate-900">MAE (Mean Absolute Error)</p>
            <p>
              Average absolute difference between predicted and actual values. Lower is better.
              Measured in yards.
            </p>
          </div>
          <div>
            <p className="mb-1 font-medium text-slate-900">RMSE (Root Mean Squared Error)</p>
            <p>
              Square root of average squared errors. Penalizes large errors more than MAE. Lower is
              better.
            </p>
          </div>
          <div>
            <p className="mb-1 font-medium text-slate-900">R² (Coefficient of Determination)</p>
            <p>
              Proportion of variance explained by the model. Ranges from 0 to 1. Higher is better.
              0.8+ is excellent.
            </p>
          </div>
          <div>
            <p className="mb-1 font-medium text-slate-900">Within CI %</p>
            <p>
              Percentage of actual values that fall within the predicted confidence interval.
              Target: 80%+.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
