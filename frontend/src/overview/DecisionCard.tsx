import { formatWhen } from '../lib/format'
import { ReplyControl } from '../reply/ReplyControl'
import { ToldControl } from '../reply/ToldControl'
import { ShotStrip } from '../shots/ShotStrip'
import { useText } from '../text/useText.ts'
import { ApproveControl } from './ApproveControl'
import type { Task } from './useOverview'

const dot = { success: 'bg-kelp', pending: 'bg-beacon', failure: 'bg-coral' }

/**
 * One thing that waits for the owner, always in the same shape: which task, what happens in one
 * sentence, why it matters in another, what it looks like if it can be seen, and one way forward. The technical detail (who works on it,
 * the checks) stays folded under "Details".
 *
 * When the task's session stopped to ask him something, the question takes the place of the two
 * sentences and the way forward is his answer (reply/).
 */
export function DecisionCard({ task }: { task: Task }) {
  const { text, language } = useText()
  // A card exists only for a task that needs the owner, and such a task always says why.
  const reason = text.reasons[task.reason ?? 'stuck']
  const target = task.pull ?? task.issue
  // A visible change waiting at the gate can be approved, and one already approved that GitHub
  // did not merge can be merged again; either way only at a known commit.
  const approvable =
    (task.reason === 'design' || task.reason === 'unmerged') && task.pull && task.head
      ? { pull: task.pull.number, head: task.head }
      : null
  const approveLabel = task.reason === 'unmerged' ? text.mergeAgain : text.approve
  // A question is answered on its issue: without one there is nowhere to write.
  const asked = task.question && task.issue ? { question: task.question, issue: task.issue } : null
  const asking = task.reason === 'blocked' ? asked : null
  const unheard = task.reason === 'unheard' ? asked : null
  // The filled button is the card's one way forward: an answer, an approval, or GitHub.
  const acts = Boolean(approvable || asking || unheard)

  return (
    <article className="rounded-3xl border border-shoal bg-white p-6 sm:p-8 dark:border-trench dark:bg-reef">
      <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-tide dark:text-haze">
        <span aria-hidden="true" className="size-2.5 rounded-full bg-beacon" />
        <span className="font-semibold text-ink dark:text-mist">{task.project}</span>
        <span>{text.lastChange(formatWhen(task.updated_at, language))}</span>
      </p>
      <h2 className="mt-3 text-2xl font-semibold tracking-tight text-balance">{task.title}</h2>
      {asking ? (
        <>
          <p className="mt-3 text-tide dark:text-haze">
            {asking.question.kind === 'plan'
              ? text.proposes
              : asking.question.kind === 'review'
                ? text.unsettled
                : text.asks}
          </p>
          <ReplyControl
            key={`${asking.question.id}:${asking.question.seal}`}
            task={task}
            issue={asking.issue.number}
            question={asking.question}
          />
        </>
      ) : (
        <>
          <p className="mt-3 text-lg">{reason.what}</p>
          <p className="mt-1 text-tide dark:text-haze">{reason.why}</p>
        </>
      )}
      {unheard && (
        <ToldControl task={task} issue={unheard.issue.number} question={unheard.question} />
      )}
      {approvable && <ShotStrip task={task} {...approvable} approveLabel={approveLabel} />}

      <div className="mt-6 flex flex-wrap items-start gap-x-6 gap-y-4">
        {approvable && <ApproveControl task={task} {...approvable} label={approveLabel} />}
        {target && (
          <a
            href={target.url}
            target="_blank"
            rel="noreferrer"
            className={
              acts
                ? 'rounded-full border border-shoal px-5 py-2.5 font-semibold hover:border-tide dark:border-trench dark:hover:border-haze'
                : 'rounded-full bg-ink px-5 py-2.5 font-semibold text-foam hover:bg-ink/85 dark:bg-mist dark:text-deep dark:hover:bg-mist/85'
            }
          >
            {text.openOnGitHub}
          </a>
        )}
        <details className="min-w-0 flex-1 basis-64 text-sm">
          <summary className="py-2.5 font-medium text-tide hover:text-ink dark:text-haze dark:hover:text-mist">
            {text.details}
          </summary>
          <dl className="mt-2 grid gap-2">
            <div className="flex gap-2">
              <dt className="text-tide dark:text-haze">{text.workedBy}</dt>
              <dd>{task.engine ? text.engines[task.engine] : text.nobody}</dd>
            </div>
            <div className="flex flex-wrap gap-x-4 gap-y-1">
              {task.issue && (
                <a
                  href={task.issue.url}
                  target="_blank"
                  rel="noreferrer"
                  className="underline underline-offset-4"
                >
                  {text.issue(task.issue.number)}
                </a>
              )}
              {task.pull && (
                <a
                  href={task.pull.url}
                  target="_blank"
                  rel="noreferrer"
                  className="underline underline-offset-4"
                >
                  {text.pull(task.pull.number)}
                </a>
              )}
            </div>
          </dl>
          <p className="mt-3 text-tide dark:text-haze">{text.checksHeading}</p>
          {task.checks.length === 0 ? (
            <p className="mt-1">{text.noChecks}</p>
          ) : (
            <ul className="mt-1 grid gap-1">
              {task.checks.map((check) => (
                <li key={check.name} className="flex items-baseline gap-2">
                  <span
                    aria-hidden="true"
                    className={`size-2 shrink-0 rounded-full ${dot[check.state]}`}
                  />
                  <span className="min-w-0 break-words">{check.name}</span>
                  <span className="ml-auto shrink-0 text-tide dark:text-haze">
                    {text.checkStates[check.state]}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </details>
      </div>
    </article>
  )
}
