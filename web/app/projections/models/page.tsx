"use client"

import { useState, useEffect } from "react"
import { Activity, AlertCircle, TrendingUp, Info } from "lucide-react"
import { api } from "@/lib/api"

interface ModelPerformance {
  model_id: string
  position: string
  model_type: string
  target: string
  train_mae: number
  train_rmse: number
  train_r2: number
  n_train_samples: number
  test_mae?: number
  test_rmse?: number
  test_r2?: number
  n_test_samples?: number
  trained_at: string
}

export default function ModelPerformancePage() {
  const [models, setModels] = useState<ModelPerformance[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    loadModelPerformance()
  }, [])

  const loadModelPerformance = async () => {
    setLoading(true)
    setError(null)

    try {
      const response = await api.getModelPerformance()
      setModels(response.models || [])
    } catch (err: any) {
      setError(err.message || "Failed to load model performance")
    } finally {
      setLoading(false)
    }
  }

  const getR2Color = (r2: number) => {
    if (r2 >= 0.5) return "text-green-600"
    if (r2 >= 0.3) return "text-amber-600"
    return "text-red-600"
  }

  const getMAEStatus = (mae: number, position: string) => {
    // Lower is better
    // Rough thresholds based on position
    const thresholds: Record<string, number[]> = {
      "WR": [15, 25],  // <15 good, 15-25 ok, >25 poor
      "RB": [15, 25],
      "TE": [10, 20],
      "QB": [30, 50]
    }

    const [good, ok] = thresholds[position] || [20, 35]

    if (mae < good) return "text-green-600"
    if (mae < ok) return "text-amber-600"
    return "text-red-600"
  }

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center gap-3 mb-2">
          <Activity className="h-8 w-8 text-blue-500" />
          <h1 className="text-3xl font-bold text-slate-900">Model Performance</h1>
        </div>
        <p className="text-slate-600">
          Training and backtest metrics for all prediction models.
        </p>
      </div>

      {/* Disclaimer */}
      <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 mb-6">
        <div className="flex items-start gap-3">
          <AlertCircle className="h-5 w-5 text-amber-600 mt-0.5 flex-shrink-0" />
          <div className="text-sm text-amber-900">
            <p className="font-semibold mb-1">Model Performance Disclaimer</p>
            <p>
              Past performance does not guarantee future results.
              Models are continuously evaluated and updated as new data becomes available.
              Metrics shown are for educational purposes to demonstrate model quality.
            </p>
          </div>
        </div>
      </div>

      {/* Metrics Explanation */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
        <div className="flex items-start gap-3">
          <Info className="h-5 w-5 text-blue-600 mt-0.5 flex-shrink-0" />
          <div className="text-sm text-blue-900">
            <p className="font-semibold mb-2">Understanding Metrics</p>
            <ul className="space-y-1">
              <li><strong>MAE (Mean Absolute Error):</strong> Average yards off from actual. Lower is better.</li>
              <li><strong>RMSE (Root Mean Squared Error):</strong> Penalizes larger errors. Lower is better.</li>
              <li><strong>R² (Coefficient of Determination):</strong> Variance explained (0-1). Higher is better.</li>
              <li><strong>Training metrics:</strong> Performance on training data</li>
              <li><strong>Test metrics:</strong> Performance on unseen holdout data (backtest)</li>
            </ul>
          </div>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-6">
          <p className="text-sm text-red-800">{error}</p>
        </div>
      )}

      {/* Loading */}
      {loading && (
        <div className="flex items-center justify-center py-12">
          <div className="text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
            <p className="text-slate-600">Loading model performance...</p>
          </div>
        </div>
      )}

      {/* Models Table */}
      {!loading && models.length > 0 && (
        <div className="space-y-6">
          {/* Group by position */}
          {["WR", "RB", "TE", "QB"].map((position) => {
            const positionModels = models.filter(m => m.position === position)
            
            if (positionModels.length === 0) return null

            return (
              <div key={position} className="bg-white rounded-lg border border-slate-200 overflow-hidden">
                <div className="bg-slate-50 border-b border-slate-200 px-4 py-3">
                  <h3 className="font-semibold text-slate-900">{position} Models</h3>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead className="bg-slate-50 border-b border-slate-200">
                      <tr>
                        <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                          Model
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                          Train MAE
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                          Train RMSE
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                          Train R²
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                          Test MAE
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                          Test RMSE
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                          Test R²
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                          Samples
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200">
                      {positionModels.map((model) => (
                        <tr key={model.model_id} className="hover:bg-slate-50">
                          <td className="px-4 py-3">
                            <div className="font-medium text-slate-900">
                              {model.model_type.toUpperCase()}
                            </div>
                            <div className="text-xs text-slate-500">{model.target}</div>
                          </td>
                          <td className="px-4 py-3">
                            <span className={`font-medium ${getMAEStatus(model.train_mae, model.position)}`}>
                              {model.train_mae.toFixed(2)}
                            </span>
                          </td>
                          <td className="px-4 py-3">
                            <span className="text-slate-700">{model.train_rmse.toFixed(2)}</span>
                          </td>
                          <td className="px-4 py-3">
                            <span className={`font-medium ${getR2Color(model.train_r2)}`}>
                              {model.train_r2.toFixed(3)}
                            </span>
                          </td>
                          <td className="px-4 py-3">
                            {model.test_mae ? (
                              <span className={`font-medium ${getMAEStatus(model.test_mae, model.position)}`}>
                                {model.test_mae.toFixed(2)}
                              </span>
                            ) : (
                              <span className="text-slate-400">—</span>
                            )}
                          </td>
                          <td className="px-4 py-3">
                            {model.test_rmse ? (
                              <span className="text-slate-700">{model.test_rmse.toFixed(2)}</span>
                            ) : (
                              <span className="text-slate-400">—</span>
                            )}
                          </td>
                          <td className="px-4 py-3">
                            {model.test_r2 ? (
                              <span className={`font-medium ${getR2Color(model.test_r2)}`}>
                                {model.test_r2.toFixed(3)}
                              </span>
                            ) : (
                              <span className="text-slate-400">—</span>
                            )}
                          </td>
                          <td className="px-4 py-3">
                            <div className="text-sm text-slate-700">
                              Train: {model.n_train_samples}
                            </div>
                            {model.n_test_samples && (
                              <div className="text-xs text-slate-500">
                                Test: {model.n_test_samples}
                              </div>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {!loading && models.length === 0 && !error && (
        <div className="bg-slate-50 rounded-lg border border-slate-200 p-12 text-center">
          <Activity className="mx-auto h-12 w-12 text-slate-400 mb-4" />
          <p className="text-slate-600 mb-2">No models found</p>
          <p className="text-sm text-slate-500">
            Train models using the worker/ml/train_models.py script
          </p>
        </div>
      )}

      {/* Additional Info */}
      <div className="mt-8 bg-slate-50 rounded-lg border border-slate-200 p-6">
        <h3 className="font-semibold text-slate-900 mb-3">Model Development Process</h3>
        <div className="space-y-3 text-sm text-slate-600">
          <div>
            <p className="font-medium mb-1">1. Training</p>
            <p>Models are trained on historical data using features like rolling stats, opponent DVP, team pace, and usage metrics.</p>
          </div>
          <div>
            <p className="font-medium mb-1">2. Backtesting</p>
            <p>Models are evaluated on holdout test data (typically from a previous season) to assess real-world performance.</p>
          </div>
          <div>
            <p className="font-medium mb-1">3. Monitoring</p>
            <p>Models are continuously monitored for performance degradation and retrained as new data becomes available.</p>
          </div>
          <div>
            <p className="font-medium mb-1">4. Evaluation</p>
            <p>We use MAE (accuracy), RMSE (error magnitude), and R² (explanatory power) to assess model quality.</p>
          </div>
        </div>
      </div>
    </div>
  )
}

