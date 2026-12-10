import { useId, useState } from 'react'

import { $api } from '../api/client'
import { detailOf } from '../api/errors'
import type { Task } from '../overview/useOverview'
import { useOwnerToken } from '../overview/useSession'
import { useText } from '../text/useText.ts'
import { PlanBlock } from './PlanBlock'
import { QuestionBlock } from './QuestionBlock'
import { ReviewBlock } from './ReviewBlock'
import type { Question } from './types'

const primary =
  'rounded-full bg-ink px-5 py-2.5 font-semibold text-foam hover:bg-ink/85 disabled:opacity-50 dark:bg-mist dark:text-deep dark:hover:bg-mist/85'
const field =
  'w-full rounded-2xl border border-shoal bg-white px-4 py-3 placeholder:text-tide focus:border-ink focus:outline-none dark:border-trench dark:bg-deep dark:placeholder:text-haze dark:focus:border-mist'

/**
 * The owner's answer to a session's question: one of its options, his own words, or both. To a
 * plan the two choices are NaIA's own, approve or change, and one of them must be made: his words
 * alone would not say which. A review that was not settled is answered the same way: he merges
 * the change as it is, at the commit this card shows, or says what to do.
 * Choosing an option sends nothing; one press of "Send answer" does. What is sent names the
 * question this card shows, with the seal of its wording: if the session asked again or reworded
 * it since, NaIA refuses and says so. The card that shows another question, or another wording,
 * is another control (its `key`), so a choice never carries over to words he did not read.
 */
export function ReplyControl({
  task,
  issue,
  question,
}: {
  task: Task
  issue: number
  question: Question
}) {
  const { text } = useText()
  const token = useOwnerToken()
  const reply = $api.useMutation('post', '/api/reply')
  const [chosen, setChosen] = useState<string | null>(null)
  const [words, setWords] = useState('')
  const name = useId()
  const box = useId()
  const plan = question.kind === 'plan'
  const review = question.kind === 'review'
  // A plan and a review are decided, not answered: approve (or pass), or change.
  const decides = plan || review
  const closed = question.options.length > 0
  // The two choices, as `chosen` holds them: they are no option of the session's. A review
  // whose change is gone, or stands on no known commit, cannot be passed.
  const choices = review
    ? [
        { value: 'approve', label: text.reviewPass, off: !task.pull || !task.head },
        { value: 'change', label: text.reviewChange, off: false },
      ]
    : [
        { value: 'approve', label: text.planApprove, off: false },
        { value: 'change', label: text.planChange, off: false },
      ]

  if (reply.isSuccess) {
    const outcome = reply.data.told.outcome
    return (
      <output className="mt-5 block font-semibold">
        {review && reply.variables.body.approve ? (
          <span className="text-kelp">{text.reviewPassed}</span>
        ) : outcome === 'delivered' ? (
          <span className="text-kelp">{text.answeredGoesOn}</span>
        ) : (
          text.told[outcome]
        )}
      </output>
    )
  }

  const said = words.trim()
  const decided = decides
    ? chosen === 'approve' || (chosen === 'change' && Boolean(said))
    : chosen !== null || Boolean(said)
  const ready = Boolean(token) && decided && !reply.isPending

  function send() {
    if (!ready) return
    reply.mutate({
      body: {
        repo: task.repo,
        issue,
        question: question.id,
        seal: question.seal,
        option: decides ? null : chosen,
        text: said,
        approve: decides && chosen === 'approve',
        // A pass is of the commit he was shown, and of no other.
        ...(review ? { head: chosen === 'approve' ? task.head : null } : {}),
      },
      params: { header: { 'x-naia-token': token } },
    })
  }

  return (
    <form
      className="mt-2"
      onSubmit={(event) => {
        event.preventDefault()
        send()
      }}
    >
      {question.cut && (
        <p
          role="note"
          className="mb-3 rounded-2xl border border-beacon px-4 py-3 text-sm font-medium"
        >
          {text.cutNote}
        </p>
      )}
      {decides ? (
        <>
          {review ? <ReviewBlock review={question} task={task} /> : <PlanBlock plan={question} />}
          <fieldset className="mt-5">
            <legend className="text-sm font-medium text-tide dark:text-haze">
              {text.planAnswer}
            </legend>
            <div className="mt-2 grid gap-2 sm:grid-cols-2">
              {choices.map((choice) => (
                <label
                  key={choice.value}
                  className="flex cursor-pointer items-center gap-3 rounded-2xl border border-shoal px-4 py-3 hover:border-tide has-checked:border-ink has-checked:bg-foam has-disabled:cursor-default has-disabled:opacity-50 dark:border-trench dark:hover:border-haze dark:has-checked:border-mist dark:has-checked:bg-deep"
                >
                  <input
                    type="radio"
                    name={name}
                    disabled={choice.off}
                    checked={chosen === choice.value}
                    onChange={() => setChosen(choice.value)}
                    className="size-4 shrink-0 accent-ink dark:accent-mist"
                  />
                  <span className="font-medium">{choice.label}</span>
                </label>
              ))}
            </div>
          </fieldset>
        </>
      ) : closed ? (
        <fieldset>
          <legend className="text-lg whitespace-pre-line">{question.text}</legend>
          <QuestionBlock question={question} asked={false} />
          <div className="mt-4 grid gap-2">
            {question.options.map((option) => (
              <label
                key={option.label}
                className="flex cursor-pointer items-center gap-3 rounded-2xl border border-shoal px-4 py-3 hover:border-tide has-checked:border-ink has-checked:bg-foam dark:border-trench dark:hover:border-haze dark:has-checked:border-mist dark:has-checked:bg-deep"
              >
                <input
                  type="radio"
                  name={name}
                  checked={chosen === option.label}
                  onChange={() => setChosen(option.label)}
                  className="size-4 shrink-0 accent-ink dark:accent-mist"
                />
                <span className="min-w-0 flex-1 break-words">{option.label}</span>
                {option.recommended && (
                  <span className="shrink-0 rounded-full bg-shoal px-2.5 py-0.5 text-xs font-semibold dark:bg-trench">
                    {text.recommended}
                  </span>
                )}
              </label>
            ))}
          </div>
        </fieldset>
      ) : (
        <QuestionBlock question={question} asked />
      )}

      <label htmlFor={box} className="mt-5 block text-sm font-medium text-tide dark:text-haze">
        {decides
          ? chosen === 'change'
            ? review
              ? text.reviewChangeWords
              : text.planChangeWords
            : text.planApproveWords
          : closed
            ? text.replyWords
            : text.replyWordsOnly}
      </label>
      <textarea
        id={box}
        rows={2}
        maxLength={10_000}
        value={words}
        onChange={(event) => setWords(event.target.value)}
        className={`mt-2 ${field}`}
      />
      <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-2">
        <button type="submit" disabled={!ready} className={primary}>
          {reply.isPending ? text.askSending : text.replySend}
        </button>
        <p className="min-w-0 flex-1 basis-64 text-sm text-tide dark:text-haze">
          {review
            ? task.review === 'waiting'
              ? text.reviewNoteUnread
              : text.reviewNote
            : plan
              ? text.planNote
              : text.replyNote}
        </p>
      </div>
      {reply.isError && (
        <p role="alert" className="mt-3 text-sm text-coral">
          {detailOf(reply.error) ?? text.unavailable}
        </p>
      )}
    </form>
  )
}
