"use client"

import * as React from "react"
import { Check, ChevronsUpDown, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { cn } from "@/lib/utils"

interface Player {
  id: string
  name: string
  team: string
  position: string
}

interface PlayerPickerProps {
  players: Player[]
  selectedPlayers: Player[]
  onSelectPlayer: (player: Player) => void
  onRemovePlayer: (playerId: string) => void
  maxPlayers?: number
  placeholder?: string
}

export function PlayerPicker({
  players,
  selectedPlayers,
  onSelectPlayer,
  onRemovePlayer,
  maxPlayers = 3,
  placeholder = "Search players...",
}: PlayerPickerProps) {
  const [open, setOpen] = React.useState(false)
  const [search, setSearch] = React.useState("")

  const filteredPlayers = React.useMemo(() => {
    if (!search) return players.slice(0, 50) // Limit initial results
    return players.filter(
      (player) =>
        player.name.toLowerCase().includes(search.toLowerCase()) ||
        player.team.toLowerCase().includes(search.toLowerCase())
    ).slice(0, 50)
  }, [players, search])

  const handleSelect = (player: Player) => {
    if (selectedPlayers.length < maxPlayers) {
      onSelectPlayer(player)
      setSearch("")
      setOpen(false)
    }
  }

  return (
    <div className="space-y-2">
      {/* Selected Players */}
      {selectedPlayers.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {selectedPlayers.map((player) => (
            <div
              key={player.id}
              className="flex items-center gap-2 rounded-md border border-slate-200 bg-slate-50 px-3 py-1.5 text-sm"
            >
              <span className="font-medium">{player.name}</span>
              <span className="text-slate-500">
                {player.position} - {player.team}
              </span>
              <button
                onClick={() => onRemovePlayer(player.id)}
                className="ml-1 rounded-sm opacity-70 hover:opacity-100"
              >
                <X className="h-3 w-3" />
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Search Input */}
      {selectedPlayers.length < maxPlayers && (
        <div className="relative">
          <Input
            placeholder={placeholder}
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setOpen(true)
            }}
            onFocus={() => setOpen(true)}
            className="pr-10"
          />
          <ChevronsUpDown className="absolute right-3 top-3 h-4 w-4 opacity-50" />

          {/* Dropdown */}
          {open && (
            <>
              <div
                className="fixed inset-0 z-10"
                onClick={() => setOpen(false)}
              />
              <div className="absolute top-full z-20 mt-1 max-h-60 w-full overflow-auto rounded-md border border-slate-200 bg-white shadow-lg">
                {filteredPlayers.length === 0 ? (
                  <div className="p-4 text-center text-sm text-slate-500">
                    No players found
                  </div>
                ) : (
                  filteredPlayers.map((player) => {
                    const isSelected = selectedPlayers.some((p) => p.id === player.id)
                    return (
                      <button
                        key={player.id}
                        onClick={() => handleSelect(player)}
                        disabled={isSelected}
                        className={cn(
                          "flex w-full items-center justify-between px-4 py-2 text-left text-sm hover:bg-slate-100",
                          isSelected && "bg-slate-50 opacity-50"
                        )}
                      >
                        <div>
                          <div className="font-medium">{player.name}</div>
                          <div className="text-xs text-slate-500">
                            {player.position} - {player.team}
                          </div>
                        </div>
                        {isSelected && <Check className="h-4 w-4" />}
                      </button>
                    )
                  })
                )}
              </div>
            </>
          )}
        </div>
      )}
    </div>
  )
}




