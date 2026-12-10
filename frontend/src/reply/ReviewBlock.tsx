import type { Task } from '../overview/useOverview'
import { useText } from '../text/useText.ts'
import type { Question } from './types'

/**
 * A change its session and the reviewer did not settle, read by the owner before he passes it or
 * says what to do. What the reviewer wrote is read by NaIA from the pull request itself, never
 * from the session it concerns; the session adds only what it thinks. Agents wrote every word of
 * both, so every word is shown as text.
 */
export function ReviewBlock({ review, task }: { review: Question; task: Task }) {
  const { text } = useText()
  const silent = task.review === 'waiting'

  return (
    <div className="mt-1">
      <p className="text-lg whitespace-pre-line">{review.text}</p>
      <dl className="mt-5 grid gap-3 border-l-2 border-shoal pl-4 dark:border-trench">
        <div>
          <dt className="text-sm font-medium text-tide dark:text-haze">
            {text.reviewFound}
          </dt>
          <dd>
            {silent ? (
              text.reviewSilent
            ) : task.findings.length === 0 ? (
              text.reviewElsewhere
            ) : (
              <ul aria-label={text.reviewFound} className="grid list-disc gap-1 pl-5">
                {task.findings.map((finding, index) => (
                  // Findings are a fixed list read at one moment: their place is their identity.
                  <li key={index} className="break-words">
                    {finding}
                  </li>
                ))}
              </ul>
            )}
          </dd>
        </div>
        {review.why && (
          <div>
            <dt className="text-sm font-medium text-tide dark:text-haze">{text.reviewThinks}</dt>
            <dd className="whitespace-pre-line">{review.why}</dd>
          </div>
        )}
      </dl>
      {review.details && (
        <details className="mt-3 text-sm">
          <summary className="font-medium text-tide hover:text-ink dark:text-haze dark:hover:text-mist">
            {text.questionMore}
          </summary>
          <p className="mt-2 whitespace-pre-line">{review.details}</p>
        </details>
      )}
    </div>
  )
}
