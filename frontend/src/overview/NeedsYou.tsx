import { Link } from 'react-router'

import { problem } from '../api/errors'
import { useText } from '../text/useText.ts'
import { DecisionCard } from './DecisionCard'
import { inbox } from './inbox'
import { Notices } from './Notices'
import { UpdatesCard } from './UpdatesCard'
import { allTasks, useOverview } from './useOverview'

/**
 * The first screen: only what waits for the owner, the longest wait first. When nothing does, it
 * says so, and how much is moving without him.
 */
export function NeedsYou() {
  const { text } = useText()
  const overview = useOverview()
  if (overview.isPending) return <p className="pt-10 text-tide dark:text-haze">{text.loading}</p>
  if (overview.isError) {
    return (
      <p role="alert" className="pt-10 text-coral">
        {problem(overview.error, text)}
      </p>
    )
  }

  const tasks = allTasks(overview.data)
  const waiting = inbox(overview.data)
  // "Nothing needs you" is a promise: only made when every project was read.
  const unread =
    Boolean(overview.data.problem) || overview.data.projects.some((project) => project.problem)
  const moving = tasks.filter((task) => task.state === 'in_progress' || task.state === 'checking')

  return (
    <>
      <h1 className="max-w-3xl pt-8 text-4xl font-semibold tracking-tight text-balance text-kelp sm:text-5xl">
        {waiting.length > 0
          ? text.needsYouHeading(waiting.length)
          : unread
            ? text.couldNotCheck
            : text.nothingNeedsYou}
      </h1>
      <Notices overview={overview.data} />
      {waiting.length > 0 ? (
        <div className="mt-8 grid max-w-3xl gap-5">
          {waiting.map((item) =>
            item.kind === 'task' ? (
              <DecisionCard key={item.task.id} task={item.task} />
            ) : (
              <UpdatesCard key={item.project.repo} project={item.project} tasks={item.tasks} />
            ),
          )}
        </div>
      ) : (
        overview.data.projects.length > 0 && (
          <p className="mt-6 max-w-3xl text-lg text-tide dark:text-haze">
            {moving.length > 0 && <>{text.movingAlone(moving.length)} </>}
            <Link
              to="/board"
              className="font-medium text-ink underline underline-offset-4 dark:text-mist"
            >
              {text.seeBoard}
            </Link>
          </p>
        )
      )}
    </>
  )
}
