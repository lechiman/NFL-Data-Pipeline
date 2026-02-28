import Link from "next/link"
import { Home, Search, ArrowLeft } from "lucide-react"
import { Button } from "@/components/ui/button"

export default function NotFound() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-b from-slate-50 to-slate-100">
      <div className="text-center px-4 max-w-2xl">
        {/* 404 Illustration */}
        <div className="mb-8">
          <h1 className="text-9xl font-bold text-slate-300">404</h1>
        </div>

        {/* Message */}
        <h2 className="text-3xl font-bold text-slate-900 mb-4">
          Page Not Found
        </h2>
        <p className="text-lg text-slate-600 mb-8">
          Sorry, we couldn't find the page you're looking for. 
          It might have been moved, deleted, or the URL might be incorrect.
        </p>

        {/* Actions */}
        <div className="flex flex-col sm:flex-row gap-4 justify-center mb-12">
          <Link href="/">
            <Button className="gap-2">
              <Home className="h-4 w-4" />
              Go Home
            </Button>
          </Link>
          <Link href="/browse">
            <Button variant="outline" className="gap-2">
              <Search className="h-4 w-4" />
              Browse Players
            </Button>
          </Link>
        </div>

        {/* Helpful Links */}
        <div className="border-t border-slate-200 pt-8">
          <h3 className="text-sm font-semibold text-slate-700 mb-4">
            Popular Pages
          </h3>
          <div className="flex flex-wrap justify-center gap-4 text-sm">
            <Link href="/projections" className="text-blue-600 hover:underline">
              Projections
            </Link>
            <Link href="/compare" className="text-blue-600 hover:underline">
              Compare Players
            </Link>
            <Link href="/ai-insights" className="text-blue-600 hover:underline">
              AI Insights
            </Link>
            <Link href="/guide" className="text-blue-600 hover:underline">
              How to Use Stats
            </Link>
          </div>
        </div>

        {/* Go Back */}
        <div className="mt-8">
          <button
            onClick={() => window.history.back()}
            className="inline-flex items-center gap-2 text-sm text-slate-600 hover:text-slate-900"
          >
            <ArrowLeft className="h-4 w-4" />
            Go back to previous page
          </button>
        </div>
      </div>
    </div>
  )
}

