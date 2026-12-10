import { $api } from '../api/client'
import { detailOf } from '../api/errors'
import { formatWhen } from '../lib/format'
import type { Task } from '../overview/useOverview'
import { useOwnerToken } from '../overview/useSession'
import { useText } from '../text/useText.ts'
import type { Question } from './types'

const primary =
  'rounded-full bg-ink px-5 py-2.5 font-semibold text-foam hover:bg-ink/85 disabled:opacity-50 dark:bg-mist dark:text-deep dark:hover:bg-mist/85'

/**
 * On a question the owner answered while its task is still parked: what came of telling the
 * session, and the button that tells it again. His answer is on the task whatever happened, so
 * telling again writes nothing new: it only points the session at it.
 */
export function ToldControl({
  task,
  issue,
  question,
}: {
  task: Task
  issue: number
  question: Question
}) {
  const { text, language } = useText()
  const token = useOwnerToken()
  const tell = $api.useMutation('post', '/api/tell')
  const told = tell.data ?? task.told

  return (
    <div className="mt-4 grid gap-4">
      <div className="border-l-2 border-shoal pl-4 dark:border-trench">
        <p className="whitespace-pre-line">{question.text}</p>
        {question.answered_at && (
          <p className="mt-1 text-sm text-tide dark:text-haze">
            {text.answeredWhen(formatWhen(question.answered_at, language))}
          </p>
        )}
      </div>
      {told?.outcome === 'delivered' && tell.isSuccess ? (
        <output className="font-semibold text-kelp">{text.answeredGoesOn}</output>
      ) : (
        <>
          <p className="font-medium">{told ? text.told[told.outcome] : text.notTold}</p>
          <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
            <button
              type="button"
              disabled={!token || tell.isPending}
              onClick={() =>
                tell.mutate({
                  body: { repo: task.repo, issue },
                  params: { header: { 'x-naia-token': token } },
                })
              }
              className={primary}
            >
              {tell.isPending ? text.telling : told ? text.tellAgain : text.tell}
            </button>
            {task.session_url && (
              <a
                href={task.session_url}
                target="_blank"
                rel="noreferrer"
                className="font-medium underline underline-offset-4"
              >
                {text.openSession}
              </a>
            )}
          </div>
        </>
      )}
      {tell.isError && (
        <p role="alert" className="text-sm text-coral">
          {detailOf(tell.error) ?? text.unavailable}
        </p>
      )}
    </div>
  )
}
