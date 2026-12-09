import { en } from '../src/text/en.ts'
import { es } from '../src/text/es.ts'
import { expect, mockApi, test } from './api.ts'
import { overview, project, task } from './overview.ts'

const PULL = 'https://github.com/ebotiab/naia-sandbox/pull/14'
const waiting = task({
  state: 'needs_you',
  reason: 'design',
  engine: 'claude',
  pull: { number: 14, url: PULL },
  head: 'a'.repeat(40),
  checks: [
    { name: 'Frontend', state: 'success' },
    { name: 'Design', state: 'pending' },
  ],
})

test('a visible change that waits says what happens, why, and where to look', async ({ page }) => {
  await mockApi(page, {
    'GET /api/overview': { json: overview([project('naia-sandbox', [waiting])]) },
  })
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(en.needsYouHeading(1))
  const card = page.getByRole('article')
  await expect(card.getByRole('heading')).toHaveText('Make the main heading green')
  await expect(card).toContainText('naia-sandbox')
  await expect(card).toContainText(en.reasons.design.what)
  await expect(card).toContainText(en.reasons.design.why)
  const open = card.getByRole('link', { name: en.openOnGitHub })
  await expect(open).toHaveAttribute('href', PULL)
  await expect(open).toHaveAttribute('target', '_blank')
  await expect(
    page.getByRole('navigation').getByRole('link', { name: en.navNeedsYou }),
  ).toContainText('1')
})

test('the technical detail is one click away, not in front', async ({ page }) => {
  await mockApi(page, {
    'GET /api/overview': { json: overview([project('naia-sandbox', [waiting])]) },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card.getByText('Design')).toBeHidden()
  await card.getByText(en.details).click()
  await expect(card.getByText('Design')).toBeVisible()
  await expect(card.getByText(en.checkStates.pending, { exact: true })).toBeVisible()
  await expect(card.getByText(en.engines.claude)).toBeVisible()
  await expect(card.getByRole('link', { name: en.pull(14) })).toHaveAttribute('href', PULL)
})

test('a task with no pull request opens its issue', async ({ page }) => {
  const blocked = task({ state: 'needs_you', reason: 'blocked' })
  await mockApi(page, {
    'GET /api/overview': { json: overview([project('naia-sandbox', [blocked])]) },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card).toContainText(en.reasons.blocked.what)
  await expect(card.getByRole('link', { name: en.openOnGitHub })).toHaveAttribute(
    'href',
    'https://github.com/ebotiab/naia-sandbox/issues/7',
  )
})

test('with nothing waiting it says so and counts what moves by itself', async ({ page }) => {
  const moving = [
    task({ id: 'a', state: 'checking' }),
    task({ id: 'b', state: 'in_progress' }),
    task({ id: 'c', state: 'done' }),
  ]
  await mockApi(page, {
    'GET /api/overview': { json: overview([project('naia-sandbox', moving)]) },
  })
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(en.nothingNeedsYou)
  await expect(page.getByText(en.movingAlone(2))).toBeVisible()
  await page.getByRole('link', { name: en.seeBoard }).click()
  await expect(page).toHaveURL('/board')
})

test('the same card reads in Spanish', async ({ page }) => {
  await mockApi(page, {
    'GET /api/overview': { json: overview([project('naia-sandbox', [waiting])]) },
  })
  await page.goto('/')
  await page.getByRole('button', { name: 'ES', exact: true }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(es.needsYouHeading(1))
  const card = page.getByRole('article')
  await expect(card).toContainText(es.reasons.design.what)
  await expect(card).toContainText(es.reasons.design.why)
  await expect(card.getByRole('link', { name: es.openOnGitHub })).toBeVisible()
})

test('says so when NaIA does not answer', async ({ page }) => {
  await mockApi(page, { 'GET /api/overview': { status: 503, json: { detail: 'down' } } })
  await page.goto('/')
  await expect(page.getByRole('alert')).toHaveText(en.unavailable)
})

test('with no projects yet it says which file to create', async ({ page }) => {
  await mockApi(page, { 'GET /api/overview': { json: overview([]) } })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: en.noProjectsHeading })).toBeVisible()
  await expect(page.getByText('/Users/owner/.naia/projects.toml')).toBeVisible()
  await expect(page.getByText('[[project]]')).toBeVisible()
})

test('does not say nothing needs you when a project could not be checked', async ({ page }) => {
  const unread = project('enver', [], { problem: 'The GitHub CLI is not signed in.' })
  const quiet = project('naia-sandbox', [task({ state: 'done' })])
  await mockApi(page, { 'GET /api/overview': { json: overview([quiet, unread]) } })
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(en.couldNotCheck)
  await expect(page.getByRole('alert')).toContainText(en.projectProblem('enver'))
})

test('does not say nothing needs you when the list of projects is broken', async ({ page }) => {
  await mockApi(page, { 'GET /api/overview': { json: overview([], { problem: 'Not valid.' }) } })
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(en.couldNotCheck)
})

test('a project’s waiting bot updates are one card, and count as one thing', async ({ page }) => {
  const bump = (number: number) =>
    task({
      id: `ebotiab/enver!${number}`,
      repo: 'ebotiab/enver',
      state: 'needs_you',
      reason: 'stuck',
      automatic: true,
      issue: null,
      title: `Bump group ${number}`,
      pull: { number, url: `https://github.com/ebotiab/enver/pull/${number}` },
    })
  const enver = project('enver', [bump(141), bump(142), bump(143)])
  await mockApi(page, {
    'GET /api/overview': { json: overview([enver, project('naia-sandbox', [waiting])]) },
  })
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(en.needsYouHeading(2))
  await expect(page.getByRole('article')).toHaveCount(2)
  const card = page.getByRole('article').filter({ hasText: en.updatesHeading(3) })
  await expect(card).toContainText('enver')
  await expect(card.getByRole('link', { name: en.openOnGitHub })).toHaveAttribute(
    'href',
    'https://github.com/ebotiab/enver/pulls',
  )
  await card.getByText(en.details).click()
  await expect(card.getByRole('link', { name: 'Bump group 142' })).toHaveAttribute(
    'href',
    'https://github.com/ebotiab/enver/pull/142',
  )
  await expect(
    page.getByRole('navigation').getByRole('link', { name: en.navNeedsYou }),
  ).toContainText('2')
})

const SESSION = { 'GET /api/session': { json: { token: 'this-start' } } }

test('approving asks once, then sends the commit the owner saw', async ({ page }) => {
  const api = await mockApi(page, {
    ...SESSION,
    'GET /api/overview': { json: overview([project('naia-sandbox', [waiting])]) },
    'POST /api/approve': { json: { merged: 'when_checks_pass' } },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await card.getByRole('button', { name: en.approve }).click()
  await expect(card.getByText(en.approveAsk)).toBeVisible()
  await card.getByRole('button', { name: en.approveNo }).click()
  await expect(card.getByText(en.approveAsk)).toBeHidden()
  expect(api.sent('POST /api/approve')).toEqual([])

  await card.getByRole('button', { name: en.approve }).click()
  await card.getByRole('button', { name: en.approveYes }).click()
  await expect(card.getByRole('status')).toHaveText(en.approved)
  expect(api.sent('POST /api/approve')).toEqual([
    { repo: 'ebotiab/naia-sandbox', pull: 14, head: 'a'.repeat(40) },
  ])
  const sent = api.requests.find((request) => request.key === 'POST /api/approve')
  expect(sent?.headers['x-naia-token']).toBe('this-start')
})

test('an approval GitHub would not take says why and keeps the card', async ({ page }) => {
  const detail = 'This change was updated after you looked at it. Look again before approving.'
  const api = await mockApi(page, {
    ...SESSION,
    'GET /api/overview': { json: overview([project('naia-sandbox', [waiting])]) },
    'POST /api/approve': { status: 409, json: { detail } },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await card.getByRole('button', { name: en.approve }).click()
  const asked = (key: string) => api.requests.filter((request) => request.key === key).length
  await expect.poll(() => asked('GET /api/session')).toBeGreaterThan(0)
  const sessions = asked('GET /api/session')
  await card.getByRole('button', { name: en.approveYes }).click()
  await expect(card.getByRole('alert')).toHaveText(detail)
  // A refusal means the screen is out of date (or NaIA restarted): everything is read again.
  await expect.poll(() => asked('GET /api/session')).toBeGreaterThan(sessions)
  await expect(card.getByRole('button', { name: en.approve })).toBeVisible()
})

test('only a visible change that waits can be approved', async ({ page }) => {
  const stuck = task({ state: 'needs_you', reason: 'stuck', pull: { number: 3, url: PULL } })
  await mockApi(page, {
    ...SESSION,
    'GET /api/overview': { json: overview([project('naia-sandbox', [stuck])]) },
  })
  await page.goto('/')
  await expect(page.getByRole('article')).toBeVisible()
  await expect(page.getByRole('button', { name: en.approve })).toHaveCount(0)
})

test('an approved change GitHub did not merge stays, says so, and can be merged again', async ({
  page,
}) => {
  const unmerged = { ...waiting, reason: 'unmerged' as const }
  const api = await mockApi(page, {
    ...SESSION,
    'GET /api/overview': { json: overview([project('naia-sandbox', [unmerged])]) },
    'POST /api/approve': { json: { merged: 'now' } },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card).toContainText(en.reasons.unmerged.what)
  await expect(card).toContainText(en.reasons.unmerged.why)
  await expect(card.getByRole('button', { name: en.approve })).toHaveCount(0)
  await card.getByRole('button', { name: en.mergeAgain }).click()
  await card.getByRole('button', { name: en.approveYes }).click()
  await expect(card.getByRole('status')).toHaveText(en.approved)
  expect(api.sent('POST /api/approve')).toEqual([
    { repo: 'ebotiab/naia-sandbox', pull: 14, head: 'a'.repeat(40) },
  ])
})

test('what is approved is the commit on screen when the owner pressed, not a later one', async ({
  page,
}) => {
  let head = 'a'.repeat(40)
  const api = await mockApi(page, {
    ...SESSION,
    'GET /api/overview': () => ({
      json: overview([project('naia-sandbox', [{ ...waiting, head }])]),
    }),
    'POST /api/approve': { status: 409, json: { detail: 'Updated.' } },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await card.getByRole('button', { name: en.approve }).click()
  // A push lands and the screen refreshes while the question is still open.
  head = 'b'.repeat(40)
  const refreshed = page.waitForResponse((response) => response.url().includes('refresh=true'))
  await page.getByRole('button', { name: en.refresh }).click()
  await refreshed
  await card.getByRole('button', { name: en.approveYes }).click()
  await expect.poll(() => api.sent('POST /api/approve')).toHaveLength(1)
  expect(api.sent('POST /api/approve')).toEqual([
    { repo: 'ebotiab/naia-sandbox', pull: 14, head: 'a'.repeat(40) },
  ])
})
