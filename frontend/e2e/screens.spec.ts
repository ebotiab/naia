import type { components } from '../src/api/schema.d.ts'
import { en } from '../src/text/en.ts'
import { es } from '../src/text/es.ts'
import { STORAGE_KEY } from '../src/text/locales.ts'
import { expect, mockApi, test } from './api.ts'
import { overview, plan, project, question, review, task } from './overview.ts'
import { png, serveShots, type ShotSet } from './png.ts'
import { session } from './sessions.ts'
import { shot } from './shots.ts'

// A picture of every screen of the visor, for the design gate (docs/design-gate/README.md): the
// Screenshots job takes them on main and on a pull request, and the owner sees what differs.
// Each test brings a screen to a settled state with the data that shows most of it, and takes
// its picture; what the screen does is tested in its own spec.

const HEAD = 'a'.repeat(40)
const PULL = 'https://github.com/ebotiab/naia-sandbox/pull/14'
const waiting = task({
  state: 'needs_you',
  reason: 'design',
  engine: 'claude',
  pull: { number: 14, url: PULL },
  head: HEAD,
  checks: [
    { name: 'Frontend', state: 'success' },
    { name: 'Design', state: 'pending' },
  ],
})
const changes: ShotSet = {
  state: 'ready',
  screens: [
    { id: 0, name: 'home', view: 'desktop', status: 'changed' },
    { id: 1, name: 'settings', view: 'mobile', status: 'added' },
  ],
  same: 3,
}
const pictures = {
  '0-before': png(200, 120),
  '0-after': png(200, 120, [[40, 30, 20, 10]]),
  '1-after': png(100, 200),
}
const projects = [
  project('naia-sandbox', [
    waiting,
    task({
      id: 's1',
      state: 'ready',
      title: 'Add an endpoint',
      level: 'light',
      can_launch: true,
      can_launch_codex: true,
    }),
    task({ id: 's2', state: 'in_progress', title: 'Count the stops', engine: 'claude' }),
    task({
      id: 's4',
      state: 'checking',
      title: 'Add figures about messages',
      engine: 'claude',
      review: 'problems',
    }),
    task({ id: 's5', state: 'checking', title: 'Count the words', review: 'waiting' }),
    task({
      id: 's3',
      state: 'in_progress',
      title: 'Explain how the sandbox is used',
      parts: { done: 1, total: 3, first: 37 },
    }),
  ]),
  project(
    'enver',
    [
      task({
        id: 'e1',
        repo: 'ebotiab/enver',
        state: 'checking',
        title: 'Faster meals screen',
        engine: 'codex',
      }),
      task({
        id: 'e2',
        repo: 'ebotiab/enver',
        state: 'idea',
        title: 'Share a workout',
        level: 'demanding',
      }),
      task({ id: 'e3', repo: 'ebotiab/enver', state: 'done', title: 'Weekly summary' }),
    ],
    { can_ask: true },
  ),
]

test('needs you, with a visible change that waits', { tag: '@shot' }, async ({ page }) => {
  await mockApi(page, {
    'GET /api/overview': { json: overview(projects) },
    'GET /api/shots': { json: changes },
  })
  await serveShots(page, pictures)
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card).toContainText(en.shotsChanged(2))
  await expect(
    card.getByRole('button', { name: en.seeScreen('home', 'desktop') }).locator('img'),
  ).toHaveJSProperty('naturalWidth', 200)
  await shot(page, 'needs-you')
})

test('needs you, with a question a session asks', { tag: '@shot' }, async ({ page }) => {
  const asking = task({
    state: 'needs_you',
    reason: 'blocked',
    repo: 'ebotiab/enver',
    title: 'Show the week on the first screen',
    question: question(),
  })
  await mockApi(page, {
    'GET /api/overview': { json: overview([project('enver', [asking])]) },
    'GET /api/session': { json: { token: 'the-token' } },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await card.getByRole('radio', { name: /It starts on Monday/ }).check()
  await expect(card.getByRole('button', { name: en.replySend })).toBeEnabled()
  await shot(page, 'question')
})

test('needs you, with an open question', { tag: '@shot' }, async ({ page }) => {
  const asking = task({
    state: 'needs_you',
    reason: 'blocked',
    repo: 'ebotiab/enver',
    title: 'Add a button to save the plan',
    question: question({
      text: 'What should the button say?',
      why: 'It is the first thing you read on that screen.',
      options: [],
      details: null,
    }),
  })
  await mockApi(page, {
    'GET /api/overview': { json: overview([project('enver', [asking])]) },
    'GET /api/session': { json: { token: 'the-token' } },
  })
  await page.goto('/')
  await page.getByRole('article').getByRole('textbox', { name: en.replyWordsOnly }).fill('Save')
  await shot(page, 'question-open')
})

test(
  'needs you, with an answer the session did not hear of',
  { tag: '@shot' },
  async ({ page }) => {
    const unheard = task({
      state: 'needs_you',
      reason: 'unheard',
      repo: 'ebotiab/enver',
      title: 'Show the week on the first screen',
      question: question({ answered_at: '2026-12-09T14:40:00Z' }),
      told: { at: '2026-12-09T14:41:00Z', outcome: 'login' },
      session_url: 'https://claude.ai/code/session_01',
    })
    await mockApi(page, {
      'GET /api/overview': { json: overview([project('enver', [unheard])]) },
      'GET /api/session': { json: { token: 'the-token' } },
    })
    await page.goto('/')
    await expect(page.getByRole('article')).toContainText(en.told.login)
    await shot(page, 'question-unheard')
  },
)

test('needs you, with a plan a session proposes', { tag: '@shot' }, async ({ page }) => {
  const planning = task({
    state: 'needs_you',
    reason: 'blocked',
    repo: 'ebotiab/enver',
    title: 'Share a workout with a link',
    question: plan(),
  })
  await mockApi(page, {
    'GET /api/overview': { json: overview([project('enver', [planning])]) },
    'GET /api/session': { json: { token: 'the-token' } },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await card.getByRole('radio', { name: en.planChange }).check()
  await card.getByRole('textbox', { name: en.planChangeWords }).fill('Make the link expire.')
  await shot(page, 'plan')
})

test('needs you, with a plan that does not all fit', { tag: '@shot' }, async ({ page }) => {
  const planning = task({
    state: 'needs_you',
    reason: 'blocked',
    repo: 'ebotiab/enver',
    title: 'Share a workout with a link',
    question: plan({ cut: true, decisions: [], risks: null, details: null }),
  })
  await mockApi(page, {
    'GET /api/overview': { json: overview([project('enver', [planning])]) },
    'GET /api/session': { json: { token: 'the-token' } },
  })
  await page.goto('/')
  await expect(page.getByRole('article').getByRole('note')).toHaveText(en.cutNote)
  await shot(page, 'plan-cut')
})

const unsettled = task({
  state: 'needs_you',
  reason: 'blocked',
  title: 'Add figures about messages',
  pull: { number: 14, url: PULL },
  head: HEAD,
  review: 'problems',
  findings: ['Return zero for an empty message list', 'Sort by descending length'],
  question: review(),
})

test('needs you, with a review that was not settled', { tag: '@shot' }, async ({ page }) => {
  await mockApi(page, {
    'GET /api/overview': { json: overview([project('naia-sandbox', [unsettled])]) },
    'GET /api/session': { json: { token: 'the-token' } },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await card.getByRole('radio', { name: en.reviewPass }).check()
  await shot(page, 'review')
})

test('needs you, with a change nobody reviewed', { tag: '@shot' }, async ({ page }) => {
  const unread = {
    ...unsettled,
    review: 'waiting' as const,
    findings: [],
    question: review({
      text: 'The reviewer did not answer, asked twice.',
      why: null,
      details: null,
    }),
  }
  await mockApi(page, {
    'GET /api/overview': { json: overview([project('naia-sandbox', [unread])]) },
    'GET /api/session': { json: { token: 'the-token' } },
  })
  await page.goto('/')
  await expect(page.getByRole('article')).toContainText(en.reviewNoteUnread)
  await shot(page, 'review-unanswered')
})

test('needs you, with nothing waiting', { tag: '@shot' }, async ({ page }) => {
  const moving = [task({ id: 'a', state: 'checking' }), task({ id: 'b', state: 'in_progress' })]
  await mockApi(page, {
    'GET /api/overview': { json: overview([project('naia-sandbox', moving)]) },
  })
  await page.goto('/')
  await expect(page.getByText(en.movingAlone(2))).toBeVisible()
  await shot(page, 'nothing-needs-you')
})

test('the board', { tag: '@shot' }, async ({ page }) => {
  await mockApi(page, { 'GET /api/overview': { json: overview(projects) } })
  await page.goto('/board')
  await expect(page.getByRole('region', { name: en.states.idea })).toContainText('Share a workout')
  await shot(page, 'board')
})

test('the sessions NaIA launched', { tag: '@shot' }, async ({ page }) => {
  await mockApi(page, {
    'GET /api/overview': { json: overview(projects) },
    'GET /api/sessions': {
      json: [
        session(21, { title: 'Count the stops', launched_at: '2026-12-09T15:40:00Z' }),
        session(14, {
          title: 'Add an endpoint',
          status: 'finished',
          engine: 'codex',
          session_url: null,
        }),
        session(9, {
          project: 'enver',
          repo: 'ebotiab/enver',
          title: 'Faster meals screen',
          status: 'needs_you',
          launched_at: '2026-12-09T08:00:00Z',
        }),
        session(3, {
          project: 'enver',
          repo: 'ebotiab/enver',
          title: null,
          status: 'unknown',
          session_url: null,
          launched_at: '2026-12-07T10:00:00Z',
        }),
      ],
    },
  })
  await page.goto('/sessions')
  await expect(page.getByText('Count the stops')).toBeVisible()
  await shot(page, 'sessions')
})

test('the box to ask for a change', { tag: '@shot' }, async ({ page }) => {
  await mockApi(page, { 'GET /api/overview': { json: overview(projects) } })
  await page.goto('/')
  await page.getByRole('button', { name: en.ask }).click()
  const dialog = page.getByRole('dialog', { name: en.askHeading })
  await dialog
    .getByRole('textbox', { name: en.askWords })
    .fill('Show the week on the first screen.')
  await dialog.getByRole('checkbox', { name: en.askPlan }).check()
  await shot(page, 'ask')
})

test('the viewer of a change, before and after', { tag: '@shot' }, async ({ page }) => {
  await mockApi(page, {
    'GET /api/overview': { json: overview([project('naia-sandbox', [waiting])]) },
    'GET /api/shots': { json: changes },
  })
  await serveShots(page, pictures)
  await page.goto('/')
  await page
    .getByRole('article')
    .getByRole('button', { name: en.seeScreen('home', 'desktop') })
    .click()
  const viewer = page.getByRole('dialog')
  await expect(viewer.getByRole('img', { name: en.afterOf('home', 'desktop') })).toHaveJSProperty(
    'naturalWidth',
    200,
  )
  await shot(page, 'viewer')
})

test('the notice of a new version', { tag: '@shot' }, async ({ page }) => {
  const version: components['schemas']['Version'] = {
    installed: true,
    commit: 'b'.repeat(40),
    start: 'first',
    newer: [{ sha: 'c'.repeat(40), title: '✨ Show the week', at: '2026-12-09T14:00:00Z' }],
    update: null,
    auto: true,
  }
  await mockApi(page, {
    'GET /api/overview': { json: overview([]) },
    'GET /api/version': { json: version },
  })
  await page.goto('/')
  const notice = page.getByRole('region', { name: en.updateReadyAuto })
  await notice.getByText(en.updateWhat).click()
  await expect(notice.getByText('✨ Show the week')).toBeVisible()
  await shot(page, 'update-ready')
})

test('an address that is no screen', { tag: '@shot' }, async ({ page }) => {
  await mockApi(page, { 'GET /api/overview': { json: overview([]) } })
  await page.goto('/nowhere')
  await expect(page.getByRole('heading', { name: en.notFound })).toBeVisible()
  await shot(page, 'not-found')
})

// The guide is ten chapters of words, and the owner reads them in Spanish: every chapter has its
// picture in both languages, so that a changed sentence is seen before it is merged.
const guideProjects = [project('naia', [], { can_ask: true }), project('enver', [])]

for (const chapter of en.guide.chapters) {
  test(`the guide: ${chapter.id}`, { tag: '@shot' }, async ({ page }) => {
    await mockApi(page, { 'GET /api/overview': { json: overview(guideProjects) } })
    await page.goto(`/how/${chapter.id}`)
    await expect(page.getByRole('heading', { level: 1, name: chapter.lead })).toBeVisible()
    await shot(page, `guide-${chapter.id}`)
  })
}

for (const chapter of es.guide.chapters) {
  test(`the guide in Spanish: ${chapter.id}`, { tag: '@shot' }, async ({ page }) => {
    await page.addInitScript((key) => localStorage.setItem(key, 'es'), STORAGE_KEY)
    await mockApi(page, { 'GET /api/overview': { json: overview(guideProjects) } })
    await page.goto(`/how/${chapter.id}`)
    await expect(page.getByRole('heading', { level: 1, name: chapter.lead })).toBeVisible()
    await shot(page, `guide-${chapter.id}-es`)
  })
}
