import { describe, expect, it } from 'vitest'

import { en } from './en'
import { es } from './es'

/** The keys of a dictionary, nested ones as "reasons.design.what". */
function keys(value: object, prefix = ''): string[] {
  return Object.entries(value).flatMap(([key, inner]) =>
    typeof inner === 'object' && inner !== null
      ? keys(inner, `${prefix}${key}.`)
      : [`${prefix}${key}`],
  )
}

describe('the two languages', () => {
  it('say the same things', () => {
    expect(keys(es).toSorted()).toEqual(keys(en).toSorted())
  })

  it('count what needs the owner in words', () => {
    expect(en.needsYouHeading(1)).toBe('1 thing needs you.')
    expect(en.needsYouHeading(4)).toBe('4 things need you.')
    expect(es.needsYouHeading(1)).toBe('1 cosa te necesita.')
    expect(es.needsYouHeading(4)).toBe('4 cosas te necesitan.')
  })
})
