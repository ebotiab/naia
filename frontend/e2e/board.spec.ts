import { en } from '../src/text/en.ts'
import { expect, mockApi, test } from './api.ts'
import { overview, project, task } from './overview.ts'

const sandbox = project('naia-sandbox', [
  task({ id: 's1', state: 'ready', title: 'Add an endpoint' }),
  task({
    id: 's2',
    state: 'needs_you',
    reason: 'design',
    title: 'Make the heading green',
    engine: 'claude',
  }),
])
const enver = project('enver', [
  task({
    id: 'e1',
    repo: 'ebotiab/enver',
    state: 'checking',
    title: 'Faster meals screen',
    engine: 'codex',
  }),
  task({ id: 'e2', repo: 'ebotiab/enver', state: 'idea', title: 'Share a workout' }),
])

test('every task sits under its state', async ({ page }) => {
  await mockApi(page, { 'GET /api/overview': { json: overview([sandbox, enver]) } })
  await page.goto('/board')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(en.boardHeading)
  const column = (state: keyof typeof en.states) =>
    page.getByRole('region', { name: en.states[state] })
  await expect(column('ready')).toContainText('Add an endpoint')
  await expect(column('needs_you')).toContainText('Make the heading green')
  await expect(column('checking')).toContainText('Faster meals screen')
  await expect(column('checking')).toContainText(en.engines.codex)
  await expect(column('idea')).toContainText('Share a workout')
  await expect(column('done')).toContainText(en.emptyColumn)
  await expect(column('in_progress')).toContainText(en.emptyColumn)
  await expect(page.getByRole('link', { name: 'Add an endpoint' })).toHaveAttribute(
    'href',
    'https://github.com/ebotiab/naia-sandbox/issues/7',
  )
})

test('choosing a project shows only its tasks, and the address remembers it', async ({ page }) => {
  await mockApi(page, { 'GET /api/overview': { json: overview([sandbox, enver]) } })
  await page.goto('/board')
  const projects = page.getByRole('navigation', { name: en.projects })
  await projects.getByRole('link', { name: 'enver' }).click()
  await expect(page).toHaveURL('/board?project=enver')
  await expect(page.getByText('Faster meals screen')).toBeVisible()
  await expect(page.getByText('Add an endpoint')).toBeHidden()
  await page.reload()
  await expect(page.getByText('Faster meals screen')).toBeVisible()
  await expect(page.getByText('Add an endpoint')).toBeHidden()
  await projects.getByRole('link', { name: en.allProjects }).click()
  await expect(page.getByText('Add an endpoint')).toBeVisible()
})

test('a project that cannot be read says why and the others still show', async ({ page }) => {
  const broken = project('enver', [], {
    problem: 'The GitHub CLI is not signed in. Run `gh auth login` in a terminal.',
  })
  await mockApi(page, { 'GET /api/overview': { json: overview([sandbox, broken]) } })
  await page.goto('/board')
  const alert = page.getByRole('alert')
  await expect(alert).toContainText(en.projectProblem('enver'))
  await expect(alert).toContainText('The GitHub CLI is not signed in.')
  await expect(page.getByText('Add an endpoint')).toBeVisible()
})

test('a project with more tasks than NaIA reads says the list is incomplete', async ({ page }) => {
  const big = project('enver', enver.tasks, { truncated: true })
  await mockApi(page, { 'GET /api/overview': { json: overview([big]) } })
  await page.goto('/board')
  await expect(page.getByText(en.truncated('enver'))).toBeVisible()
})

test('a list of projects that cannot be used says so with the file to fix', async ({ page }) => {
  const problem = 'In /Users/owner/.naia/projects.toml, project number 1 is not right at `repo`.'
  await mockApi(page, { 'GET /api/overview': { json: overview([], { problem }) } })
  await page.goto('/board')
  const alert = page.getByRole('alert')
  await expect(alert).toContainText(en.projectsFileProblem)
  await expect(alert).toContainText(problem)
  await expect(page.getByRole('heading', { name: en.noProjectsHeading })).toBeHidden()
})

test('an unknown project in the address shows every project', async ({ page }) => {
  await mockApi(page, { 'GET /api/overview': { json: overview([sandbox, enver]) } })
  await page.goto('/board?project=gone')
  await expect(page.getByText('Add an endpoint')).toBeVisible()
  await expect(page.getByText('Faster meals screen')).toBeVisible()
})

const SESSION = { 'GET /api/session': { json: { token: 'this-start' } } }
const SESSION_URL = 'https://claude.ai/code/session_01'
/** The visor words a launch by the real clock: "2 min ago". */
const twoMinutesAgo = () => new Date(Date.now() - 2 * 60_000 - 5_000).toISOString()

test('a task that waits to be started is launched in Claude with one press', async ({ page }) => {
  const ready = task({ id: 'r', state: 'ready', title: 'Document the thing', can_launch: true })
  const launched = {
    at: twoMinutesAgo(),
    session_url: SESSION_URL,
    outcome: 'done' as const,
    engine: 'claude' as const,
  }
  let after = false
  const api = await mockApi(page, {
    ...SESSION,
    'GET /api/overview': () => ({
      json: overview([
        project('naia-sandbox', [after ? { ...ready, can_launch: false, launched } : ready]),
      ]),
    }),
    'POST /api/launch': () => {
      after = true
      return { json: launched }
    },
  })
  await page.goto('/board')
  const card = page.getByRole('listitem').filter({ hasText: 'Document the thing' })
  await card.getByRole('button', { name: en.launch }).click()
  await expect(card).toContainText(en.launchedWhen('2 min ago'))
  await expect(card.getByRole('link', { name: en.openSession })).toHaveAttribute(
    'href',
    SESSION_URL,
  )
  await expect(card.getByRole('button', { name: en.launch })).toHaveCount(0)
  expect(api.sent('POST /api/launch')).toEqual([{ repo: 'ebotiab/naia-sandbox', issue: 7 }])
  const sent = api.requests.find((request) => request.key === 'POST /api/launch')
  expect(sent?.headers['x-naia-token']).toBe('this-start')
})

test('a launch Claude did not take says why, and a project with no routine has no button', async ({
  page,
}) => {
  const detail = 'Claude did not accept the launch (HTTP 401).'
  const ready = task({ id: 'r', state: 'ready', title: 'Document the thing', can_launch: true })
  const plain = task({ id: 'p', repo: 'ebotiab/enver', state: 'ready', title: 'No routine here' })
  await mockApi(page, {
    ...SESSION,
    'GET /api/overview': {
      json: overview([project('naia-sandbox', [ready]), project('enver', [plain])]),
    },
    'POST /api/launch': { status: 502, json: { detail } },
  })
  await page.goto('/board')
  const card = page.getByRole('listitem').filter({ hasText: 'Document the thing' })
  await card.getByRole('button', { name: en.launch }).click()
  await expect(card.getByRole('alert')).toHaveText(detail)
  const other = page.getByRole('listitem').filter({ hasText: 'No routine here' })
  await expect(other.getByRole('button', { name: en.launch })).toHaveCount(0)
})

test('a launch NaIA lost track of says so instead of offering another', async ({ page }) => {
  const lost = task({
    id: 'r',
    state: 'ready',
    title: 'Document the thing',
    launched: { at: twoMinutesAgo(), session_url: null, outcome: 'unknown', engine: 'claude' },
  })
  await mockApi(page, {
    ...SESSION,
    'GET /api/overview': { json: overview([project('naia-sandbox', [lost])]) },
  })
  await page.goto('/board')
  const card = page.getByRole('listitem').filter({ hasText: 'Document the thing' })
  await expect(card).toContainText(en.launchUnknown)
  await expect(card.getByRole('button', { name: en.launch })).toHaveCount(0)
})

test('a card says how much model its task needs, when its issue says so', async ({ page }) => {
  await mockApi(page, {
    'GET /api/overview': {
      json: overview([
        project('naia-sandbox', [
          task({ id: 'a', state: 'ready', title: 'Fix a label', level: 'light' }),
          task({ id: 'b', state: 'ready', title: 'Share a workout', level: 'demanding' }),
          task({ id: 'c', state: 'ready', title: 'No level given' }),
        ]),
      ]),
    },
  })
  await page.goto('/board')
  const column = page.getByRole('region', { name: en.states.ready })
  const cards = column.getByRole('listitem')
  await expect(
    cards.filter({ hasText: 'Fix a label' }).getByLabel(en.levelOf(en.levels.light)),
  ).toHaveText(en.levels.light)
  await expect(
    cards.filter({ hasText: 'Share a workout' }).getByLabel(en.levelOf(en.levels.demanding)),
  ).toHaveText(en.levels.demanding)
  // No level: no mark of any level on the card.
  await expect(
    cards.filter({ hasText: 'No level given' }).getByLabel(en.levelOf(''), { exact: false }),
  ).toHaveCount(0)
})

test('a request split into parts stands in progress and says how far it is', async ({ page }) => {
  await mockApi(page, {
    'GET /api/overview': {
      json: overview([
        project('naia-sandbox', [
          task({
            id: 'r',
            state: 'in_progress',
            title: 'Explain how the sandbox is used',
            parts: { done: 1, total: 3, first: 37 },
          }),
          task({ id: 'p', state: 'in_progress', title: 'A task with no parts' }),
        ]),
      ]),
    },
  })
  await page.goto('/board')
  const cards = page.getByRole('region', { name: en.states.in_progress }).getByRole('listitem')
  await expect(cards.filter({ hasText: 'Explain how the sandbox is used' })).toContainText(
    en.partsDone(1, 3),
  )
  await expect(cards.filter({ hasText: 'A task with no parts' })).not.toContainText(
    en.partsDone(0, 0).split(':')[0] ?? '',
  )
})

test('a task says where the review of its change stands', async ({ page }) => {
  const pull = { number: 14, url: 'https://github.com/ebotiab/naia-sandbox/pull/14' }
  await mockApi(page, {
    'GET /api/overview': {
      json: overview([
        project('naia-sandbox', [
          task({ id: 'w', state: 'checking', title: 'Waits for it', pull, review: 'waiting' }),
          task({ id: 'p', state: 'checking', title: 'Has problems', pull, review: 'problems' }),
          task({ id: 'n', state: 'checking', title: 'Passed it', pull }),
        ]),
      ]),
    },
  })
  await page.goto('/board')
  const cards = page.getByRole('region', { name: en.states.checking }).getByRole('listitem')
  await expect(cards.filter({ hasText: 'Waits for it' })).toContainText(en.reviewWaiting)
  await expect(cards.filter({ hasText: 'Has problems' })).toContainText(en.reviewProblems)
  await expect(cards.filter({ hasText: 'Passed it' })).not.toContainText(en.reviewWaiting)
  await expect(cards.filter({ hasText: 'Passed it' })).not.toContainText(en.reviewProblems)
})

test('a light task of a project set up for Codex can be launched in Codex', async ({ page }) => {
  const ready = task({
    id: 'r',
    state: 'ready',
    title: 'Document the thing',
    level: 'light',
    can_launch: true,
    can_launch_codex: true,
  })
  const plain = task({
    id: 'p',
    repo: 'ebotiab/enver',
    state: 'ready',
    title: 'No Codex here',
    level: 'light',
    can_launch: true,
  })
  const launched = {
    at: twoMinutesAgo(),
    session_url: null,
    outcome: 'done' as const,
    engine: 'codex' as const,
  }
  let after = false
  const api = await mockApi(page, {
    ...SESSION,
    'GET /api/overview': () => ({
      json: overview([
        project('naia-sandbox', [
          after ? { ...ready, can_launch: false, can_launch_codex: false, launched } : ready,
        ]),
        project('enver', [plain]),
      ]),
    }),
    'POST /api/launch-codex': () => {
      after = true
      return { json: launched }
    },
  })
  await page.goto('/board')
  const other = page.getByRole('listitem').filter({ hasText: 'No Codex here' })
  await expect(other.getByRole('button', { name: en.launch })).toBeVisible()
  await expect(other.getByRole('button', { name: en.launchCodex })).toHaveCount(0)

  const card = page.getByRole('listitem').filter({ hasText: 'Document the thing' })
  await card.getByRole('button', { name: en.launchCodex }).click()
  await expect(card).toContainText(en.launchedCodexWhen('2 min ago'))
  await expect(card.getByRole('button')).toHaveCount(0)
  expect(api.sent('POST /api/launch-codex')).toEqual([{ repo: 'ebotiab/naia-sandbox', issue: 7 }])
  expect(api.sent('POST /api/launch')).toEqual([])
})

test('a Codex launch NaIA lost track of points to Codex, and a refusal says why', async ({
  page,
}) => {
  const detail = "NaIA's copy of Codex is not signed in: sign it in as docs/launch/README.md says."
  const lost = task({
    id: 'l',
    state: 'ready',
    title: 'Lost track',
    launched: { at: twoMinutesAgo(), session_url: null, outcome: 'unknown', engine: 'codex' },
  })
  const ready = task({ id: 'r', state: 'ready', title: 'Refused here', can_launch_codex: true })
  await mockApi(page, {
    ...SESSION,
    'GET /api/overview': { json: overview([project('naia-sandbox', [lost, ready])]) },
    'POST /api/launch-codex': { status: 409, json: { detail } },
  })
  await page.goto('/board')
  const card = page.getByRole('listitem').filter({ hasText: 'Lost track' })
  await expect(card).toContainText(en.launchCodexUnknown)
  await expect(card.getByRole('button')).toHaveCount(0)
  const refused = page.getByRole('listitem').filter({ hasText: 'Refused here' })
  await refused.getByRole('button', { name: en.launchCodex }).click()
  await expect(refused.getByRole('alert')).toHaveText(detail)
})
