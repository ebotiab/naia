import { $api } from '../api/client'
import { detailOf } from '../api/errors'
import { formatWhen } from '../lib/format'
import { useText } from '../text/useText.ts'
import type { Task } from './useOverview'
import { useOwnerToken } from './useSession'

/**
 * On a task that waits to be started: the button that starts a Claude cloud session on it, or,
 * once launched, when that was and where the session is. NaIA sends a launch once; when it lost
 * track of one it says so and offers no second button, because a second press could start a
 * second session.
 */
export function LaunchControl({ task, issue }: { task: Task; issue: number }) {
  const { text, language } = useText()
  const token = useOwnerToken()
  const launch = $api.useMutation('post', '/api/launch')
  const launched = task.launched ?? launch.data

  if (launched) {
    return (
      <p className="mt-3 text-xs">
        {launched.outcome === 'unknown'
          ? text.launchUnknown
          : text.launchedWhen(formatWhen(launched.at, language))}{' '}
        {launched.session_url && (
          <a
            href={launched.session_url}
            target="_blank"
            rel="noreferrer"
            className="font-medium underline underline-offset-4"
          >
            {text.openSession}
          </a>
        )}
      </p>
    )
  }
  if (!task.can_launch) return null

  return (
    <div className="mt-3 grid gap-2">
      <button
        type="button"
        disabled={!token || launch.isPending}
        onClick={() =>
          launch.mutate({
            body: { repo: task.repo, issue },
            params: { header: { 'x-naia-token': token } },
          })
        }
        className="justify-self-start rounded-full bg-ink px-3 py-1.5 text-xs font-semibold text-foam hover:bg-ink/85 disabled:opacity-50 dark:bg-mist dark:text-deep dark:hover:bg-mist/85"
      >
        {text.launch}
      </button>
      {launch.isError && (
        <p role="alert" className="text-xs text-coral">
          {detailOf(launch.error) ?? text.unavailable}
        </p>
      )}
    </div>
  )
}
