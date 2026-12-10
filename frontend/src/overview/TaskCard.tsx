import { formatWhen } from '../lib/format'
import { useText } from '../text/useText.ts'
import { LaunchControl } from './LaunchControl'
import type { Task } from './useOverview'

/** A task on the board: its title, its project, who works on it, and when it last changed. */
export function TaskCard({ task }: { task: Task }) {
  const { text, language } = useText()
  const target = task.pull ?? task.issue
  const lit = task.state === 'needs_you'

  return (
    <li
      className={`rounded-xl border bg-white p-3 dark:bg-reef ${lit ? 'border-beacon' : 'border-shoal dark:border-trench'}`}
    >
      {target ? (
        <a
          href={target.url}
          target="_blank"
          rel="noreferrer"
          className="block text-sm font-medium hover:underline"
        >
          {task.title}
        </a>
      ) : (
        <p className="text-sm font-medium">{task.title}</p>
      )}
      <p className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-tide dark:text-haze">
        <span>{task.project}</span>
        {task.engine && (
          <span className="rounded-full bg-shoal px-1.5 py-0.5 font-medium text-ink dark:bg-trench dark:text-mist">
            {text.engines[task.engine]}
          </span>
        )}
        {task.level && (
          // How much model the task needs: in a project with a routine per level, it decides
          // which one "Launch in Claude" starts.
          <span
            aria-label={text.levelOf(text.levels[task.level])}
            className="rounded-full border border-shoal px-1.5 py-0.5 font-medium dark:border-trench"
          >
            {text.levels[task.level]}
          </span>
        )}
        <span className="ml-auto">{formatWhen(task.updated_at, language)}</span>
      </p>
      {task.parts && (
        // His own request, split into parts by a session: how far the whole of it is.
        <p className="mt-3 flex items-center gap-2 text-xs">
          <progress
            max={task.parts.total}
            value={task.parts.done}
            aria-hidden="true"
            className="h-1.5 w-12 shrink-0 overflow-hidden rounded-full [&::-moz-progress-bar]:bg-kelp [&::-webkit-progress-bar]:bg-shoal [&::-webkit-progress-value]:bg-kelp dark:[&::-webkit-progress-bar]:bg-trench"
          />
          <span className="whitespace-nowrap">
            {text.partsDone(task.parts.done, task.parts.total)}
          </span>
        </p>
      )}
      {task.review && (
        // Its change waits for an agent that did not write it, or that agent found something.
        <p className="mt-3 text-xs">
          {task.review === 'waiting' ? text.reviewWaiting : text.reviewProblems}
        </p>
      )}
      {
        // He answered its session's question a moment ago and the session was told.
        task.state === 'in_progress' && task.told?.outcome === 'delivered' && (
          <p className="mt-3 text-xs">{text.answeredGoesOn}</p>
        )
      }
      {task.issue && <LaunchControl task={task} issue={task.issue.number} />}
    </li>
  )
}
