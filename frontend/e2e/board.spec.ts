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
