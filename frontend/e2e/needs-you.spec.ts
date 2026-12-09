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
