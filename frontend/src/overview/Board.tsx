import { Link, useSearchParams } from 'react-router'

import { problem } from '../api/errors'
import { useText } from '../text/useText.ts'
import { Notices } from './Notices'
import { TaskCard } from './TaskCard'
import { useOverview, type State } from './useOverview'

/** The columns, in the order a task travels through them. */
const STATES: State[] = ['idea', 'ready', 'in_progress', 'checking', 'needs_you', 'done']

const pill =
  'rounded-full border border-shoal px-3 py-1 text-sm font-medium text-tide hover:text-ink aria-[current=true]:border-ink aria-[current=true]:bg-ink aria-[current=true]:text-foam dark:border-trench dark:text-haze dark:hover:text-mist dark:aria-[current=true]:border-mist dark:aria-[current=true]:bg-mist dark:aria-[current=true]:text-deep'

/**
 * Every task of every project under its state. `?project=<name>` keeps to one project, so the
 * choice survives a reload and can be bookmarked; a name that is no project shows them all.
 */
export function Board() {
  const { text } = useText()
  const overview = useOverview()
  const [search] = useSearchParams()
  if (overview.isPending) return <p className="pt-10 text-tide dark:text-haze">{text.loading}</p>
  if (overview.isError) {
    return (
      <p role="alert" className="pt-10 text-coral">
        {problem(overview.error, text)}
      </p>
    )
  }

  const projects = overview.data.projects
  const chosen = projects.find((project) => project.name === search.get('project'))
  const tasks = (chosen ? [chosen] : projects).flatMap((project) => project.tasks)

  return (
    <>
      <h1 className="pt-8 text-4xl font-semibold tracking-tight">{text.boardHeading}</h1>
      <Notices overview={overview.data} />
      {projects.length > 1 && (
        <nav aria-label={text.projects} className="mt-6 flex flex-wrap gap-2">
          <Link to="/board" aria-current={chosen ? undefined : 'true'} className={pill}>
            {text.allProjects}
          </Link>
          {projects.map((project) => (
            <Link
              key={project.repo}
              to={`/board?project=${encodeURIComponent(project.name)}`}
              aria-current={chosen === project ? 'true' : undefined}
              className={pill}
            >
              {project.name}
            </Link>
          ))}
        </nav>
      )}
      {projects.length > 0 && (
        <div className="mt-8 grid gap-x-4 gap-y-8 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          {STATES.map((state) => {
            const here = tasks.filter((task) => task.state === state)
            return (
              <section key={state} aria-labelledby={`column-${state}`}>
                <h2
                  id={`column-${state}`}
                  className="flex items-center gap-2 border-b border-shoal pb-2 font-semibold dark:border-trench"
                >
                  {state === 'needs_you' && (
                    <span aria-hidden="true" className="size-2.5 rounded-full bg-beacon" />
                  )}
                  {text.states[state]}
                  <span className="ml-auto text-sm font-normal text-tide dark:text-haze">
                    {here.length}
                  </span>
                </h2>
                {here.length === 0 ? (
                  <p className="mt-3 text-sm text-tide dark:text-haze">{text.emptyColumn}</p>
                ) : (
                  <ul className="mt-3 grid gap-2">
                    {here.map((task) => (
                      <TaskCard key={task.id} task={task} />
                    ))}
                  </ul>
                )}
              </section>
            )
          })}
        </div>
      )}
    </>
  )
}
