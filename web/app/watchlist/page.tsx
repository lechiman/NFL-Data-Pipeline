'use client'

import { useRouter } from 'next/navigation'
import Link from 'next/link'
import { ArrowLeft, Star, Trash2 } from 'lucide-react'
import { Card } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { useWatchlist } from '@/hooks/use-watchlist'
import { format } from 'date-fns'
import { formatDateOnly } from '@/lib/utils'

export default function WatchlistPage() {
  const router = useRouter()
  const { watchlist, removePlayer, clearWatchlist, isLoaded } = useWatchlist()

  if (!isLoaded) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <div className="text-center">
          <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-blue-600 border-r-transparent"></div>
          <p className="mt-2 text-slate-500">Loading watchlist...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="border-b border-slate-200 bg-white">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <Button variant="ghost" onClick={() => router.push('/')}>
              <ArrowLeft className="mr-2 h-4 w-4" />
              Back
            </Button>
            <h1 className="text-xl font-bold text-slate-900">My Watchlist</h1>
            <div className="w-20" /> {/* Spacer */}
          </div>
        </div>
      </header>

      <main className="container mx-auto px-4 py-8">
        {/* Header Actions */}
        <div className="mb-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Star className="h-6 w-6 fill-yellow-400 text-yellow-400" />
            <div>
              <h2 className="text-2xl font-bold text-slate-900">Your Tracked Players</h2>
              <p className="text-sm text-slate-500">
                {watchlist.length} {watchlist.length === 1 ? 'player' : 'players'} in your watchlist
              </p>
            </div>
          </div>
          {watchlist.length > 0 && (
            <Button variant="outline" onClick={clearWatchlist}>
              <Trash2 className="mr-2 h-4 w-4" />
              Clear All
            </Button>
          )}
        </div>

        {/* Watchlist Content */}
        {watchlist.length === 0 ? (
          <Card className="p-12 text-center">
            <Star className="mx-auto h-12 w-12 text-slate-300" />
            <h3 className="mt-4 text-lg font-semibold text-slate-700">Your watchlist is empty</h3>
            <p className="mt-2 text-slate-500">
              Start tracking players by clicking the star icon on player pages
            </p>
            <div className="mt-6 flex justify-center gap-4">
              <Link href="/browse">
                <Button>Browse Players</Button>
              </Link>
              <Link href="/">
                <Button variant="outline">View Games</Button>
              </Link>
            </div>
          </Card>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {watchlist.map((player) => (
              <Card key={player.id} className="p-6">
                <div className="mb-4 flex items-start justify-between">
                  <div>
                    <Link
                      href={`/player/${player.id}`}
                      className="text-lg font-semibold text-blue-600 hover:text-blue-800 hover:underline"
                    >
                      {player.name}
                    </Link>
                    <div className="mt-1 flex gap-2">
                      <Badge variant="secondary">{player.position}</Badge>
                      <Badge variant="outline">{player.team}</Badge>
                    </div>
                  </div>
                  <button
                    onClick={() => removePlayer(player.id)}
                    className="rounded-sm p-1 text-slate-400 transition-colors hover:bg-slate-100 hover:text-slate-900"
                    title="Remove from watchlist"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>

                <div className="space-y-2 border-t border-slate-200 pt-4">
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-500">Added:</span>
                    <span className="font-medium text-slate-700">
                      {formatDateOnly(player.addedAt)}
                    </span>
                  </div>
                </div>

                <div className="mt-4 flex gap-2">
                  <Link href={`/player/${player.id}`} className="flex-1">
                    <Button variant="outline" size="sm" className="w-full">
                      View Stats
                    </Button>
                  </Link>
                  <Link href={`/compare?players=${player.id}`} className="flex-1">
                    <Button variant="outline" size="sm" className="w-full">
                      Compare
                    </Button>
                  </Link>
                </div>
              </Card>
            ))}
          </div>
        )}

        {/* Info Card */}
        {watchlist.length > 0 && (
          <Card className="mt-8 border-blue-200 bg-blue-50 p-6">
            <h3 className="mb-2 font-semibold text-blue-900">About Watchlist</h3>
            <ul className="space-y-1 text-sm text-blue-700">
              <li>• Your watchlist is stored locally in your browser</li>
              <li>• Track up to any number of players for quick access</li>
              <li>• Use the compare tool to analyze multiple players from your watchlist</li>
              <li>• Visit player pages to add or remove from watchlist</li>
            </ul>
          </Card>
        )}
      </main>
    </div>
  )
}
