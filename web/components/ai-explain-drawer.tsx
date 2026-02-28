"use client"

import { Sparkles, X, Loader2, TrendingUp, TrendingDown, Minus } from "lucide-react"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"
import { useEffect, useState } from "react"
import { api } from "@/lib/api"

interface AIExplainDrawerProps {
  open: boolean
  onClose: () => void
  playerId?: number
  playerName?: string
}

interface Insight {
  text: string
  supporting_stat?: string
  confidence?: number
}

interface ExplainData {
  player_id: number
  player_name: string
  position: string
  insights: Insight[]
  time_window: number
  context?: string
}

export function AIExplainDrawer({ open, onClose, playerId, playerName }: AIExplainDrawerProps) {
  const [loading, setLoading] = useState(false)
  const [data, setData] = useState<ExplainData | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (open && playerId) {
      fetchExplanation()
    }
  }, [open, playerId])

  const fetchExplanation = async () => {
    if (!playerId) return

    setLoading(true)
    setError(null)

    try {
      const response = await api.explainView({
        player_id: playerId,
        metrics: [
          { name: "targets", value: 0 },
          { name: "receptions", value: 0 },
          { name: "fantasy_points", value: 0 }
        ],
        time_window: 3
      })
      setData(response)
    } catch (err: any) {
      setError(err.message || "Failed to load explanation")
    } finally {
      setLoading(false)
    }
  }

  return (
    <>
      {/* Backdrop */}
      {open && (
        <div
          className="fixed inset-0 z-40 bg-black/50 backdrop-blur-sm"
          onClick={onClose}
        />
      )}

      {/* Drawer */}
      <div
        className={cn(
          "fixed right-0 top-0 z-50 h-full w-full bg-white shadow-xl transition-transform duration-300 sm:w-96 overflow-y-auto",
          open ? "translate-x-0" : "translate-x-full"
        )}
      >
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-200 p-4 sticky top-0 bg-white">
          <div className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-blue-500" />
            <h2 className="text-lg font-semibold">AI Explain</h2>
          </div>
          <button
            onClick={onClose}
            className="rounded-sm opacity-70 hover:opacity-100"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Content */}
        <div className="p-4 space-y-4">
          {loading && (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
            </div>
          )}

          {error && (
            <div className="rounded-lg bg-red-50 border border-red-200 p-4">
              <p className="text-sm text-red-800">{error}</p>
              <Button
                onClick={fetchExplanation}
                variant="outline"
                size="sm"
                className="mt-2"
              >
                Try Again
              </Button>
            </div>
          )}

          {data && !loading && (
            <>
              {/* Player Info */}
              <div className="border-b pb-3">
                <h3 className="font-semibold text-lg text-slate-900">{data.player_name}</h3>
                <p className="text-sm text-slate-600">{data.position}</p>
                {data.context && (
                  <p className="text-xs text-slate-500 mt-1">{data.context}</p>
                )}
              </div>

              {/* Insights */}
              <div className="space-y-3">
                <h4 className="font-medium text-sm text-slate-700">Key Insights</h4>
                {data.insights.map((insight, idx) => (
                  <div
                    key={idx}
                    className="bg-blue-50 border border-blue-200 rounded-lg p-3 space-y-1"
                  >
                    <div className="flex items-start gap-2">
                      <Sparkles className="h-4 w-4 text-blue-600 mt-0.5 flex-shrink-0" />
                      <p className="text-sm text-slate-900">{insight.text}</p>
                    </div>
                    {insight.supporting_stat && (
                      <p className="text-xs text-slate-600 pl-6">
                        📊 {insight.supporting_stat}
                      </p>
                    )}
                    {insight.confidence && (
                      <div className="pl-6">
                        <div className="flex items-center gap-2">
                          <div className="h-1.5 bg-slate-200 rounded-full flex-1">
                            <div
                              className="h-full bg-blue-500 rounded-full"
                              style={{ width: `${insight.confidence * 100}%` }}
                            />
                          </div>
                          <span className="text-xs text-slate-500">
                            {Math.round(insight.confidence * 100)}%
                          </span>
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>

              {/* Footer Note */}
              <div className="bg-slate-50 rounded-lg p-3 text-xs text-slate-600">
                <p className="font-medium mb-1">About these insights:</p>
                <ul className="list-disc list-inside space-y-0.5">
                  <li>Based on last {data.time_window} games</li>
                  <li>Factual analysis, not predictions</li>
                  <li>References concrete statistics</li>
                </ul>
              </div>
            </>
          )}

          {!loading && !error && !data && (
            <div className="rounded-lg border-2 border-dashed border-slate-200 p-6 text-center">
              <Sparkles className="mx-auto h-8 w-8 text-slate-400" />
              <p className="mt-2 text-sm text-slate-500">
                Select a player to see AI-powered insights
              </p>
            </div>
          )}
        </div>
      </div>
    </>
  )
}

