import { en } from '../src/text/en.ts'
import { expect, mockApi, test } from './api.ts'
import { overview } from './overview.ts'
import { session } from './sessions.ts'

const base = { 'GET /api/overview': { json: overview([]) } }

test('the sessions tab lists each session with its project, task, status and page', async ({
  page,
}) => {
  await mockApi(page, {
    ...base,
    'GET /api/sessions': {
      json: [
        session(12, { title: 'Show the week', status: 'working' }),
        session(7, { project: 'enver', title: 'Weekly summary', status: 'finished' }),
        session(5, { title: null, status: 'unknown', session_url: null }),
      ],
    },
  })
  await page.goto('/')
  await page.getByRole('navigation').getByRole('link', { name: en.navSessions }).click()
  await expect(page).toHaveURL('/sessions')
  await expect(page.getByRole('heading', { name: en.sessionsHeading })).toBeVisible()

  const rows = page.getByRole('listitem')
  await expect(rows).toHaveCount(3)

  const first = rows.nth(0)
  await expect(first.getByRole('link', { name: 'Show the week' })).toHaveAttribute(
    'href',
    'https://github.com/ebotiab/naia-sandbox/issues/12',
  )
  await expect(first).toContainText('naia-sandbox')
  await expect(first).toContainText(en.sessionStatus.working)
  await expect(first.getByRole('link', { name: en.openSession })).toHaveAttribute(
    'href',
    'https://claude.ai/code/session_12',
  )

  const second = rows.nth(1)
  await expect(second).toContainText('enver')
  await expect(second).toContainText(en.sessionStatus.finished)

  const third = rows.nth(2)
  await expect(third.getByRole('link', { name: en.sessionTask(5) })).toBeVisible()
  await expect(third).toContainText(en.sessionStatus.unknown)
  await expect(third.getByRole('link', { name: en.openSession })).toHaveCount(0)
  await expect(third).toContainText(en.noSessionPage)
})

test('with no session launched, the screen says so', async ({ page }) => {
  await mockApi(page, { ...base, 'GET /api/sessions': { json: [] } })
  await page.goto('/sessions')
  await expect(page.getByText(en.noSessions)).toBeVisible()
})

test('when NaIA does not answer, the screen says so', async ({ page }) => {
  await mockApi(page, { ...base, 'GET /api/sessions': { status: 500, json: { detail: 'x' } } })
  await page.goto('/sessions')
  await expect(page.getByRole('alert')).toHaveText(en.unavailable)
})

test("a task launched in Codex says it is Codex's, and where to follow it", async ({ page }) => {
  await mockApi(page, {
    ...base,
    'GET /api/sessions': {
      json: [
        session(12, { title: 'Show the week', engine: 'codex', session_url: null }),
        session(7, { title: 'Weekly summary' }),
      ],
    },
  })
  await page.goto('/sessions')
  const rows = page.getByRole('listitem')
  await expect(rows.nth(0)).toContainText(en.engineName.codex)
  await expect(rows.nth(0)).toContainText(en.codexNoPage)
  await expect(rows.nth(0).getByRole('link', { name: en.openSession })).toHaveCount(0)
  await expect(rows.nth(1)).toContainText(en.engineName.claude)
  await expect(rows.nth(1).getByRole('link', { name: en.openSession })).toBeVisible()
})
