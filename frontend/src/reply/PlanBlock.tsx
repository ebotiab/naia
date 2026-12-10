import { useText } from '../text/useText.ts'
import type { Question } from './types'

/**
 * What a session intends to build, read by the owner before any code: what will exist, the
 * steps, what he will see, what was decided for him, the risks, and the technical detail folded
 * away. Like a question, a session wrote every word, so every word is shown as text.
 */
export function PlanBlock({ plan }: { plan: Question }) {
  const { text } = useText()
  const parts = [
    { name: text.planShows, says: plan.shows ? [plan.shows] : [] },
    { name: text.planDecisions, says: plan.decisions },
    { name: text.planRisks, says: plan.risks ? [plan.risks] : [] },
  ].filter((part) => part.says.length > 0)

  return (
    <div className="mt-1">
      <p className="text-lg whitespace-pre-line">{plan.text}</p>
      {plan.steps.length > 0 && (
        <ol aria-label={text.planSteps} className="mt-4 grid gap-1.5">
          {plan.steps.map((step, index) => (
            // Steps are a fixed list of one comment: their place is their identity.
            <li key={index} className="flex gap-3">
              <span
                aria-hidden="true"
                className="mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full bg-shoal text-xs font-semibold dark:bg-trench"
              >
                {index + 1}
              </span>
              <span className="min-w-0 break-words">{step}</span>
            </li>
          ))}
        </ol>
      )}
      {parts.length > 0 && (
        <dl className="mt-5 grid gap-3 border-l-2 border-shoal pl-4 dark:border-trench">
          {parts.map((part) => (
            <div key={part.name}>
              <dt className="text-sm font-medium text-tide dark:text-haze">{part.name}</dt>
              {part.says.map((line, index) => (
                <dd key={index} className="whitespace-pre-line">
                  {line}
                </dd>
              ))}
            </div>
          ))}
        </dl>
      )}
      {plan.details && (
        <details className="mt-3 text-sm">
          <summary className="font-medium text-tide hover:text-ink dark:text-haze dark:hover:text-mist">
            {text.questionMore}
          </summary>
          <p className="mt-2 whitespace-pre-line">{plan.details}</p>
        </details>
      )}
    </div>
  )
}
