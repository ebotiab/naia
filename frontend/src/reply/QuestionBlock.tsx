import { useText } from '../text/useText.ts'
import type { Question } from './types'

/**
 * What a session asks, read by the owner: the question, why it matters, and anything longer
 * folded away. A session wrote every word of it, so every word is shown as text: nothing here
 * becomes markup or a link.
 */
export function QuestionBlock({ question, asked }: { question: Question; asked: boolean }) {
  const { text } = useText()
  return (
    <div className="mt-3 border-l-2 border-shoal pl-4 dark:border-trench">
      {
        // With options, the question is the legend of the choice below: it is said once.
        asked && <p className="text-lg whitespace-pre-line">{question.text}</p>
      }
      {question.why && (
        <p className={`text-tide dark:text-haze ${asked ? 'mt-1' : ''}`}>{question.why}</p>
      )}
      {question.details && (
        <details className="mt-2 text-sm">
          <summary className="font-medium text-tide hover:text-ink dark:text-haze dark:hover:text-mist">
            {text.questionMore}
          </summary>
          <p className="mt-2 whitespace-pre-line">{question.details}</p>
        </details>
      )}
    </div>
  )
}
