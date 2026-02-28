import { type ClassValue, clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'
import { format, toZonedTime } from 'date-fns-tz'
import { parseISO } from 'date-fns'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

/**
 * Eastern Time Zone identifier
 */
export const EASTERN_TIMEZONE = 'America/New_York'

/**
 * Format a date/datetime string in Eastern Time
 * @param dateString - ISO date string or Date object
 * @param formatString - date-fns format string (default: 'MMM d, yyyy h:mm a')
 * @returns Formatted date string in Eastern Time
 */
export function formatInEasternTime(
  dateString: string | Date,
  formatString: string = 'MMM d, yyyy h:mm a'
): string {
  try {
    const date = typeof dateString === 'string' ? parseISO(dateString) : dateString
    const zonedDate = toZonedTime(date, EASTERN_TIMEZONE)
    return format(zonedDate, formatString, { timeZone: EASTERN_TIMEZONE })
  } catch (error) {
    console.error('Error formatting date:', error)
    return 'Invalid date'
  }
}

/**
 * Format a game kickoff time in Eastern Time
 * Displays as: "Mon, Nov 18, 1:15 AM ET"
 */
export function formatGameTime(dateString: string): string {
  return formatInEasternTime(dateString, 'EEE, MMM d, h:mm a') + ' ET'
}

/**
 * Format a game kickoff time (short version)
 * Displays as: "Mon 1:15 AM ET"
 */
export function formatGameTimeShort(dateString: string): string {
  return formatInEasternTime(dateString, 'EEE h:mm a') + ' ET'
}

/**
 * Format a date only (no time)
 * Displays as: "November 18, 2025"
 */
export function formatDateOnly(dateString: string): string {
  return formatInEasternTime(dateString, 'MMMM d, yyyy')
}
