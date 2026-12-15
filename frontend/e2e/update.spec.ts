import type { components } from '../src/api/schema.d.ts'
import { en } from '../src/text/en.ts'
import { expect, mockApi, test, type Answers } from './api.ts'
import { overview } from './overview.ts'

// The notice that a newer NaIA is ready, on the copy that stays running on the owner's Mac. It
// brings the new version when he presses Update, or by itself within minutes when `auto` is on.

type Version = components['schemas']['Version']

const OLD = 'a'.repeat(40)
const NEW = 'c'.repeat(40)
const MIDDLE = 'b'.repeat(40)

const newer: Version['newer'] = [
  { sha: NEW, title: '✨ Show the week <b>in bold</b>', at: '2026-12-10T08:00:00Z' },
  { sha: MIDDLE, title: '🐛 Fix the board', at: '2026-12-09T18:00:00Z' },
]

function version(fields: Partial<Version> = {}): Version {
  return {
    installed: true,
    commit: OLD,
    start: 'first',
    newer: [],
    update: null,
    auto: false,
    ...fields,
  }
}

const base: Answers = {
  'GET /api/overview': { json: overview([]) },
  'GET /api/session': { json: { token: 'the-token' } },
}

test('a working copy has no notice', async ({ page }) => {
  await mockApi(page, { ...base, 'GET /api/version': { json: version({ installed: false }) } })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: en.nothingNeedsYou })).toBeVisible()
  await expect(page.getByText(en.updateReady)).toHaveCount(0)
})

test('a copy that has all of main has no notice', async ({ page }) => {
  await mockApi(page, { ...base, 'GET /api/version': { json: version() } })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: en.nothingNeedsYou })).toBeVisible()
  await expect(page.getByText(en.updateReady)).toHaveCount(0)
})

test('says a new version is ready, and what changed when asked', async ({ page }) => {
  await mockApi(page, { ...base, 'GET /api/version': { json: version({ newer }) } })
  await page.goto('/board')
  const notice = page.getByRole('region', { name: en.updateReady })
  await expect(notice.getByRole('button', { name: en.update })).toBeVisible()
  await expect(notice.getByText('🐛 Fix the board')).toBeHidden()

  await notice.getByText(en.updateWhat).click()
  await expect(notice.getByText('🐛 Fix the board')).toBeVisible()
  // A title is written by an agent: it is shown as the text it is.
  await expect(notice.getByText('✨ Show the week <b>in bold</b>')).toBeVisible()
})

test('says that a copy that keeps up by itself will update soon', async ({ page }) => {
  await mockApi(page, { ...base, 'GET /api/version': { json: version({ newer, auto: true }) } })
  await page.goto('/board')
  const notice = page.getByRole('region', { name: en.updateReadyAuto })
  await expect(notice.getByRole('button', { name: en.updateNow })).toBeVisible()
  await expect(notice.getByRole('button', { name: en.update, exact: true })).toHaveCount(0)
})

test('Update brings the newest version shown, and loads it when NaIA is back', async ({ page }) => {
  let running = OLD
  let updating = false
  const api = await mockApi(page, {
    ...base,
    'GET /api/version': () => ({
      json: version(
        running === NEW
          ? { commit: NEW, start: 'second' }
          : {
              newer,
              update: updating
                ? {
                    state: 'running',
                    to: NEW,
                    ended: null,
                    step: '',
                    output: '',
                    at: '2026-12-10T09:00:00Z',
                  }
                : null,
            },
      ),
    }),
    'POST /api/update': () => {
      updating = true
      return { status: 202, json: version({ newer }) }
    },
  })
  await page.goto('/')
  const notice = page.getByRole('region', { name: en.updateReady })
  await notice.getByRole('button', { name: en.update }).click()

  await expect(page.getByText(en.updating)).toBeVisible()
  await expect(notice.getByRole('button', { name: en.update })).toHaveCount(0)
  expect(api.sent('POST /api/update')).toEqual([{ to: NEW }])
  const sent = api.requests.find((request) => request.key === 'POST /api/update')
  expect(sent?.headers['x-naia-token']).toBe('the-token')

  // NaIA starts again on the new commit: the page loads the new visor by itself.
  const loaded = page.waitForEvent('load')
  running = NEW
  await loaded
  await expect(page.getByRole('heading', { name: en.nothingNeedsYou })).toBeVisible()
  await expect(page.getByText(en.updating)).toHaveCount(0)
  await expect(page.getByText(en.updateReady)).toHaveCount(0)
})

test('keeps saying it is updating while NaIA is away', async ({ page }) => {
  let away = false
  await mockApi(page, {
    ...base,
    'GET /api/version': () => (away ? { status: 502 } : { json: version({ newer }) }),
    'POST /api/update': () => {
      away = true
      return { status: 202, json: version({ newer }) }
    },
  })
  await page.goto('/')
  await page.getByRole('button', { name: en.update }).click()
  await expect(page.getByText(en.updating)).toBeVisible()
  // Long enough for the visor to ask again, and get no answer.
  await page.waitForResponse((response) => response.status() === 502)
  await expect(page.getByText(en.updating)).toBeVisible()
})

test('an update that did not finish says why, and can be tried again', async ({ page }) => {
  const failed: Version['update'] = {
    state: 'failed',
    to: NEW,
    ended: 'went_back',
    step: 'visor packages',
    output: 'npm error code E503',
    at: '2026-12-10T09:01:00Z',
  }
  const api = await mockApi(page, {
    ...base,
    'GET /api/version': { json: version({ newer, update: failed }) },
    'POST /api/update': { status: 202, json: version({ newer }) },
  })
  await page.goto('/')
  const alert = page.getByRole('alert').filter({ hasText: en.updateFailed })
  await expect(alert).toContainText(en.updateEnded.went_back)
  await expect(page.getByText('npm error code E503')).toBeHidden()
  await page.getByText(en.details, { exact: true }).click()
  await expect(page.getByText('npm error code E503')).toBeVisible()
  await expect(page.getByText('visor packages')).toBeVisible()

  await page.getByRole('button', { name: en.updateRetry }).click()
  expect(api.sent('POST /api/update')).toEqual([{ to: NEW }])
})

test('trying again brings the newest version, not the one that failed', async ({ page }) => {
  // A fix landed on main after the update failed: the version that failed is not the way out.
  const failed: Version['update'] = {
    state: 'failed',
    to: MIDDLE,
    ended: 'went_back',
    step: 'visor build',
    output: '',
    at: '2026-12-10T09:01:00Z',
  }
  const api = await mockApi(page, {
    ...base,
    'GET /api/version': { json: version({ newer, update: failed }) },
    'POST /api/update': { status: 202, json: version({ newer }) },
  })
  await page.goto('/')
  await page.getByRole('button', { name: en.updateRetry }).click()
  expect(api.sent('POST /api/update')).toEqual([{ to: NEW }])
})

test('loads again when NaIA comes back on the same commit', async ({ page }) => {
  // Finishing an update that was cut short: the commit does not change, and NaIA still restarts.
  let start = 'first'
  const cutShort: Version['update'] = {
    state: 'failed',
    to: OLD,
    ended: 'cut_short',
    step: '',
    output: '',
    at: '2026-12-10T09:01:00Z',
  }
  let asked = false
  const running: Version['update'] = { ...cutShort, state: 'running', ended: null }
  await mockApi(page, {
    ...base,
    'GET /api/version': () => ({
      json: version(start === 'first' ? { update: asked ? running : cutShort } : { start }),
    }),
    'POST /api/update': () => {
      asked = true
      return { status: 202, json: version({ update: running }) }
    },
  })
  await page.goto('/')
  await page.getByRole('button', { name: en.updateRetry }).click()
  await expect(page.getByText(en.updating)).toBeVisible()
  const loaded = page.waitForEvent('load')
  start = 'second'
  await loaded
  await expect(page.getByText(en.updating)).toHaveCount(0)
  await expect(page.getByRole('heading', { name: en.nothingNeedsYou })).toBeVisible()
})

test('says why NaIA did not start the update', async ({ page }) => {
  await mockApi(page, {
    ...base,
    'GET /api/version': { json: version({ newer }) },
    'POST /api/update': { status: 409, json: { detail: 'NaIA is already updating.' } },
  })
  await page.goto('/')
  await page.getByRole('button', { name: en.update }).click()
  await expect(page.getByRole('alert')).toContainText('NaIA is already updating.')
  await expect(page.getByRole('button', { name: en.update })).toBeEnabled()
})
