import { formatWhen } from '../lib/format'
import { useText } from '../text/useText.ts'
import type { ProjectView, Task } from './useOverview'

/**
 * A project's waiting bot updates as one card: how many, what they usually need, and where they
 * are. Each one is a link under "Details".
 */
export function UpdatesCard({ project, tasks }: { project: ProjectView; tasks: Task[] }) {
  const { text, language } = useText()
  const oldest = tasks[0]

  return (
    <article className="rounded-3xl border border-shoal bg-white p-6 sm:p-8 dark:border-trench dark:bg-reef">
      <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-tide dark:text-haze">
        <span aria-hidden="true" className="size-2.5 rounded-full bg-beacon" />
        <span className="font-semibold text-ink dark:text-mist">{project.name}</span>
        {oldest && <span>{text.lastChange(formatWhen(oldest.updated_at, language))}</span>}
      </p>
      <h2 className="mt-3 text-2xl font-semibold tracking-tight text-balance">
        {text.updatesHeading(tasks.length)}
      </h2>
      <p className="mt-3 text-lg">{text.updatesWhat(tasks.length)}</p>
      <p className="mt-1 text-tide dark:text-haze">{text.updatesWhy(tasks.length)}</p>

      <div className="mt-6 flex flex-wrap items-start gap-x-6 gap-y-4">
        <a
          href={`${project.url}/pulls`}
          target="_blank"
          rel="noreferrer"
          className="rounded-full bg-ink px-5 py-2.5 font-semibold text-foam hover:bg-ink/85 dark:bg-mist dark:text-deep dark:hover:bg-mist/85"
        >
          {text.openOnGitHub}
        </a>
        <details className="min-w-0 flex-1 basis-64 text-sm">
          <summary className="py-2.5 font-medium text-tide hover:text-ink dark:text-haze dark:hover:text-mist">
            {text.details}
          </summary>
          <ul className="mt-2 grid gap-2">
            {tasks.map((task) => (
              <li key={task.id}>
                {task.pull ? (
                  <a
                    href={task.pull.url}
                    target="_blank"
                    rel="noreferrer"
                    className="underline underline-offset-4"
                  >
                    {task.title}
                  </a>
                ) : (
                  task.title
                )}
              </li>
            ))}
          </ul>
        </details>
      </div>
    </article>
  )
}
