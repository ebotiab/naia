import { LOCALES, TEXTS, type Language } from '../text/locales.ts'

const MINUTE = 60_000
const HOUR = 60 * MINUTE
const DAY = 24 * HOUR

/**
 * How long ago an ISO timestamp from the API was, in the owner's language: "5 min ago",
 * "3 hr ago", "2 days ago"; "hace 5 min", "hace 3 h", "hace 2 días". Hours up to two days, so
 * "yesterday afternoon" is not rounded to "1 day". `now` is for the tests.
 */
export function formatWhen(iso: string, language: Language, now: Date = new Date()): string {
  const then = new Date(iso).getTime()
  if (Number.isNaN(then)) return iso
  const ago = now.getTime() - then
  if (ago < MINUTE) return TEXTS[language].justNow
  const locale = LOCALES[language]
  if (ago < 2 * DAY) {
    const short = new Intl.RelativeTimeFormat(locale, { style: 'short' })
    return ago < HOUR
      ? short.format(-Math.floor(ago / MINUTE), 'minute')
      : short.format(-Math.floor(ago / HOUR), 'hour')
  }
  // The short form of days is "2 d" in Spanish: the long one reads better and is as brief.
  return new Intl.RelativeTimeFormat(locale, { style: 'long' }).format(
    -Math.floor(ago / DAY),
    'day',
  )
}
