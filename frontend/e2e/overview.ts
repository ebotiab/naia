import type { components } from '../src/api/schema.d.ts'

// What the tests make /api/overview answer: built here so each test states only what it is about.

export type Overview = components['schemas']['Overview']
export type ProjectView = components['schemas']['ProjectView']
export type Task = components['schemas']['Task']

/** The moment every test's data is read at; waits are counted back from it. */
export const READ_AT = '2026-12-09T15:00:00Z'

export function task(fields: Partial<Task> & Pick<Task, 'state'>): Task {
  const repo = fields.repo ?? 'ebotiab/naia-sandbox'
  return {
    id: `${repo}#7`,
    project: repo.split('/')[1] ?? repo,
    repo,
    title: 'Make the main heading green',
    reason: null,
    engine: null,
    issue: { number: 7, url: `https://github.com/${repo}/issues/7` },
    pull: null,
    checks: [],
    updated_at: '2026-12-09T12:00:00Z',
    head: null,
    automatic: false,
    can_launch: false,
    launched: null,
    ...fields,
  }
}

export function project(
  name: string,
  tasks: Task[],
  fields: Partial<ProjectView> = {},
): ProjectView {
  const repo = `ebotiab/${name}`
  return {
    name,
    repo,
    url: `https://github.com/${repo}`,
    problem: null,
    truncated: false,
    can_ask: false,
    tasks,
    ...fields,
  }
}

export function overview(projects: ProjectView[], fields: Partial<Overview> = {}): Overview {
  return {
    projects,
    problem: null,
    projects_file: '/Users/owner/.naia/projects.toml',
    read_at: READ_AT,
    ...fields,
  }
}
