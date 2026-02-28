"use client"

import { useState } from "react"
import { Search, Sparkles, Loader2, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Select } from "@/components/ui/select"
import { api } from "@/lib/api"
import { cn } from "@/lib/utils"

interface NLQResult {
  player_id: number
  player_name: string
  position: string
  team_abbr: string
  relevant_stats: Record<string, any>
  relevance_score?: number
}

interface NLQData {
  question: string
  narrative: string
  results: NLQResult[]
  total_results: number
  glossary_context?: string
}

export function AINLQSearch() {
  const [question, setQuestion] = useState("")
  const [positionFilter, setPositionFilter] = useState<string>("")
  const [loading, setLoading] = useState(false)
  const [data, setData] = useState<NLQData | null>(null)
  const [error, setError] = useState<string | null>(null)

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!question.trim()) return

    setLoading(true)
    setError(null)

    try {
      const response = await api.naturalLanguageQuery({
        question: question.trim(),
        max_results: 15,
        position_filter: positionFilter || undefined
      })
      setData(response)
    } catch (err: any) {
      setError(err.message || "Failed to process query")
    } finally {
      setLoading(false)
    }
  }

  const clearSearch = () => {
    setQuestion("")
    setData(null)
    setError(null)
  }

  const exampleQuestions = [
    "Which WRs are trending up in targets?",
    "Show me high-volume running backs",
    "Who are the most consistent tight ends?",
    "Find receivers with improving catch rates"
  ]

  return (
    <div className="space-y-6">
      {/* Search Form */}
      <div className="bg-white rounded-lg border border-slate-200 p-6 space-y-4">
        <div className="flex items-center gap-2 mb-4">
          <Sparkles className="h-5 w-5 text-blue-500" />
          <h2 className="text-lg font-semibold">Ask About Players</h2>
        </div>

        <form onSubmit={handleSearch} className="space-y-4">
          <div className="flex gap-2">
            <div className="flex-1">
              <Input
                type="text"
                placeholder="Ask a question about players and stats..."
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                className="w-full"
              />
            </div>
            <select
              value={positionFilter}
              onChange={(e) => setPositionFilter(e.target.value)}
              className="px-3 py-2 border border-slate-300 rounded-md text-sm"
            >
              <option value="">All Positions</option>
              <option value="QB">QB</option>
              <option value="RB">RB</option>
              <option value="WR">WR</option>
              <option value="TE">TE</option>
            </select>
            <Button type="submit" disabled={loading || !question.trim()}>
              {loading ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Search className="h-4 w-4" />
              )}
              <span className="ml-2">Search</span>
            </Button>
          </div>

          {/* Example Questions */}
          {!data && (
            <div className="space-y-2">
              <p className="text-xs text-slate-600 font-medium">Example questions:</p>
              <div className="flex flex-wrap gap-2">
                {exampleQuestions.map((example, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => setQuestion(example)}
                    className="text-xs bg-slate-100 hover:bg-slate-200 text-slate-700 px-3 py-1.5 rounded-full transition-colors"
                  >
                    {example}
                  </button>
                ))}
              </div>
            </div>
          )}
        </form>
      </div>

      {/* Error */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <p className="text-sm text-red-800">{error}</p>
          <Button
            onClick={() => handleSearch({ preventDefault: () => {} } as any)}
            variant="outline"
            size="sm"
            className="mt-2"
          >
            Try Again
          </Button>
        </div>
      )}

      {/* Results */}
      {data && !loading && (
        <div className="space-y-4">
          {/* Narrative */}
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <div className="flex items-start gap-3">
              <Sparkles className="h-5 w-5 text-blue-600 mt-0.5 flex-shrink-0" />
              <div className="flex-1">
                <p className="text-sm text-slate-900 mb-2">{data.narrative}</p>
                {data.glossary_context && (
                  <p className="text-xs text-slate-600 italic">{data.glossary_context}</p>
                )}
              </div>
              <button
                onClick={clearSearch}
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* Results Table */}
          <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-slate-50 border-b border-slate-200">
                  <tr>
                    <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                      Player
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                      Position
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                      Team
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                      Fantasy PPG
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                      Games
                    </th>
                    {data.results[0]?.relevance_score && (
                      <th className="px-4 py-3 text-left text-xs font-medium text-slate-700">
                        Relevance
                      </th>
                    )}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {data.results.map((result, idx) => (
                    <tr
                      key={result.player_id}
                      className="hover:bg-slate-50 cursor-pointer transition-colors"
                      onClick={() => window.open(`/player/${result.player_id}`, "_blank")}
                    >
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          <span className="text-xs text-slate-500 w-5">#{idx + 1}</span>
                          <span className="text-sm font-medium text-slate-900">
                            {result.player_name}
                          </span>
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <span className="text-sm text-slate-700">{result.position}</span>
                      </td>
                      <td className="px-4 py-3">
                        <span className="text-sm text-slate-700">{result.team_abbr}</span>
                      </td>
                      <td className="px-4 py-3">
                        <span className="text-sm font-medium text-slate-900">
                          {result.relevant_stats.fantasy_ppg || "N/A"}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <span className="text-sm text-slate-700">
                          {result.relevant_stats.games_played || 0}
                        </span>
                      </td>
                      {result.relevance_score && (
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-2">
                            <div className="h-1.5 w-16 bg-slate-200 rounded-full">
                              <div
                                className="h-full bg-blue-500 rounded-full"
                                style={{ width: `${result.relevance_score * 100}%` }}
                              />
                            </div>
                            <span className="text-xs text-slate-600">
                              {Math.round(result.relevance_score * 100)}%
                            </span>
                          </div>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Footer */}
            <div className="bg-slate-50 px-4 py-3 border-t border-slate-200">
              <p className="text-xs text-slate-600">
                Found {data.total_results} players · Click a row to view details
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Info Box */}
      {!data && !loading && (
        <div className="bg-slate-50 rounded-lg border border-slate-200 p-4">
          <p className="text-sm text-slate-700 font-medium mb-2">
            How Natural Language Search Works:
          </p>
          <ul className="space-y-1 text-sm text-slate-600">
            <li>• Ask questions in plain English about players and stats</li>
            <li>• Results are based on recent performance and trends</li>
            <li>• Filter by position for more specific results</li>
            <li>• All insights are factual and stat-based, not predictive</li>
          </ul>
        </div>
      )}
    </div>
  )
}

