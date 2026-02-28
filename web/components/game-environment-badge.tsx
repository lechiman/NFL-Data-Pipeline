'use client'

import { TrendingUp, TrendingDown, CloudRain, Wind, ThermometerSun, Home } from 'lucide-react'

interface GameEnvironmentBadgeProps {
  environment?: {
    spread?: number
    over_under?: number
    implied_total?: number
    opponent_implied_total?: number
    temperature?: number
    wind_speed?: number
    is_dome?: boolean
    precipitation?: string
    weather_description?: string
  }
  compact?: boolean
}

export function GameEnvironmentBadge({ environment, compact = false }: GameEnvironmentBadgeProps) {
  if (!environment) return null

  const {
    spread,
    over_under,
    implied_total,
    opponent_implied_total,
    temperature,
    wind_speed,
    is_dome,
    precipitation,
    weather_description,
  } = environment

  // Determine if environment is "challenging" for warnings
  const isAdverseWeather =
    !is_dome &&
    ((wind_speed && wind_speed > 15) || precipitation === 'snow' || precipitation === 'rain')

  const isFavorite = spread != null && spread < 0
  const isUnderdog = spread != null && spread > 0

  if (compact) {
    return (
      <div className="flex flex-wrap gap-1 text-xs">
        {/* Vegas Lines - Compact */}
        {implied_total != null && (
          <span
            className="inline-flex items-center rounded-full bg-purple-50 px-2 py-0.5 text-purple-700 dark:bg-purple-900/20 dark:text-purple-300"
            title={`Implied Team Total: ${(implied_total || 0).toFixed(1)} points`}
          >
            O/U {(implied_total || 0).toFixed(1)}
          </span>
        )}

        {spread != null && (
          <span
            className={`inline-flex items-center gap-0.5 rounded-full px-2 py-0.5 ${
              isFavorite
                ? 'bg-green-50 text-green-700 dark:bg-green-900/20 dark:text-green-300'
                : 'bg-orange-50 text-orange-700 dark:bg-orange-900/20 dark:text-orange-300'
            }`}
            title={`Point Spread: ${spread > 0 ? '+' : ''}${(spread || 0).toFixed(1)}`}
          >
            {isFavorite ? <TrendingUp className="h-3 w-3" /> : <TrendingDown className="h-3 w-3" />}
            {spread > 0 ? '+' : ''}
            {(spread || 0).toFixed(1)}
          </span>
        )}

        {/* Weather - Compact */}
        {is_dome && (
          <span
            className="inline-flex items-center gap-0.5 rounded-full bg-gray-50 px-2 py-0.5 text-gray-600 dark:bg-gray-800 dark:text-gray-400"
            title="Indoor Stadium (Dome)"
          >
            <Home className="h-3 w-3" />
            Dome
          </span>
        )}

        {!is_dome && isAdverseWeather && (
          <span
            className="inline-flex items-center gap-0.5 rounded-full bg-red-50 px-2 py-0.5 text-red-700 dark:bg-red-900/20 dark:text-red-300"
            title={weather_description || 'Adverse Weather Conditions'}
          >
            <CloudRain className="h-3 w-3" />
            {wind_speed && wind_speed > 15 ? `${wind_speed}mph` : precipitation}
          </span>
        )}
      </div>
    )
  }

  // Full/Expanded View
  return (
    <div className="space-y-2">
      {/* Vegas Lines */}
      {(spread != null || over_under != null || implied_total != null) && (
        <div className="space-y-1 border-l-2 border-purple-500 pl-3">
          <div className="text-xs font-semibold text-purple-700 dark:text-purple-300">
            Vegas Lines
          </div>

          <div className="flex flex-wrap gap-2 text-sm">
            {spread != null && (
              <div className="flex items-center gap-1">
                {isFavorite ? (
                  <TrendingUp className="h-4 w-4 text-green-600" />
                ) : (
                  <TrendingDown className="h-4 w-4 text-orange-600" />
                )}
                <span
                  className={
                    isFavorite
                      ? 'text-green-700 dark:text-green-400'
                      : 'text-orange-700 dark:text-orange-400'
                  }
                >
                  {spread > 0 ? '+' : ''}
                  {(spread || 0).toFixed(1)} spread
                </span>
              </div>
            )}

            {implied_total != null && (
              <div className="flex items-center gap-1 text-purple-700 dark:text-purple-300">
                <span className="font-mono">{(implied_total || 0).toFixed(1)}</span>
                <span className="text-xs text-gray-500">implied pts</span>
              </div>
            )}

            {over_under != null && (
              <div className="text-xs text-gray-600 dark:text-gray-400">
                O/U: {(over_under || 0).toFixed(1)}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Weather */}
      {(temperature !== undefined || wind_speed !== undefined || is_dome || precipitation) && (
        <div className="space-y-1 border-l-2 border-blue-500 pl-3">
          <div className="text-xs font-semibold text-blue-700 dark:text-blue-300">
            Game Environment
          </div>

          {is_dome ? (
            <div className="flex items-center gap-1 text-sm text-gray-600 dark:text-gray-400">
              <Home className="h-4 w-4" />
              <span>Indoor Stadium (Dome)</span>
            </div>
          ) : (
            <div className="flex flex-wrap gap-2 text-sm">
              {temperature !== undefined && (
                <div className="flex items-center gap-1">
                  <ThermometerSun className="h-4 w-4 text-orange-500" />
                  <span>{temperature}°F</span>
                </div>
              )}

              {wind_speed !== undefined && wind_speed > 0 && (
                <div
                  className={`flex items-center gap-1 ${
                    wind_speed > 15
                      ? 'text-red-600 dark:text-red-400'
                      : 'text-gray-700 dark:text-gray-300'
                  }`}
                >
                  <Wind className="h-4 w-4" />
                  <span className="font-mono">{wind_speed} mph</span>
                  {wind_speed > 15 && <span className="ml-1 text-xs font-semibold">⚠️ High</span>}
                </div>
              )}

              {precipitation && precipitation !== 'none' && (
                <div className="flex items-center gap-1 text-blue-600 dark:text-blue-400">
                  <CloudRain className="h-4 w-4" />
                  <span className="capitalize">{precipitation}</span>
                </div>
              )}

              {weather_description && (
                <div className="mt-1 text-xs text-gray-500 dark:text-gray-400">
                  {weather_description}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
