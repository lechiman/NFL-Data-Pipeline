'use client'

import { 
  TrendingUp, 
  Target, 
  Activity, 
  Users, 
  BarChart3,
  Info,
  Lightbulb,
  BookOpen
} from 'lucide-react'
import { InfoTooltip } from '@/components/ui/tooltip'

export default function GuidePage() {
  return (
    <div className="container mx-auto px-4 py-8 max-w-4xl">
      {/* Header */}
      <div className="mb-12 text-center">
        <div className="flex justify-center mb-4">
          <div className="rounded-full bg-blue-100 p-4">
            <BookOpen className="h-12 w-12 text-blue-600" />
          </div>
        </div>
        <h1 className="text-4xl font-bold text-slate-900 mb-4">
          How to Use Stats
        </h1>
        <p className="text-lg text-slate-600">
          A comprehensive guide to understanding and interpreting player statistics
        </p>
      </div>

      {/* Quick Start */}
      <section className="bg-blue-50 border border-blue-200 rounded-lg p-6 mb-8">
        <div className="flex items-start gap-3">
          <Lightbulb className="h-6 w-6 text-blue-600 mt-1 flex-shrink-0" />
          <div>
            <h2 className="text-lg font-semibold text-blue-900 mb-2">
              Quick Start
            </h2>
            <p className="text-sm text-blue-800 mb-3">
              New to sports analytics? Start here to get up to speed quickly.
            </p>
            <ul className="space-y-2 text-sm text-blue-900">
              <li className="flex items-start gap-2">
                <span className="text-blue-600 font-bold">1.</span>
                <span><strong>Browse Players:</strong> Explore active players by position and team</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="text-blue-600 font-bold">2.</span>
                <span><strong>Check Trends:</strong> Look for players with upward performance trends</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="text-blue-600 font-bold">3.</span>
                <span><strong>Compare Options:</strong> Use the compare tool to evaluate similar players</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="text-blue-600 font-bold">4.</span>
                <span><strong>View Projections:</strong> Check ML-based projections for upcoming games</span>
              </li>
            </ul>
          </div>
        </div>
      </section>

      {/* Key Metrics */}
      <section className="mb-12">
        <h2 className="text-2xl font-bold text-slate-900 mb-6 flex items-center gap-2">
          <BarChart3 className="h-6 w-6 text-blue-600" />
          Key Metrics Explained
        </h2>

        <div className="space-y-6">
          {/* Receiving Stats */}
          <div className="bg-white rounded-lg border border-slate-200 p-6">
            <h3 className="text-lg font-semibold text-slate-900 mb-4">
              Receiving Stats (WR, TE)
            </h3>
            <div className="space-y-4">
              <div>
                <InfoTooltip 
                  label="Targets" 
                  info="Number of times the quarterback throws to this player. High volume = more opportunities."
                />
                <p className="text-sm text-slate-600 mt-1 ml-5">
                  Elite receivers: 8-12+ targets/game. Volume is king for fantasy production.
                </p>
              </div>
              
              <div>
                <InfoTooltip 
                  label="Receptions" 
                  info="Completed catches. Catch rate = Receptions / Targets."
                />
                <p className="text-sm text-slate-600 mt-1 ml-5">
                  Good catch rate: 60-70%. Consistent pass-catchers are valuable for PPR formats.
                </p>
              </div>
              
              <div>
                <InfoTooltip 
                  label="Receiving Yards" 
                  info="Total yards gained on receptions. Big-play ability shows up here."
                />
                <p className="text-sm text-slate-600 mt-1 ml-5">
                  Top WRs: 80-100+ yards/game. YPR (yards per reception) indicates role: deep threat (15+) vs possession (8-12).
                </p>
              </div>
              
              <div>
                <InfoTooltip 
                  label="Target Share" 
                  info="Percentage of team's targets going to this player. Shows usage within offense."
                />
                <p className="text-sm text-slate-600 mt-1 ml-5">
                  High-volume: 20%+. Elite: 25%+. This is the #1 indicator of consistent opportunity.
                </p>
              </div>
              
              <div>
                <InfoTooltip 
                  label="Route Participation" 
                  info="Percentage of pass plays where player runs a route. High = rarely off field."
                />
                <p className="text-sm text-slate-600 mt-1 ml-5">
                  Workhorse receivers: 85%+. Limited role: <70%. Correlates with target opportunity.
                </p>
              </div>
            </div>
          </div>

          {/* Rushing Stats */}
          <div className="bg-white rounded-lg border border-slate-200 p-6">
            <h3 className="text-lg font-semibold text-slate-900 mb-4">
              Rushing Stats (RB)
            </h3>
            <div className="space-y-4">
              <div>
                <InfoTooltip 
                  label="Carries" 
                  info="Number of rushing attempts. Volume is crucial for RB production."
                />
                <p className="text-sm text-slate-600 mt-1 ml-5">
                  Feature backs: 15-20+ carries/game. Committee backs: 8-12. More touches = more points.
                </p>
              </div>
              
              <div>
                <InfoTooltip 
                  label="Rushing Yards" 
                  info="Total yards gained on the ground. Efficiency and volume combined."
                />
                <p className="text-sm text-slate-600 mt-1 ml-5">
                  Top RBs: 80-100+ yards/game. YPC (yards per carry) matters: 4.5+ is good, 5.0+ is elite.
                </p>
              </div>
              
              <div>
                <InfoTooltip 
                  label="Carry Share" 
                  info="Percentage of team's carries. Indicates role in backfield."
                />
                <p className="text-sm text-slate-600 mt-1 ml-5">
                  Workhorse: 60%+. Split backfield: 40-60%. Committee: <40%. Higher share = more stable.
                </p>
              </div>
              
              <div>
                <InfoTooltip 
                  label="Targets (for RB)" 
                  info="Receiving opportunities for running backs. Pass-catching adds PPR value."
                />
                <p className="text-sm text-slate-600 mt-1 ml-5">
                  Pass-catching backs: 4-6+ targets/game. Three-down backs have highest upside.
                </p>
              </div>
            </div>
          </div>

          {/* Fantasy Metrics */}
          <div className="bg-white rounded-lg border border-slate-200 p-6">
            <h3 className="text-lg font-semibold text-slate-900 mb-4">
              Fantasy Metrics
            </h3>
            <div className="space-y-4">
              <div>
                <InfoTooltip 
                  label="Fantasy Points (PPR)" 
                  info="Points Per Reception scoring. 1 point per reception + standard scoring."
                />
                <p className="text-sm text-slate-600 mt-1 ml-5">
                  Top-tier: 18-25+ PPG. Mid-tier: 12-18 PPG. Consistent 15+ PPG players are league winners.
                </p>
              </div>
              
              <div>
                <InfoTooltip 
                  label="Rolling Averages" 
                  info="Average over last N games. Shows recent form vs. season-long performance."
                />
                <p className="text-sm text-slate-600 mt-1 ml-5">
                  3-game: Recent hot/cold streaks. 5-game: Established trends. Use to spot emerging players.
                </p>
              </div>
              
              <div>
                <InfoTooltip 
                  label="Trend Status" 
                  info="Performance trajectory: Improving, Stable, or Declining based on recent games."
                />
                <p className="text-sm text-slate-600 mt-1 ml-5">
                  Improving = buy opportunity. Declining = consider alternatives. Stable = reliable floor.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Opponent Analysis */}
      <section className="mb-12">
        <h2 className="text-2xl font-bold text-slate-900 mb-6 flex items-center gap-2">
          <Users className="h-6 w-6 text-blue-600" />
          Opponent Analysis
        </h2>

        <div className="bg-white rounded-lg border border-slate-200 p-6">
          <div className="space-y-4">
            <div>
              <InfoTooltip 
                label="Defense vs Position (DVP)" 
                info="How well a defense performs against a specific position. Lower rank = tougher matchup."
              />
              <p className="text-sm text-slate-600 mt-1 ml-5">
                Ranks 1-10: Elite defense, tough matchup. Ranks 20-32: Weak defense, favorable matchup.
                Use this to find exploitable matchups.
              </p>
            </div>
            
            <div>
              <InfoTooltip 
                label="Team Pace" 
                info="Plays per game. Faster pace = more opportunities for all players."
              />
              <p className="text-sm text-slate-600 mt-1 ml-5">
                Fast: 68+ plays/game. Average: 62-67. Slow: <62. Fast-paced games create more fantasy points.
              </p>
            </div>
            
            <div>
              <InfoTooltip 
                label="Pass Rate" 
                info="Percentage of plays that are passes. High pass rate favors receivers and QBs."
              />
              <p className="text-sm text-slate-600 mt-1 ml-5">
                Pass-heavy: 60%+. Balanced: 55-60%. Run-heavy: <55%. Consider game script too (trailing teams pass more).
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* How to Use Features */}
      <section className="mb-12">
        <h2 className="text-2xl font-bold text-slate-900 mb-6 flex items-center gap-2">
          <Target className="h-6 w-6 text-blue-600" />
          How to Use Key Features
        </h2>

        <div className="space-y-4">
          <div className="bg-white rounded-lg border border-slate-200 p-6">
            <h3 className="font-semibold text-slate-900 mb-2 flex items-center gap-2">
              <Activity className="h-5 w-5 text-blue-600" />
              Browse & Filter
            </h3>
            <p className="text-sm text-slate-600 mb-2">
              Start by browsing players by position. Use filters to narrow by team or status.
            </p>
            <ul className="text-sm text-slate-600 space-y-1 ml-5 list-disc">
              <li>Sort by recent performance to find hot players</li>
              <li>Filter by position to compare similar players</li>
              <li>Click any player to see detailed stats</li>
            </ul>
          </div>

          <div className="bg-white rounded-lg border border-slate-200 p-6">
            <h3 className="font-semibold text-slate-900 mb-2 flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-blue-600" />
              Projections
            </h3>
            <p className="text-sm text-slate-600 mb-2">
              ML-based projections for upcoming games. Use these as a starting point, not gospel.
            </p>
            <ul className="text-sm text-slate-600 space-y-1 ml-5 list-disc">
              <li>Check confidence intervals for reliability</li>
              <li>Compare projection vs recent form</li>
              <li>Use AI explain to understand drivers</li>
              <li>Consider matchup context (DVP, pace)</li>
            </ul>
          </div>

          <div className="bg-white rounded-lg border border-slate-200 p-6">
            <h3 className="font-semibold text-slate-900 mb-2 flex items-center gap-2">
              <Users className="h-5 w-5 text-blue-600" />
              Compare Players
            </h3>
            <p className="text-sm text-slate-600 mb-2">
              Side-by-side comparison of two players. Great for start/sit decisions.
            </p>
            <ul className="text-sm text-slate-600 space-y-1 ml-5 list-disc">
              <li>Compare similar positions for best results</li>
              <li>Look at recent form (last 3-5 games)</li>
              <li>Check usage metrics (targets, carries)</li>
              <li>Use AI compare for detailed analysis</li>
            </ul>
          </div>
        </div>
      </section>

      {/* Best Practices */}
      <section className="mb-12">
        <h2 className="text-2xl font-bold text-slate-900 mb-6">
          Best Practices
        </h2>

        <div className="bg-slate-50 rounded-lg border border-slate-200 p-6">
          <div className="space-y-4">
            <div>
              <h3 className="font-semibold text-slate-900 mb-2">
                ✅ Do This
              </h3>
              <ul className="space-y-2 text-sm text-slate-700">
                <li className="flex items-start gap-2">
                  <span className="text-green-600">•</span>
                  <span>Focus on volume metrics (targets, carries) for consistency</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-600">•</span>
                  <span>Look at trends over multiple games, not single-game outliers</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-600">•</span>
                  <span>Consider matchups and opponent strength</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-600">•</span>
                  <span>Use multiple data points to make informed decisions</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-600">•</span>
                  <span>Check recent form (last 3 games) vs season averages</span>
                </li>
              </ul>
            </div>

            <div>
              <h3 className="font-semibold text-slate-900 mb-2">
                ❌ Avoid This
              </h3>
              <ul className="space-y-2 text-sm text-slate-700">
                <li className="flex items-start gap-2">
                  <span className="text-red-600">•</span>
                  <span>Don't rely solely on projections for decisions</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-600">•</span>
                  <span>Don't ignore matchup context and opponent defense</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-600">•</span>
                  <span>Don't chase single big games without context</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-600">•</span>
                  <span>Don't overlook usage trends (declining snap share, etc.)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-600">•</span>
                  <span>Don't use this for betting advice (educational only!)</span>
                </li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* Disclaimer */}
      <section className="bg-amber-50 border border-amber-200 rounded-lg p-6">
        <div className="flex items-start gap-3">
          <Info className="h-6 w-6 text-amber-600 mt-0.5 flex-shrink-0" />
          <div>
            <h3 className="font-semibold text-amber-900 mb-2">
              Important Disclaimer
            </h3>
            <p className="text-sm text-amber-800">
              All statistics, projections, and analysis on this platform are for 
              <strong> educational and entertainment purposes only</strong>. This is not financial 
              or betting advice. Player performance can be affected by many factors not captured 
              in statistics (injuries, weather, coaching decisions, etc.). Always do your own 
              research and make informed decisions.
            </p>
          </div>
        </div>
      </section>

      {/* Footer CTA */}
      <div className="text-center mt-12 pt-8 border-t border-slate-200">
        <p className="text-slate-600 mb-4">
          Ready to start analyzing?
        </p>
        <div className="flex flex-col sm:flex-row gap-3 justify-center">
          <a
            href="/browse"
            className="inline-flex items-center justify-center px-6 py-3 rounded-md bg-blue-600 text-white hover:bg-blue-700 font-medium"
          >
            Browse Players
          </a>
          <a
            href="/projections"
            className="inline-flex items-center justify-center px-6 py-3 rounded-md border border-slate-300 text-slate-700 hover:bg-slate-50 font-medium"
          >
            View Projections
          </a>
        </div>
      </div>
    </div>
  )
}

