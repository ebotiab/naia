import { describe, expect, it } from 'vitest'

import { formatWhen } from './format'

const NOW = new Date('2026-12-09T15:00:00Z')

describe('formatWhen', () => {
  it('says how long ago in English', () => {
    expect(formatWhen('2026-12-09T14:55:00Z', 'en', NOW)).toBe('5 min ago')
    expect(formatWhen('2026-12-09T12:00:00Z', 'en', NOW)).toBe('3 hr ago')
    expect(formatWhen('2026-12-07T15:00:00Z', 'en', NOW)).toBe('2 days ago')
  })

  it('says how long ago in Spanish', () => {
    expect(formatWhen('2026-12-09T14:55:00Z', 'es', NOW)).toBe('hace 5 min')
    expect(formatWhen('2026-12-09T12:00:00Z', 'es', NOW)).toBe('hace 3 h')
    expect(formatWhen('2026-12-07T15:00:00Z', 'es', NOW)).toBe('hace 2 días')
  })

  it('says "just now" for less than a minute, and for a clock that runs ahead', () => {
    expect(formatWhen('2026-12-09T14:59:40Z', 'en', NOW)).toBe('just now')
    expect(formatWhen('2026-12-09T15:00:30Z', 'es', NOW)).toBe('ahora mismo')
  })

  it('counts hours up to two days, then days', () => {
    expect(formatWhen('2026-12-08T03:00:00Z', 'en', NOW)).toBe('36 hr ago')
    expect(formatWhen('2026-12-07T14:00:00Z', 'en', NOW)).toBe('2 days ago')
  })

  it('returns the input when it is not a date', () => {
    expect(formatWhen('not a date', 'en', NOW)).toBe('not a date')
  })
})
