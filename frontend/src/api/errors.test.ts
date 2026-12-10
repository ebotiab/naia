import { describe, expect, it } from 'vitest'

import { en } from '../text/en'
import { keepStatus, problem, statusOf } from './errors'

describe('keepStatus', () => {
  it('leaves a successful answer alone', async () => {
    expect(await keepStatus(Response.json({ id: 1 }))).toBeUndefined()
  })

  it('copies the status of a failed answer into its body', async () => {
    const answer = await keepStatus(Response.json({ detail: 'Taken.' }, { status: 409 }))
    expect(answer?.status).toBe(409)
    expect(await answer?.json()).toEqual({ detail: 'Taken.', status: 409 })
  })

  it('keeps an answer that is not JSON as its detail', async () => {
    const answer = await keepStatus(new Response('Bad Gateway', { status: 502 }))
    expect(await answer?.json()).toEqual({ detail: 'Bad Gateway', status: 502 })
  })
})

describe('statusOf', () => {
  it('reads the status that keepStatus copied', () => {
    expect(statusOf({ detail: 'Taken.', status: 409 })).toBe(409)
  })

  it('is undefined when the API did not answer', () => {
    expect(statusOf(new TypeError('Failed to fetch'))).toBeUndefined()
    expect(statusOf(null)).toBeUndefined()
  })
})

describe('problem', () => {
  it('uses the words given for the status', () => {
    expect(problem({ status: 409 }, en, { 409: 'That name is taken.' })).toBe('That name is taken.')
  })

  it('says the API is not responding for anything else', () => {
    expect(problem({ status: 500 }, en, { 409: 'That name is taken.' })).toBe(en.unavailable)
    expect(problem(new TypeError('Failed to fetch'), en)).toBe(en.unavailable)
  })
})
