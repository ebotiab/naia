import type { components } from '../src/api/schema.d.ts'

// What the tests make /api/overview answer: built here so each test states only what it is about.

export type Overview = components['schemas']['Overview']
export type ProjectView = components['schemas']['ProjectView']
export type Task = components['schemas']['Task']
export type Question = components['schemas']['Question']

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
    level: null,
    issue: { number: 7, url: `https://github.com/${repo}/issues/7` },
    pull: null,
    checks: [],
    updated_at: '2026-12-09T12:00:00Z',
    head: null,
    automatic: false,
    parts: null,
    review: null,
    findings: [],
    question: null,
    can_launch: false,
    can_launch_codex: false,
    owner_first: false,
    launched: null,
    told: null,
    session_url: null,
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

/** What a session asks, in the agreed form: two options, the first recommended. */
export function question(fields: Partial<Question> = {}): Question {
  return {
    id: 41,
    kind: 'question',
    seal: 'a1b2c3d4e5f60718',
    asked_at: '2026-12-09T14:30:00Z',
    text: 'The week can start on Monday or on today. Which do you prefer?',
    why: 'It changes which days you see when you open the app.',
    options: [
      { label: 'It starts on Monday', recommended: true },
      { label: 'It starts on today', recommended: false },
    ],
    details: 'I read Week.tsx. Both are a one-line change.',
    answered_at: null,
    cut: false,
    steps: [],
    shows: null,
    decisions: [],
    risks: null,
    ...fields,
  }
}

/** What a session intends to build, in the agreed form, for the owner to approve or change. */
export function plan(fields: Partial<Question> = {}): Question {
  return question({
    kind: 'plan',
    text: 'Each workout gets a "Share" button that makes a link anyone can open without an account.',
    why: null,
    options: [],
    steps: [
      'Keep which workouts are shared',
      'Make the public page, read only',
      'Add the button, and a way to stop sharing',
    ],
    shows: 'A new button on each workout and a public page.',
    decisions: ['The link never expires; the other way was to expire it after 30 days.'],
    risks: 'Whoever has the link sees the workout until you stop sharing it.',
    details: 'Parts: API (standard), screen (standard), public page (demanding).',
    ...fields,
  })
}

/** What a session says when it and the reviewer did not settle a change, in the agreed form. */
export function review(fields: Partial<Question> = {}): Question {
  return question({
    kind: 'review',
    text: 'The reviewer still objects to one thing after three tries.',
    why: 'The list is never empty there: it is checked two lines above.',
    options: [],
    details: 'Tried a guard, then a test; it asked for both again.',
    ...fields,
  })
}
