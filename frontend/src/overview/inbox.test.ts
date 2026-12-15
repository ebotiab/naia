import { describe, expect, it } from 'vitest'

import { inbox } from './inbox'
import type { Overview, ProjectView, Task } from './useOverview'

function task(id: string, fields: Partial<Task> = {}): Task {
  return {
    id,
    project: 'enver',
    repo: 'ebotiab/enver',
    title: id,
    state: 'needs_you',
    reason: 'stuck',
    engine: null,
    issue: null,
    pull: { number: 1, url: 'https://github.com/ebotiab/enver/pull/1' },
    checks: [],
    updated_at: '2026-12-09T12:00:00Z',
    head: null,
    automatic: false,
    findings: [],
    can_launch: false,
    can_launch_codex: false,
    owner_first: false,
    launched: null,
    ...fields,
  }
}

function project(name: string, tasks: Task[]): ProjectView {
  return {
    name,
    repo: `ebotiab/${name}`,
    url: `https://github.com/ebotiab/${name}`,
    problem: null,
    truncated: false,
    can_ask: false,
    tasks,
  }
}

function overview(projects: ProjectView[]): Overview {
  return { projects, problem: null, projects_file: '/x', read_at: '2026-12-09T15:00:00Z' }
}

describe('inbox', () => {
  it('is empty before anything is read', () => {
    expect(inbox(undefined)).toEqual([])
  })

  it('folds a project’s waiting bot updates into one item, where the first of them was', () => {
    const tasks = [
      task('bump-1', { automatic: true }),
      task('design', { reason: 'design' }),
      task('bump-2', { automatic: true }),
      task('bump-3', { automatic: true }),
    ]
    const items = inbox(overview([project('enver', tasks)]))
    expect(items.map((item) => item.kind)).toEqual(['updates', 'task'])
    const [updates] = items
    expect(updates?.kind === 'updates' && updates.tasks.map((t) => t.id)).toEqual([
      'bump-1',
      'bump-2',
      'bump-3',
    ])
    expect(updates?.kind === 'updates' && updates.project.name).toBe('enver')
  })

  it('keeps one group per project', () => {
    const items = inbox(
      overview([
        project('enver', [task('a', { automatic: true })]),
        project('Oniel', [task('b', { automatic: true }), task('c', { automatic: true })]),
      ]),
    )
    expect(items.map((item) => item.kind)).toEqual(['updates', 'updates'])
  })

  it('leaves out what does not need the owner, and does not fold what a person opened', () => {
    const tasks = [
      task('checking', { automatic: true, state: 'checking', reason: null }),
      task('mine', { automatic: false }),
      task('blocked-bot', { automatic: true, reason: 'blocked' }),
    ]
    const items = inbox(overview([project('enver', tasks)]))
    expect(items.map((item) => (item.kind === 'task' ? item.task.id : 'updates'))).toEqual([
      'mine',
      'blocked-bot',
    ])
  })
})
