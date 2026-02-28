'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import {
  Home,
  Search,
  GitCompare,
  Star,
  Menu,
  X,
  Sparkles,
  TrendingUp,
  BookOpen,
  DollarSign,
  Shield,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { useState } from 'react'

const navigation = [
  { name: 'Home', href: '/', icon: Home },
  { name: 'Browse', href: '/browse', icon: Search },
  { name: 'Teams', href: '/teams', icon: Shield },
  { name: 'Compare', href: '/compare', icon: GitCompare },
  { name: 'Betting', href: '/betting', icon: DollarSign },
  { name: 'Projections', href: '/projections', icon: TrendingUp },
  { name: 'AI Insights', href: '/ai-insights', icon: Sparkles },
  { name: 'Guide', href: '/guide', icon: BookOpen },
  { name: 'Watchlist', href: '/watchlist', icon: Star },
]

export function Navigation() {
  const pathname = usePathname()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  return (
    <>
      {/* Desktop Navigation */}
      <nav className="hidden md:flex md:gap-2">
        {navigation.map((item) => {
          const Icon = item.icon
          const isActive = pathname === item.href
          return (
            <Link key={item.name} href={item.href}>
              <button
                className={cn(
                  'inline-flex h-10 items-center justify-center gap-2 whitespace-nowrap rounded-md px-4 py-2 text-sm font-medium ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50',
                  isActive
                    ? 'pointer-events-none bg-primary text-primary-foreground hover:bg-primary/90'
                    : 'hover:bg-accent hover:text-accent-foreground'
                )}
              >
                <Icon className="h-4 w-4" />
                {item.name}
              </button>
            </Link>
          )
        })}
      </nav>

      {/* Mobile Menu Button */}
      <button
        className="rounded-md p-2 text-slate-700 hover:bg-slate-100 md:hidden"
        onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
      >
        {mobileMenuOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
      </button>

      {/* Mobile Navigation */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 top-16 z-50 bg-white md:hidden">
          <nav className="container mx-auto flex flex-col gap-2 p-4">
            {navigation.map((item) => {
              const Icon = item.icon
              const isActive = pathname === item.href
              return (
                <Link key={item.name} href={item.href} onClick={() => setMobileMenuOpen(false)}>
                  <button
                    className={cn(
                      'inline-flex h-10 w-full items-center justify-start gap-2 whitespace-nowrap rounded-md px-4 py-2 text-lg font-medium ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50',
                      isActive
                        ? 'pointer-events-none bg-primary text-primary-foreground hover:bg-primary/90'
                        : 'hover:bg-accent hover:text-accent-foreground'
                    )}
                  >
                    <Icon className="h-5 w-5" />
                    {item.name}
                  </button>
                </Link>
              )
            })}
          </nav>
        </div>
      )}
    </>
  )
}
