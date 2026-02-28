"use client"

import { useState, useMemo } from "react"
import { useQuery } from "@tanstack/react-query"
import { useRouter } from "next/navigation"
import { ArrowLeft, Search, Trophy, TrendingUp, TrendingDown } from "lucide-react"
import { Card } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Label } from "@/components/ui/label"
import { DataTable, SortableHeader } from "@/components/data-table"
import { ColumnDef } from "@tanstack/react-table"
import { api, TeamWithStats } from "@/lib/api"
import Link from "next/link"
import { Badge } from "@/components/ui/badge"

const CONFERENCES = ["All", "AFC", "NFC"]
const DIVISIONS = ["All", "North", "South", "East", "West"]
const SEASONS = ["2025", "2024", "2023", "2022"]

// Helper function to get rank color
function getRankColor(rank?: number): string {
  if (!rank) return "text-slate-500"
  if (rank <= 5) return "text-green-600"
  if (rank <= 10) return "text-blue-600"
  if (rank <= 20) return "text-yellow-600"
  return "text-red-600"
}

// Helper function to get rank badge variant
function getRankBadgeVariant(rank?: number): "default" | "secondary" | "outline" | "destructive" {
  if (!rank) return "outline"
  if (rank <= 5) return "default"
  if (rank <= 10) return "secondary"
  return "outline"
}

export default function TeamsPage() {
  const router = useRouter()
  const [searchTerm, setSearchTerm] = useState("")
  const [conferenceFilter, setConferenceFilter] = useState("All")
  const [divisionFilter, setDivisionFilter] = useState("All")
  const [seasonFilter, setSeasonFilter] = useState("2025")

  const { data: teamsResponse, isLoading } = useQuery({
    queryKey: ["teams", seasonFilter, conferenceFilter, divisionFilter],
    queryFn: () =>
      api.getTeams({
        season: parseInt(seasonFilter),
        conference: conferenceFilter !== "All" ? conferenceFilter : undefined,
        division: divisionFilter !== "All" ? divisionFilter : undefined,
      }),
  })

  const teamsData = teamsResponse?.items || []

  // Filter data based on search
  const filteredData = useMemo(() => {
    return teamsData.filter((team: TeamWithStats) => {
      const matchesSearch =
        !searchTerm ||
        team.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        team.abbr.toLowerCase().includes(searchTerm.toLowerCase())
      return matchesSearch
    })
  }, [teamsData, searchTerm])

  const columns: ColumnDef<TeamWithStats>[] = [
    {
      accessorKey: "abbr",
      header: ({ column }) => <SortableHeader column={column}>Team</SortableHeader>,
      cell: ({ row }) => (
        <div className="flex items-center gap-2">
          <div className="font-bold text-lg">{row.original.abbr}</div>
          <div className="text-sm text-slate-600">{row.original.name}</div>
        </div>
      ),
    },
    {
      accessorKey: "conference",
      header: ({ column }) => <SortableHeader column={column}>Conf</SortableHeader>,
      cell: ({ row }) => (
        <Badge variant={row.original.conference === "AFC" ? "default" : "secondary"}>
          {row.original.conference}
        </Badge>
      ),
    },
    {
      accessorKey: "division",
      header: ({ column }) => <SortableHeader column={column}>Div</SortableHeader>,
    },
    {
      accessorKey: "off_rank",
      header: ({ column }) => <SortableHeader column={column}>Off Rank</SortableHeader>,
      cell: ({ row }) => {
        const rank = row.original.off_rank
        return rank ? (
          <div className="flex items-center gap-1">
            <Badge variant={getRankBadgeVariant(rank)} className={getRankColor(rank)}>
              #{rank}
            </Badge>
            {rank <= 5 && <TrendingUp className="h-3 w-3 text-green-600" />}
            {rank > 20 && <TrendingDown className="h-3 w-3 text-red-600" />}
          </div>
        ) : (
          <span className="text-slate-400">-</span>
        )
      },
    },
    {
      accessorKey: "def_rank",
      header: ({ column }) => <SortableHeader column={column}>Def Rank</SortableHeader>,
      cell: ({ row }) => {
        const rank = row.original.def_rank
        return rank ? (
          <div className="flex items-center gap-1">
            <Badge variant={getRankBadgeVariant(rank)} className={getRankColor(rank)}>
              #{rank}
            </Badge>
            {rank <= 5 && <TrendingUp className="h-3 w-3 text-green-600" />}
            {rank > 20 && <TrendingDown className="h-3 w-3 text-red-600" />}
          </div>
        ) : (
          <span className="text-slate-400">-</span>
        )
      },
    },
    {
      accessorKey: "avg_points_per_game",
      header: ({ column }) => <SortableHeader column={column}>PPG</SortableHeader>,
      cell: ({ row }) => {
        const value = row.original.avg_points_per_game
        return value ? (
          <span className="font-medium">{value.toFixed(1)}</span>
        ) : (
          <span className="text-slate-400">-</span>
        )
      },
    },
    {
      accessorKey: "avg_plays_per_game",
      header: ({ column }) => <SortableHeader column={column}>Plays/G</SortableHeader>,
      cell: ({ row }) => {
        const value = row.original.avg_plays_per_game
        return value ? value.toFixed(1) : "-"
      },
    },
    {
      accessorKey: "avg_pace",
      header: ({ column }) => <SortableHeader column={column}>Pace</SortableHeader>,
      cell: ({ row }) => {
        const value = row.original.avg_pace
        return value ? value.toFixed(2) : "-"
      },
    },
    {
      accessorKey: "avg_pass_rate",
      header: ({ column }) => <SortableHeader column={column}>Pass %</SortableHeader>,
      cell: ({ row }) => {
        const value = row.original.avg_pass_rate
        return value ? `${(value * 100).toFixed(1)}%` : "-"
      },
    },
    {
      id: "dvp",
      header: "DVP Rankings",
      cell: ({ row }) => {
        const { dvp_qb_rank, dvp_rb_rank, dvp_wr_rank, dvp_te_rank } = row.original
        return (
          <div className="flex gap-1 text-xs">
            {dvp_qb_rank && (
              <div className={`font-medium ${getRankColor(dvp_qb_rank)}`}>
                QB:{dvp_qb_rank}
              </div>
            )}
            {dvp_rb_rank && (
              <div className={`font-medium ${getRankColor(dvp_rb_rank)}`}>
                RB:{dvp_rb_rank}
              </div>
            )}
            {dvp_wr_rank && (
              <div className={`font-medium ${getRankColor(dvp_wr_rank)}`}>
                WR:{dvp_wr_rank}
              </div>
            )}
            {dvp_te_rank && (
              <div className={`font-medium ${getRankColor(dvp_te_rank)}`}>
                TE:{dvp_te_rank}
              </div>
            )}
          </div>
        )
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
            <div className="flex items-center gap-2">
              <Trophy className="h-6 w-6 text-blue-600" />
              <h1 className="text-xl font-bold text-slate-900">Team Rankings & Stats</h1>
            </div>
            <div className="w-20" /> {/* Spacer */}
          </div>
        </div>
      </header>

      <main className="container mx-auto px-4 py-8">
        {/* Info Card */}
        <Card className="mb-6 bg-blue-50 border-blue-200 p-4">
          <div className="flex items-start gap-3">
            <Trophy className="h-5 w-5 text-blue-600 mt-0.5" />
            <div>
              <h3 className="font-semibold text-blue-900 mb-1">Team Rankings & Analytics</h3>
              <p className="text-sm text-blue-700">
                View team statistics including offensive/defensive rankings, pace metrics, and defense vs. position (DVP) rankings. 
                Lower DVP ranks indicate stronger defenses against that position.
              </p>
            </div>
          </div>
        </Card>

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
                  placeholder="Search teams..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>

            {/* Conference Filter */}
            <div className="space-y-2">
              <Label htmlFor="conference">Conference</Label>
              <Select value={conferenceFilter} onValueChange={setConferenceFilter}>
                <SelectTrigger id="conference">
                  <SelectValue placeholder="Select conference" />
                </SelectTrigger>
                <SelectContent>
                  {CONFERENCES.map((conf) => (
                    <SelectItem key={conf} value={conf}>
                      {conf}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {/* Division Filter */}
            <div className="space-y-2">
              <Label htmlFor="division">Division</Label>
              <Select value={divisionFilter} onValueChange={setDivisionFilter}>
                <SelectTrigger id="division">
                  <SelectValue placeholder="Select division" />
                </SelectTrigger>
                <SelectContent>
                  {DIVISIONS.map((div) => (
                    <SelectItem key={div} value={div}>
                      {div}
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
              Showing {filteredData.length} of {teamsData.length} teams
            </p>
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                setSearchTerm("")
                setConferenceFilter("All")
                setDivisionFilter("All")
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
            <p className="mt-2 text-slate-500">Loading teams...</p>
          </Card>
        ) : filteredData.length === 0 ? (
          <Card className="p-12 text-center">
            <Trophy className="mx-auto h-12 w-12 text-slate-300" />
            <h3 className="mt-4 text-lg font-semibold text-slate-700">No teams found</h3>
            <p className="mt-2 text-slate-500">Try adjusting your filters or search term</p>
          </Card>
        ) : (
          <div>
            <DataTable columns={columns} data={filteredData} />
            
            {/* Legend */}
            <Card className="mt-6 p-4 bg-slate-50">
              <h4 className="font-semibold text-sm mb-2">Legend:</h4>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-xs text-slate-600">
                <div><strong>Off Rank:</strong> Offensive ranking by points per game</div>
                <div><strong>Def Rank:</strong> Defensive ranking by points allowed per game</div>
                <div><strong>PPG:</strong> Points per game</div>
                <div><strong>Plays/G:</strong> Total plays per game</div>
                <div><strong>Pace:</strong> Plays per minute</div>
                <div><strong>Pass %:</strong> Pass attempt rate</div>
                <div><strong>DVP:</strong> Defense vs. Position rankings (lower is tougher defense)</div>
              </div>
            </Card>
          </div>
        )}
      </main>
    </div>
  )
}

