import { useState } from 'react'

import { $api } from '../api/client'
import { detailOf } from '../api/errors'
import { useText } from '../text/useText.ts'
import type { Task } from './useOverview'
import { useOwnerToken } from './useSession'

const primary =
  'rounded-full bg-ink px-5 py-2.5 font-semibold text-foam hover:bg-ink/85 disabled:opacity-50 dark:bg-mist dark:text-deep dark:hover:bg-mist/85'
const quiet =
  'rounded-full border border-shoal px-5 py-2.5 font-semibold hover:border-tide disabled:opacity-50 dark:border-trench dark:hover:border-haze'

/**
 * Approves a visible change and merges it. Merging cannot be undone from here, so the button asks
 * once, in place, before it sends anything. What is sent names the commit this card shows: if the
 * change moved on since, NaIA refuses and says so.
 */
export function ApproveControl({
  task,
  pull,
  head,
  label,
}: {
  task: Task
  pull: number
  head: string
  label: string
}) {
  const { text } = useText()
  const token = useOwnerToken()
  const approve = $api.useMutation('post', '/api/approve')
  // The commit on screen when the owner pressed. The card refreshes by itself: what he confirms
  // must be what he was looking at, not what arrived while the question was open.
  const [asked, setAsked] = useState<string | null>(null)

  if (approve.isSuccess) {
    return <output className="py-2.5 font-semibold text-kelp">{text.approved}</output>
  }

  function send(commit: string) {
    setAsked(null)
    approve.mutate({
      body: { repo: task.repo, pull, head: commit },
      params: { header: { 'x-naia-token': token } },
    })
  }

  return (
    <div className="grid gap-3">
      {asked ? (
        <div className="flex flex-wrap items-center gap-3">
          <span className="font-semibold">{text.approveAsk}</span>
          <button type="button" onClick={() => send(asked)} className={primary}>
            {text.approveYes}
          </button>
          <button type="button" onClick={() => setAsked(null)} className={quiet}>
            {text.approveNo}
          </button>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setAsked(head)}
          disabled={!token || approve.isPending}
          className={primary}
        >
          {label}
        </button>
      )}
      {approve.isError && (
        <p role="alert" className="text-sm text-coral">
          {detailOf(approve.error) ?? text.unavailable}
        </p>
      )}
    </div>
  )
}
