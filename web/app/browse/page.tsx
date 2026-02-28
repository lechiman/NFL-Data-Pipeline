"use client"

import { useState, useMemo } from "react"
import { useQuery } from "@tanstack/react-query"
import { useRouter } from "next/navigation"
import { ArrowLeft, Search, Filter } from "lucide-react"
import { Card } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Label } from "@/components/ui/label"
import { DataTable, SortableHeader } from "@/components/data-table"
import { ColumnDef } from "@tanstack/react-table"
import { api, PlayerSeasonStats } from "@/lib/api"
import Link from "next/link"

const POSITIONS = ["All", "QB", "RB", "WR", "TE", "K", "DEF"]
const SEASONS = ["2025", "2024", "2023", "2022"]

export default function BrowsePage() {
  const router = useRouter()
  const [searchTerm, setSearchTerm] = useState("")
  const [positionFilter, setPositionFilter] = useState("All")
  const [teamFilter, setTeamFilter] = useState("All")
  const [seasonFilter, setSeasonFilter] = useState("2025")

  const { data: statsResponse, isLoading } = useQuery({
    queryKey: ["stats", positionFilter, seasonFilter],
    queryFn: () =>
      api.getStats({
        position: positionFilter !== "All" ? positionFilter : undefined,
        season: seasonFilter,
        limit: 500,
      }),
  })

  const playersData = statsResponse?.items || []

  // Get unique teams for filter
  const teams = useMemo(() => {
    const uniqueTeams = new Set(playersData.map((p: PlayerSeasonStats) => p.team))
    return ["All", ...Array.from(uniqueTeams).sort()]
  }, [playersData])

  // Filter data based on search and filters
  const filteredData = useMemo(() => {
    return playersData.filter((player: PlayerSeasonStats) => {
      const matchesSearch =
        !searchTerm ||
        player.player_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        player.team.toLowerCase().includes(searchTerm.toLowerCase())
      const matchesTeam = teamFilter === "All" || player.team === teamFilter
      return matchesSearch && matchesTeam
    })
  }, [playersData, searchTerm, teamFilter])

  const columns: ColumnDef<PlayerSeasonStats>[] = [
    {
      accessorKey: "player_name",
      header: ({ column }) => <SortableHeader column={column}>Player</SortableHeader>,
      cell: ({ row }) => (
        <Link
          href={`/player/${row.original.player_id}`}
          className="font-medium text-blue-600 hover:text-blue-800 hover:underline"
        >
          {row.getValue("player_name")}
        </Link>
      ),
    },
    {
      accessorKey: "position",
      header: ({ column }) => <SortableHeader column={column}>Pos</SortableHeader>,
    },
    {
      accessorKey: "team",
      header: ({ column }) => <SortableHeader column={column}>Team</SortableHeader>,
    },
    {
      accessorKey: "games_played",
      header: ({ column }) => <SortableHeader column={column}>GP</SortableHeader>,
    },
    {
      accessorKey: "avg_fantasy_ppr",
      header: ({ column }) => <SortableHeader column={column}>Fant PPG</SortableHeader>,
      cell: ({ row }) => {
        const value = row.getValue("avg_fantasy_ppr") as number
        return <span className="font-medium">{value?.toFixed(1) || "-"}</span>
      },
    },
    {
      accessorKey: "total_rec_yards",
      header: ({ column }) => <SortableHeader column={column}>Rec Yds</SortableHeader>,
      cell: ({ row }) => {
        const value = row.getValue("total_rec_yards") as number
        return value || "-"
      },
    },
    {
      accessorKey: "total_rush_yards",
      header: ({ column }) => <SortableHeader column={column}>Rush Yds</SortableHeader>,
      cell: ({ row }) => {
        const value = row.getValue("total_rush_yards") as number
        return value || "-"
      },
    },
    {
      accessorKey: "total_rec_td",
      header: ({ column }) => <SortableHeader column={column}>Rec TD</SortableHeader>,
      cell: ({ row }) => {
        const value = row.getValue("total_rec_td") as number
        return value || "-"
      },
    },
    {
      accessorKey: "total_rush_td",
      header: ({ column }) => <SortableHeader column={column}>Rush TD</SortableHeader>,
      cell: ({ row }) => {
        const value = row.getValue("total_rush_td") as number
        return value || "-"
      },
    },
    {
      accessorKey: "avg_snap_share",
      header: ({ column }) => <SortableHeader column={column}>Snap %</SortableHeader>,
      cell: ({ row }) => {
        const value = row.getValue("avg_snap_share") as number
        return value ? `${(value * 100).toFixed(1)}%` : "-"
      },
    },
  ]

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="border-b border-slate-200 bg-white">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <Button variant="ghost" onClick={() => router.push("/")}>
              <ArrowLeft className="mr-2 h-4 w-4" />
              Back
            </Button>
            <h1 className="text-xl font-bold text-slate-900">Browse Players</h1>
            <div className="w-20" /> {/* Spacer */}
          </div>
        </div>
      </header>

      <main className="container mx-auto px-4 py-8">
        {/* Filters */}
        <Card className="mb-6 p-6">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
            {/* Search */}
            <div className="space-y-2">
              <Label htmlFor="search">Search</Label>
              <div className="relative">
                <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
                <Input
                  id="search"
                  placeholder="Search players or teams..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>

            {/* Position Filter */}
            <div className="space-y-2">
              <Label htmlFor="position">Position</Label>
              <Select value={positionFilter} onValueChange={setPositionFilter}>
                <SelectTrigger id="position">
                  <SelectValue placeholder="Select position" />
                </SelectTrigger>
                <SelectContent>
                  {POSITIONS.map((pos) => (
                    <SelectItem key={pos} value={pos}>
                      {pos}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {/* Team Filter */}
            <div className="space-y-2">
              <Label htmlFor="team">Team</Label>
              <Select value={teamFilter} onValueChange={setTeamFilter}>
                <SelectTrigger id="team">
                  <SelectValue placeholder="Select team" />
                </SelectTrigger>
                <SelectContent>
                  {teams.map((team) => (
                    <SelectItem key={team} value={team}>
                      {team}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {/* Season Filter */}
            <div className="space-y-2">
              <Label htmlFor="season">Season</Label>
              <Select value={seasonFilter} onValueChange={setSeasonFilter}>
                <SelectTrigger id="season">
                  <SelectValue placeholder="Select season" />
                </SelectTrigger>
                <SelectContent>
                  {SEASONS.map((season) => (
                    <SelectItem key={season} value={season}>
                      {season}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          <div className="mt-4 flex items-center justify-between">
            <p className="text-sm text-slate-500">
              Showing {filteredData.length} of {playersData.length} players
            </p>
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                setSearchTerm("")
                setPositionFilter("All")
                setTeamFilter("All")
              }}
            >
              Clear Filters
            </Button>
          </div>
        </Card>

        {/* Data Table */}
        {isLoading ? (
          <Card className="p-12 text-center">
            <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-blue-600 border-r-transparent"></div>
            <p className="mt-2 text-slate-500">Loading players...</p>
          </Card>
        ) : filteredData.length === 0 ? (
          <Card className="p-12 text-center">
            <Filter className="mx-auto h-12 w-12 text-slate-300" />
            <h3 className="mt-4 text-lg font-semibold text-slate-700">No players found</h3>
            <p className="mt-2 text-slate-500">Try adjusting your filters or search term</p>
          </Card>
        ) : (
          <DataTable columns={columns} data={filteredData} virtualized maxHeight="700px" />
        )}
      </main>
    </div>
  )
}

