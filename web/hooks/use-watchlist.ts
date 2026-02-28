"use client"

import { useState, useEffect } from "react"

const WATCHLIST_KEY = "sports-analytics-watchlist"

export interface WatchlistPlayer {
  id: string
  name: string
  team: string
  position: string
  addedAt: number
}

export function useWatchlist() {
  const [watchlist, setWatchlist] = useState<WatchlistPlayer[]>([])
  const [isLoaded, setIsLoaded] = useState(false)

  // Load watchlist from localStorage on mount
  useEffect(() => {
    try {
      const stored = localStorage.getItem(WATCHLIST_KEY)
      if (stored) {
        setWatchlist(JSON.parse(stored))
      }
    } catch (error) {
      console.error("Failed to load watchlist:", error)
    } finally {
      setIsLoaded(true)
    }
  }, [])

  // Save watchlist to localStorage whenever it changes
  useEffect(() => {
    if (isLoaded) {
      try {
        localStorage.setItem(WATCHLIST_KEY, JSON.stringify(watchlist))
      } catch (error) {
        console.error("Failed to save watchlist:", error)
      }
    }
  }, [watchlist, isLoaded])

  const addPlayer = (player: Omit<WatchlistPlayer, "addedAt">) => {
    setWatchlist((prev) => {
      if (prev.some((p) => p.id === player.id)) {
        return prev // Already in watchlist
      }
      return [...prev, { ...player, addedAt: Date.now() }]
    })
  }

  const removePlayer = (playerId: string) => {
    setWatchlist((prev) => prev.filter((p) => p.id !== playerId))
  }

  const isInWatchlist = (playerId: string) => {
    return watchlist.some((p) => p.id === playerId)
  }

  const clearWatchlist = () => {
    setWatchlist([])
  }

  return {
    watchlist,
    addPlayer,
    removePlayer,
    isInWatchlist,
    clearWatchlist,
    isLoaded,
  }
}




