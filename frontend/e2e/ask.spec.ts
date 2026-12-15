import { en } from '../src/text/en.ts'
import { expect, mockApi, test, type Answers } from './api.ts'
import { overview, project } from './overview.ts'

// The owner asks for a change in his own words: NaIA makes a task of it and starts a session.

const WORDS = 'Show the week on the first screen.\nI want to see what is planned.'
const SESSION = 'https://claude.ai/code/session_01'

const projects = overview([
  project('enver', [], { can_ask: true }),
  project('Oniel', []),
  project('naia', [], { can_ask: true }),
])
const asked = {
  issue: { number: 31, url: 'https://github.com/ebotiab/naia/issues/31' },
  launched: { at: '2026-12-10T10:00:00Z', session_url: SESSION, outcome: 'done', engine: 'claude' },
  problem: null,
}
const base: Answers = {
  'GET /api/overview': { json: projects },
  'GET /api/session': { json: { token: 'the-token' } },
}

test('sends his words for the project he chose, and says where the task is', async ({ page }) => {
  const api = await mockApi(page, { ...base, 'POST /api/ask': { json: asked } })
  await page.goto('/')
  await page.getByRole('button', { name: en.ask }).click()
  const dialog = page.getByRole('dialog', { name: en.askHeading })

  // Only the projects that can start a session are offered.
  await expect(dialog.getByRole('radio')).toHaveCount(2)
  await expect(dialog.getByRole('radio', { name: 'Oniel' })).toHaveCount(0)
  await dialog.getByRole('radio', { name: 'naia' }).check()
  await dialog.getByRole('textbox', { name: en.askWords }).fill(WORDS)
  await dialog.getByRole('button', { name: en.askSend }).click()

  await expect(dialog.getByText(en.askSent(31))).toBeVisible()
  await expect(dialog.getByRole('link', { name: en.openSession })).toHaveAttribute('href', SESSION)
  expect(api.sent('POST /api/ask')).toEqual([{ repo: 'ebotiab/naia', text: WORDS, plan: false }])
  const sent = api.requests.find((request) => request.key === 'POST /api/ask')
  expect(sent?.headers['x-naia-token']).toBe('the-token')

  // Asking for something else starts from an empty box, on the same project.
  await dialog.getByRole('button', { name: en.askAnother }).click()
  await expect(dialog.getByRole('textbox', { name: en.askWords })).toHaveValue('')
  await expect(dialog.getByRole('radio', { name: 'naia' })).toBeChecked()
})

test('nothing can be sent without words', async ({ page }) => {
  await mockApi(page, base)
  await page.goto('/')
  await page.getByRole('button', { name: en.ask }).click()
  const dialog = page.getByRole('dialog', { name: en.askHeading })
  const send = dialog.getByRole('button', { name: en.askSend })
  await expect(send).toBeDisabled()
  await dialog.getByRole('textbox', { name: en.askWords }).fill('   ')
  await expect(send).toBeDisabled()
  await dialog.getByRole('textbox', { name: en.askWords }).fill('Something')
  await expect(send).toBeEnabled()
})

test('what he wrote is still there after closing by accident', async ({ page }) => {
  await mockApi(page, base)
  await page.goto('/')
  await page.getByRole('button', { name: en.ask }).click()
  const dialog = page.getByRole('dialog', { name: en.askHeading })
  await dialog.getByRole('textbox', { name: en.askWords }).fill(WORDS)
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()

  await page.getByRole('button', { name: en.ask }).click()
  await expect(dialog.getByRole('textbox', { name: en.askWords })).toHaveValue(WORDS)
  await dialog.getByRole('button', { name: en.close }).click()
  await expect(dialog).toBeHidden()
})

test('when the session does not start, says the task is on the board and why', async ({ page }) => {
  const problem = 'Claude did not accept the launch (HTTP 401).'
  await mockApi(page, {
    ...base,
    'POST /api/ask': { json: { ...asked, launched: null, problem } },
  })
  await page.goto('/')
  await page.getByRole('button', { name: en.ask }).click()
  const dialog = page.getByRole('dialog', { name: en.askHeading })
  await dialog.getByRole('textbox', { name: en.askWords }).fill(WORDS)
  await dialog.getByRole('button', { name: en.askSend }).click()
  const alert = dialog.getByRole('alert')
  await expect(alert).toContainText(en.askNotStarted(31))
  await expect(alert).toContainText(problem)
  await expect(alert).toContainText(en.askLaunchLater)
  await expect(dialog.getByText(en.askSent(31))).toHaveCount(0)
})

test('a request NaIA did not take keeps his words and says why', async ({ page }) => {
  const detail = 'You sent this a moment ago. Look at the board before sending it again.'
  await mockApi(page, { ...base, 'POST /api/ask': { status: 409, json: { detail } } })
  await page.goto('/')
  await page.getByRole('button', { name: en.ask }).click()
  const dialog = page.getByRole('dialog', { name: en.askHeading })
  await dialog.getByRole('textbox', { name: en.askWords }).fill(WORDS)
  await dialog.getByRole('button', { name: en.askSend }).click()
  await expect(dialog.getByRole('alert')).toContainText(detail)
  await expect(dialog.getByRole('textbox', { name: en.askWords })).toHaveValue(WORDS)
})

test('closing the box while it sends does not lose what came of it', async ({ page }) => {
  await mockApi(page, base)
  // GitHub and Claude take a moment: the answer is held until the test lets it go.
  let answer = () => {}
  const held = new Promise<void>((resolve) => (answer = resolve))
  await page.route(
    (url) => url.pathname === '/api/ask',
    async (route) => {
      await held
      await route.fulfill({ json: asked })
    },
  )
  await page.goto('/')
  await page.getByRole('button', { name: en.ask }).click()
  const dialog = page.getByRole('dialog', { name: en.askHeading })
  const box = dialog.getByRole('textbox', { name: en.askWords })
  await box.fill(WORDS)
  await dialog.getByRole('button', { name: en.askSend }).click()

  // While it sends, the words cannot be changed and cannot be sent twice.
  await expect(dialog.getByRole('button', { name: en.askSending })).toBeDisabled()
  await expect(box).not.toBeEditable()
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()
  answer()

  await page.getByRole('button', { name: en.ask }).click()
  await expect(dialog.getByText(en.askSent(31))).toBeVisible()
})

test('the keyboard sends it too', async ({ page }) => {
  const api = await mockApi(page, { ...base, 'POST /api/ask': { json: asked } })
  await page.goto('/')
  await page.getByRole('button', { name: en.ask }).click()
  const dialog = page.getByRole('dialog', { name: en.askHeading })
  await dialog.getByRole('textbox', { name: en.askWords }).fill(WORDS)
  await page.keyboard.press('Control+Enter')
  await expect(dialog.getByText(en.askSent(31))).toBeVisible()
  expect(api.sent('POST /api/ask')).toHaveLength(1)
})

test('remembers the project he asked for last', async ({ page }) => {
  await mockApi(page, { ...base, 'POST /api/ask': { json: asked } })
  await page.goto('/')
  await page.getByRole('button', { name: en.ask }).click()
  const dialog = page.getByRole('dialog', { name: en.askHeading })
  await expect(dialog.getByRole('radio', { name: 'enver' })).toBeChecked()
  await dialog.getByRole('radio', { name: 'naia' }).check()
  await dialog.getByRole('textbox', { name: en.askWords }).fill(WORDS)
  await dialog.getByRole('button', { name: en.askSend }).click()
  await expect(dialog.getByText(en.askSent(31))).toBeVisible()

  await page.reload()
  await page.getByRole('button', { name: en.ask }).click()
  await expect(dialog.getByRole('radio', { name: 'naia' })).toBeChecked()
})

test('with no project that can start sessions, says what is missing', async ({ page }) => {
  await mockApi(page, { ...base, 'GET /api/overview': { json: overview([project('Oniel', [])]) } })
  await page.goto('/')
  await page.getByRole('button', { name: en.ask }).click()
  const dialog = page.getByRole('dialog', { name: en.askHeading })
  await expect(dialog.getByText(en.askNoProject)).toBeVisible()
  await expect(dialog.getByRole('button', { name: en.askSend })).toHaveCount(0)
})

test('he can ask to see the plan before any code', async ({ page }) => {
  const api = await mockApi(page, { ...base, 'POST /api/ask': { json: asked } })
  await page.goto('/')
  await page.getByRole('button', { name: en.ask }).click()
  const dialog = page.getByRole('dialog', { name: en.askHeading })
  const box = dialog.getByRole('checkbox', { name: en.askPlan })
  await expect(box).not.toBeChecked()
  await box.check()
  await dialog.getByRole('textbox', { name: en.askWords }).fill(WORDS)
  await dialog.getByRole('button', { name: en.askSend }).click()
  await expect(dialog.getByRole('status')).toBeVisible()
  expect(api.sent('POST /api/ask')).toEqual([expect.objectContaining({ text: WORDS, plan: true })])
  // The next request starts without it: it is asked for each time.
  await dialog.getByRole('button', { name: en.askAnother }).click()
  await expect(dialog.getByRole('checkbox', { name: en.askPlan })).not.toBeChecked()
})

test('closing the box by accident keeps that he asked for the plan first', async ({ page }) => {
  await mockApi(page, base)
  await page.goto('/')
  await page.getByRole('button', { name: en.ask }).click()
  const dialog = page.getByRole('dialog', { name: en.askHeading })
  await dialog.getByRole('textbox', { name: en.askWords }).fill(WORDS)
  await dialog.getByRole('checkbox', { name: en.askPlan }).check()
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()
  await page.getByRole('button', { name: en.ask }).click()
  // His words came back with the box: so does what he asked about them.
  await expect(dialog.getByRole('textbox', { name: en.askWords })).toHaveValue(WORDS)
  await expect(dialog.getByRole('checkbox', { name: en.askPlan })).toBeChecked()
})
