import type { Overview, ProjectView, Task } from './useOverview'

/**
 * One thing in "Needs you": a task, or a project's waiting bot updates folded into one. A bot's
 * dependency updates arrive in threes and say the same thing; one card for them keeps the inbox
 * for what only the owner can decide.
 */
export type InboxItem =
  | { kind: 'task'; task: Task }
  | { kind: 'updates'; project: ProjectView; tasks: Task[] }

function isUpdate(task: Task): boolean {
  return task.automatic && task.reason === 'stuck'
}

/** What needs the owner, in the API's order (the longest wait first), bot updates folded. */
export function inbox(overview: Overview | undefined): InboxItem[] {
  const items: InboxItem[] = []
  for (const project of overview?.projects ?? []) {
    const waiting = project.tasks.filter((task) => task.state === 'needs_you')
    const updates = waiting.filter(isUpdate)
    let folded = false
    for (const task of waiting) {
      if (!isUpdate(task)) {
        items.push({ kind: 'task', task })
      } else if (!folded) {
        // The group stands where its oldest update was.
        items.push({ kind: 'updates', project, tasks: updates })
        folded = true
      }
    }
  }
  return items
}
