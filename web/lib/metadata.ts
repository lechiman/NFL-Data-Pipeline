import { Metadata } from 'next'

export const defaultMetadata: Metadata = {
  title: {
    default: 'Sports Analytics Platform - Player Stats, Projections & AI Insights',
    template: '%s | Sports Analytics',
  },
  description:
    'Advanced sports analytics platform with ML-based projections, AI-powered insights, player comparisons, and comprehensive statistics. Make data-driven decisions with confidence.',
  keywords: [
    'sports analytics',
    'player statistics',
    'fantasy sports',
    'ML projections',
    'AI insights',
    'player comparisons',
    'fantasy football',
    'sports data',
    'player props',
    'sports betting analysis',
  ],
  authors: [{ name: 'Sports Analytics Team' }],
  creator: 'Sports Analytics Platform',
  publisher: 'Sports Analytics',
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      'max-video-preview': -1,
      'max-image-preview': 'large',
      'max-snippet': -1,
    },
  },
  openGraph: {
    type: 'website',
    locale: 'en_US',
    url: process.env.NEXT_PUBLIC_SITE_URL || 'http://localhost:3000',
    siteName: 'Sports Analytics Platform',
    title: 'Sports Analytics Platform - Player Stats, Projections & AI Insights',
    description:
      'Advanced sports analytics platform with ML-based projections, AI-powered insights, and comprehensive player statistics.',
    images: [
      {
        url: '/og-image.png',
        width: 1200,
        height: 630,
        alt: 'Sports Analytics Platform',
      },
    ],
  },
  twitter: {
    card: 'summary_large_image',
    title: 'Sports Analytics Platform',
    description: 'Advanced sports analytics with ML projections and AI insights',
    images: ['/og-image.png'],
    creator: '@sportsanalytics',
  },
  verification: {
    // Add your verification codes here
    // google: 'your-google-verification-code',
    // yandex: 'your-yandex-verification-code',
  },
}

export function generatePageMetadata({
  title,
  description,
  path = '',
  image,
}: {
  title: string
  description: string
  path?: string
  image?: string
}): Metadata {
  const baseUrl = process.env.NEXT_PUBLIC_SITE_URL || 'http://localhost:3000'
  const url = `${baseUrl}${path}`
  const ogImage = image || '/og-image.png'

  return {
    title,
    description,
    openGraph: {
      title,
      description,
      url,
      images: [
        {
          url: ogImage,
          width: 1200,
          height: 630,
          alt: title,
        },
      ],
    },
    twitter: {
      card: 'summary_large_image',
      title,
      description,
      images: [ogImage],
    },
    alternates: {
      canonical: url,
    },
  }
}

