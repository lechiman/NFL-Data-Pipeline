import { MetadataRoute } from 'next'

export default function sitemap(): MetadataRoute.Sitemap {
  const baseUrl = process.env.NEXT_PUBLIC_SITE_URL || 'http://localhost:3000'
  
  // Static pages
  const staticPages = [
    '',
    '/browse',
    '/compare',
    '/projections',
    '/projections/models',
    '/ai-insights',
    '/watchlist',
    '/guide',
    '/login',
  ]

  const staticRoutes = staticPages.map((route) => ({
    url: `${baseUrl}${route}`,
    lastModified: new Date(),
    changeFrequency: 'daily' as const,
    priority: route === '' ? 1.0 : 0.8,
  }))

  // You can add dynamic routes here
  // For example, player pages, matchup pages, etc.
  // const playerPages = await fetchPlayers()
  // const dynamicRoutes = playerPages.map(player => ({
  //   url: `${baseUrl}/player/${player.id}`,
  //   lastModified: new Date(player.updatedAt),
  //   changeFrequency: 'weekly' as const,
  //   priority: 0.6,
  // }))

  return [...staticRoutes]
}

