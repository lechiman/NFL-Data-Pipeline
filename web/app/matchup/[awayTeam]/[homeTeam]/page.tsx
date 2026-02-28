"use client"

import { useQuery } from "@tanstack/react-query"
import { useParams, useRouter } from "next/navigation"
import { ArrowLeft, TrendingUp, Shield, Zap } from "lucide-react"
import { Card } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs"
import { MetricPill } from "@/components/metric-pill"
import { TrendTag } from "@/components/trend-tag"
import { api, MatchupData } from "@/lib/api"

export default function MatchupPage() {
  const params = useParams()
  const router = useRouter()
  const awayTeam = params.awayTeam as string
  const homeTeam = params.homeTeam as string

  const { data: matchup, isLoading } = useQuery({
    queryKey: ["matchup", awayTeam, homeTeam],
    queryFn: () => api.getMatchup(awayTeam, homeTeam),
  })

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="text-center">
          <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-blue-600 border-r-transparent"></div>
          <p className="mt-2 text-slate-500">Loading matchup...</p>
        </div>
      </div>
    )
  }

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
        {/* Matchup Header */}
        <div className="mb-8 text-center">
          <div className="flex items-center justify-center gap-8">
            <div className="text-right">
              <h1 className="text-4xl font-bold text-slate-900">{awayTeam}</h1>
              <p className="text-slate-500">Away</p>
            </div>
            <div className="text-2xl font-bold text-slate-400">VS</div>
            <div className="text-left">
              <h1 className="text-4xl font-bold text-slate-900">{homeTeam}</h1>
              <p className="text-slate-500">Home</p>
            </div>
          </div>
        </div>

        <Tabs defaultValue="overview" className="space-y-6">
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="positions">Position Edges</TabsTrigger>
            <TabsTrigger value="trends">Recent Form</TabsTrigger>
          </TabsList>

          <TabsContent value="overview">
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
              {/* Away Team Card */}
              <TeamStatsCard team={matchup?.away_team} label="Away" />
              
              {/* Home Team Card */}
              <TeamStatsCard team={matchup?.home_team} label="Home" />
            </div>
          </TabsContent>

          <TabsContent value="positions">
            <Card className="p-6">
              <h3 className="mb-4 text-lg font-semibold">Position-by-Position Edges</h3>
              <div className="space-y-4">
                {matchup?.position_edges ? (
                  Object.entries(matchup.position_edges).map(([position, edge]: [string, any]) => (
                    <PositionEdge
                      key={position}
                      position={position}
                      awayTeam={awayTeam}
                      homeTeam={homeTeam}
                      awayRank={edge.away}
                      homeRank={edge.home}
                    />
                  ))
                ) : (
                  <div className="text-center py-8">
                    <Shield className="mx-auto h-12 w-12 text-slate-300" />
                    <p className="mt-2 text-slate-500">Position edge data coming soon</p>
                  </div>
                )}
              </div>
            </Card>
          </TabsContent>

          <TabsContent value="trends">
            <Card className="p-6">
              <h3 className="mb-4 text-lg font-semibold">Recent Form & Trends</h3>
              <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
                <div>
                  <h4 className="mb-3 font-medium text-slate-700">{awayTeam}</h4>
                  <div className="space-y-2">
                    <TrendTag direction="up" label="Scoring" value="+5.2 PPG" />
                    <TrendTag direction="down" label="Defense" value="-3.1 PPG" />
                    <TrendTag direction="neutral" label="Pace" value="Stable" />
                  </div>
                </div>
                <div>
                  <h4 className="mb-3 font-medium text-slate-700">{homeTeam}</h4>
                  <div className="space-y-2">
                    <TrendTag direction="up" label="Scoring" value="+2.8 PPG" />
                    <TrendTag direction="up" label="Defense" value="+1.5 PPG" />
                    <TrendTag direction="down" label="Pace" value="-2.3" />
                  </div>
                </div>
              </div>
            </Card>
          </TabsContent>
        </Tabs>
      </main>
    </div>
  )
}

function TeamStatsCard({ team, label }: { team?: any; label: string }) {
  if (!team) {
    return (
      <Card className="p-6">
        <h3 className="mb-4 text-lg font-semibold">{label} Team</h3>
        <p className="text-slate-500">Loading team stats...</p>
      </Card>
    )
  }

  return (
    <Card className="p-6">
      <div className="mb-4 flex items-center justify-between">
        <h3 className="text-lg font-semibold">{team.team_name}</h3>
        <div className="text-sm text-slate-500">
          {team.wins}-{team.losses}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <MetricPill label="Points/Game" value={team.points_avg?.toFixed(1) || "N/A"} />
        <MetricPill label="Games" value={team.games_played || 0} />
        {team.pace && <MetricPill label="Pace" value={team.pace.toFixed(1)} variant="secondary" />}
        {team.offensive_rating && (
          <MetricPill label="Off Rating" value={team.offensive_rating.toFixed(1)} variant="success" />
        )}
        {team.defensive_rating && (
          <MetricPill label="Def Rating" value={team.defensive_rating.toFixed(1)} variant="warning" />
        )}
        {team.pass_rate && (
          <MetricPill label="Pass Rate" value={`${(team.pass_rate * 100).toFixed(0)}%`} />
        )}
      </div>
    </Card>
  )
}

function PositionEdge({
  position,
  awayTeam,
  homeTeam,
  awayRank,
  homeRank,
}: {
  position: string
  awayTeam: string
  homeTeam: string
  awayRank: number
  homeRank: number
}) {
  const edge = awayRank < homeRank ? "away" : awayRank > homeRank ? "home" : "even"

  return (
    <div className="flex items-center justify-between rounded-lg border border-slate-200 p-4">
      <div className="flex items-center gap-3">
        <div className="text-sm font-medium text-slate-900">{position}</div>
      </div>
      <div className="flex items-center gap-8">
        <div className={`text-sm ${edge === "away" ? "font-bold text-blue-600" : "text-slate-500"}`}>
          {awayTeam}: #{awayRank}
        </div>
        <div className={`text-sm ${edge === "home" ? "font-bold text-blue-600" : "text-slate-500"}`}>
          {homeTeam}: #{homeRank}
        </div>
      </div>
    </div>
  )
}




