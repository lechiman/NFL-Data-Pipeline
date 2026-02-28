"use client"

import { useState } from "react"
import { Sparkles } from "lucide-react"
import { AINLQSearch } from "@/components/ai-nlq-search"
import { Tabs } from "@/components/ui/tabs"

export default function AIInsightsPage() {
  return (
    <div className="container mx-auto px-4 py-8">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center gap-3 mb-2">
          <Sparkles className="h-8 w-8 text-blue-500" />
          <h1 className="text-3xl font-bold text-slate-900">AI Insights</h1>
        </div>
        <p className="text-slate-600">
          Ask questions about players and stats in natural language. Get factual,
          data-driven insights to help interpret performance trends.
        </p>
      </div>

      {/* Features Overview */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        <div className="bg-white rounded-lg border border-slate-200 p-4">
          <div className="flex items-center gap-2 mb-2">
            <Sparkles className="h-5 w-5 text-blue-500" />
            <h3 className="font-semibold text-slate-900">Explain View</h3>
          </div>
          <p className="text-sm text-slate-600">
            Get 2-4 bullet insights on selected metrics and time windows for any player.
          </p>
        </div>

        <div className="bg-white rounded-lg border border-slate-200 p-4">
          <div className="flex items-center gap-2 mb-2">
            <Sparkles className="h-5 w-5 text-blue-500" />
            <h3 className="font-semibold text-slate-900">Compare Players</h3>
          </div>
          <p className="text-sm text-slate-600">
            Compare two players with AI-generated strengths, risks, and key metric differences.
          </p>
        </div>

        <div className="bg-white rounded-lg border border-slate-200 p-4">
          <div className="flex items-center gap-2 mb-2">
            <Sparkles className="h-5 w-5 text-blue-500" />
            <h3 className="font-semibold text-slate-900">Natural Language Query</h3>
          </div>
          <p className="text-sm text-slate-600">
            Ask questions in plain English and get relevant players with stat-based narratives.
          </p>
        </div>
      </div>

      {/* Main Content - NLQ Search */}
      <AINLQSearch />

      {/* Additional Info */}
      <div className="mt-8 bg-slate-50 rounded-lg border border-slate-200 p-6">
        <h3 className="font-semibold text-slate-900 mb-3">About AI Insights</h3>
        <div className="space-y-2 text-sm text-slate-600">
          <p>
            <strong>What it does:</strong> AI Insights helps you understand and compare player
            statistics using natural language. It provides factual, data-driven analysis based
            on recent game performance.
          </p>
          <p>
            <strong>What it doesn't do:</strong> This tool does not generate betting advice,
            predictions, or lines. All insights are interpretive and based on historical stats.
          </p>
          <p>
            <strong>How to use:</strong> For player pages, use the "Explain" button to get
            insights. On the compare page, select two players to see AI-powered comparison.
            Use this page to ask natural language questions about any players.
          </p>
        </div>
      </div>
    </div>
  )
}

