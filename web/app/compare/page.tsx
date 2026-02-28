"use client"

import { useState } from "react"
import { useQuery } from "@tanstack/react-query"
import { useRouter } from "next/navigation"
import { ArrowLeft, Sparkles, Plus } from "lucide-react"
import { Card } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { PlayerPicker } from "@/components/player-picker"
import { MetricPill } from "@/components/metric-pill"
import { MiniChart } from "@/components/mini-chart"
import { AIExplainDrawer } from "@/components/ai-explain-drawer"
import { api } from "@/lib/api"

interface SelectedPlayer {
  id: string
  name: string
  team: string
  position: string
}

export default function ComparePage() {
  const router = useRouter()
  const [selectedPlayers, setSelectedPlayers] = useState<SelectedPlayer[]>([])
  const [aiDrawerOpen, setAiDrawerOpen] = useState(false)

  const { data: allPlayers = [] } = useQuery({
    queryKey: ["players-all"],
    queryFn: () => api.getPlayers({ limit: 500 }),
  })

  const { data: comparisonData, isLoading: isLoadingComparison } = useQuery({
    queryKey: ["compare", selectedPlayers.map((p) => p.id)],
    queryFn: () => api.comparePlayers(selectedPlayers.map((p) => p.id)),
    enabled: selectedPlayers.length >= 2,
  })

  const handleSelectPlayer = (player: SelectedPlayer) => {
    if (selectedPlayers.length < 3) {
      setSelectedPlayers([...selectedPlayers, player])
    }
  }

  const handleRemovePlayer = (playerId: string) => {
    setSelectedPlayers(selectedPlayers.filter((p) => p.id !== playerId))
  }

  // Mock data for demonstration
  const mockPlayerStats = selectedPlayers.map((player) => ({
    ...player,
    fantasyPPG: (Math.random() * 8 + 12).toFixed(1),
    recYards: Math.floor(Math.random() * 400 + 300),
    rushYards: Math.floor(Math.random() * 300 + 200),
    totalTDs: Math.floor(Math.random() * 6 + 3),
    snapShare: ((Math.random() * 20 + 60).toFixed(1)) + "%",
    recent_form: Array.from({ length: 10 }, (_, i) => ({
      name: `W${i + 1}`,
      value: Math.floor(Math.random() * 15 + 10),
    })),
  }))

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="border-b border-slate-200 bg-white">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <Button variant="ghost" onClick={() => router.back()}>
              <ArrowLeft className="mr-2 h-4 w-4" />
              Back
            </Button>
            <h1 className="text-xl font-bold text-slate-900">Compare Players</h1>
            <div className="w-20" /> {/* Spacer for alignment */}
          </div>
        </div>
      </header>

      <main className="container mx-auto px-4 py-8">
        {/* Player Picker */}
        <Card className="mb-6 p-6">
          <h2 className="mb-4 text-lg font-semibold">Select Players to Compare</h2>
          <PlayerPicker
            players={allPlayers}
            selectedPlayers={selectedPlayers}
            onSelectPlayer={handleSelectPlayer}
            onRemovePlayer={handleRemovePlayer}
            maxPlayers={3}
            placeholder="Search for a player..."
          />
          <p className="mt-2 text-sm text-slate-500">
            Select 2-3 players to compare their stats and performance
          </p>
        </Card>

        {/* Comparison Results */}
        {selectedPlayers.length >= 2 ? (
          <>
            {/* Quick Stats Comparison */}
            <Card className="mb-6 p-6">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-lg font-semibold">Key Metrics</h2>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setAiDrawerOpen(true)}
                >
                  <Sparkles className="mr-2 h-4 w-4" />
                  AI Explain
                </Button>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-slate-200">
                      <th className="pb-3 text-left text-sm font-medium text-slate-500">
                        Metric
                      </th>
                      {mockPlayerStats.map((player) => (
                        <th
                          key={player.id}
                          className="pb-3 text-center text-sm font-medium text-slate-900"
                        >
                          {player.name}
                          <div className="text-xs font-normal text-slate-500">
                            {player.position} - {player.team}
                          </div>
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    <tr className="border-b border-slate-100">
                      <td className="py-3 text-sm text-slate-700">Fantasy PPG</td>
                      {mockPlayerStats.map((player) => (
                        <td key={player.id} className="py-3 text-center">
                          <MetricPill label="" value={player.fantasyPPG} variant="success" />
                        </td>
                      ))}
                    </tr>
                    <tr className="border-b border-slate-100">
                      <td className="py-3 text-sm text-slate-700">Receiving Yards</td>
                      {mockPlayerStats.map((player) => (
                        <td key={player.id} className="py-3 text-center">
                          <MetricPill label="" value={player.recYards} variant="secondary" />
                        </td>
                      ))}
                    </tr>
                    <tr className="border-b border-slate-100">
                      <td className="py-3 text-sm text-slate-700">Rushing Yards</td>
                      {mockPlayerStats.map((player) => (
                        <td key={player.id} className="py-3 text-center">
                          <MetricPill label="" value={player.rushYards} variant="secondary" />
                        </td>
                      ))}
                    </tr>
                    <tr className="border-b border-slate-100">
                      <td className="py-3 text-sm text-slate-700">Total TDs</td>
                      {mockPlayerStats.map((player) => (
                        <td key={player.id} className="py-3 text-center">
                          <MetricPill label="" value={player.totalTDs} variant="success" />
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <td className="py-3 text-sm text-slate-700">Snap Share</td>
                      {mockPlayerStats.map((player) => (
                        <td key={player.id} className="py-3 text-center">
                          <MetricPill label="" value={player.snapShare} variant="warning" />
                        </td>
                      ))}
                    </tr>
                  </tbody>
                </table>
              </div>
            </Card>

            {/* Performance Charts */}
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
              {mockPlayerStats.map((player) => (
                <Card key={player.id} className="p-6">
                  <h3 className="mb-2 font-semibold text-slate-900">{player.name}</h3>
                  <p className="mb-4 text-sm text-slate-500">
                    {player.position} - {player.team}
                  </p>
                  <div className="mb-2 text-xs font-medium text-slate-600">
                    Last 10 Games
                  </div>
                  <MiniChart data={player.recent_form} height={100} />
                </Card>
              ))}
            </div>

            {/* Rolling Windows Comparison */}
            <Card className="mt-6 p-6">
              <h2 className="mb-4 text-lg font-semibold">Rolling Averages (Points)</h2>
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-3">
                {mockPlayerStats.map((player) => (
                  <div key={player.id}>
                    <h3 className="mb-3 font-medium text-slate-700">{player.name}</h3>
                    <div className="space-y-2">
                      <div className="flex justify-between">
                        <span className="text-sm text-slate-500">Last 3 Games:</span>
                        <span className="font-medium">{(parseFloat(player.ppg) + 2).toFixed(1)}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-sm text-slate-500">Last 5 Games:</span>
                        <span className="font-medium">{(parseFloat(player.ppg) + 1).toFixed(1)}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-sm text-slate-500">Last 10 Games:</span>
                        <span className="font-medium">{player.ppg}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          </>
        ) : (
          <Card className="p-12 text-center">
            <Plus className="mx-auto h-12 w-12 text-slate-300" />
            <h3 className="mt-4 text-lg font-semibold text-slate-700">
              Select at least 2 players
            </h3>
            <p className="mt-2 text-slate-500">
              Use the search above to add players to your comparison
            </p>
          </Card>
        )}
      </main>

      <AIExplainDrawer
        open={aiDrawerOpen}
        onClose={() => setAiDrawerOpen(false)}
        title="Player Comparison Analysis"
        context={`Comparing ${selectedPlayers.map((p) => p.name).join(", ")}`}
      />
    </div>
  )
}

