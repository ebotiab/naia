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
export function ApproveControl({ task, pull, head }: { task: Task; pull: number; head: string }) {
  const { text } = useText()
  const token = useOwnerToken()
  const approve = $api.useMutation('post', '/api/approve')
  const [asking, setAsking] = useState(false)

  if (approve.isSuccess) {
    return <output className="py-2.5 font-semibold text-kelp">{text.approved}</output>
  }

  function send() {
    setAsking(false)
    approve.mutate({
      body: { repo: task.repo, pull, head },
      params: { header: { 'x-naia-token': token } },
    })
  }

  return (
    <div className="grid gap-3">
      {asking ? (
        <div className="flex flex-wrap items-center gap-3">
          <span className="font-semibold">{text.approveAsk}</span>
          <button type="button" onClick={send} className={primary}>
            {text.approveYes}
          </button>
          <button type="button" onClick={() => setAsking(false)} className={quiet}>
            {text.approveNo}
          </button>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setAsking(true)}
          disabled={!token || approve.isPending}
          className={primary}
        >
          {text.approve}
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
