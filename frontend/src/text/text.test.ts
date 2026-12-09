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

  it('say when a task last changed, which is what NaIA knows', () => {
    expect(en.lastChange('3 hr ago')).toBe('Last change 3 hr ago')
    expect(es.lastChange('hace 3 h')).toBe('Último cambio hace 3 h')
  })

  it('read naturally in the details and in the stalled reason', () => {
    expect([en.workedBy, en.nobody]).toEqual(['Agent', 'none'])
    expect([es.workedBy, es.nobody]).toEqual(['Agente', 'ninguno'])
    expect(es.reasons.stalled.why).toBe('Puede que la sesión se cerrara sin terminar el trabajo.')
  })

  it('speak of one automatic update as one', () => {
    expect(en.updatesWhat(1)).toBe(
      'A bot opened it to keep the project up to date, and it has not been merged.',
    )
    expect(en.updatesWhat(3)).toContain('opened them')
    expect(es.updatesWhat(1)).toBe(
      'La abrió un robot para mantener el proyecto al día, y sigue sin fusionarse.',
    )
    expect(es.updatesWhat(3)).toContain('Las abrió')
  })

  it('count what needs the owner in words', () => {
    expect(en.needsYouHeading(1)).toBe('1 thing needs you.')
    expect(en.needsYouHeading(4)).toBe('4 things need you.')
    expect(es.needsYouHeading(1)).toBe('1 cosa te necesita.')
    expect(es.needsYouHeading(4)).toBe('4 cosas te necesitan.')
  })
})
