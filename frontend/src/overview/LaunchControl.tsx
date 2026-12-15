import { $api } from '../api/client'
import { detailOf } from '../api/errors'
import { formatWhen } from '../lib/format'
import { useText } from '../text/useText.ts'
import type { Task } from './useOverview'
import { useOwnerToken } from './useSession'

/**
 * On a task that waits to be started: the buttons that start a Claude cloud session or a Codex
 * cloud task on it (Codex only for light and standard tasks, in a project set up for it), or,
 * once launched, when that was and where the session is. NaIA sends a launch once; when it lost
 * track of one it says so and offers no second button, because a second press could start a
 * second session.
 */
export function LaunchControl({ task, issue }: { task: Task; issue: number }) {
  const { text, language } = useText()
  const token = useOwnerToken()
  const launch = $api.useMutation('post', '/api/launch')
  const codex = $api.useMutation('post', '/api/launch-codex')
  const launched = task.launched ?? launch.data ?? codex.data
  const inCodex = launched?.engine === 'codex'
  const pending = launch.isPending || codex.isPending
  const failed = launch.error ?? codex.error

  if (launched) {
    return (
      <p className="mt-3 text-xs">
        {launched.outcome === 'unknown'
          ? inCodex
            ? text.launchCodexUnknown
            : text.launchUnknown
          : (inCodex ? text.launchedCodexWhen : text.launchedWhen)(
              formatWhen(launched.at, language),
            )}{' '}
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
  if (!task.can_launch && !task.can_launch_codex) return null
  const request = {
    body: { repo: task.repo, issue },
    params: { header: { 'x-naia-token': token } },
  }

  return (
    <div className="mt-3 grid gap-2">
      <div className="flex flex-wrap gap-2">
        {task.can_launch && (
          <button
            type="button"
            disabled={!token || pending}
            onClick={() => {
              codex.reset()
              launch.mutate(request)
            }}
            className="rounded-full bg-ink px-3 py-1.5 text-xs font-semibold text-foam hover:bg-ink/85 disabled:opacity-50 dark:bg-mist dark:text-deep dark:hover:bg-mist/85"
          >
            {text.launch}
          </button>
        )}
        {task.can_launch_codex && (
          <button
            type="button"
            disabled={!token || pending}
            onClick={() => {
              launch.reset()
              codex.mutate(request)
            }}
            className="rounded-full border border-ink px-3 py-1.5 text-xs font-semibold text-ink hover:bg-ink/10 disabled:opacity-50 dark:border-mist dark:text-mist dark:hover:bg-mist/10"
          >
            {text.launchCodex}
          </button>
        )}
      </div>
      {failed && (
        <p role="alert" className="text-xs text-coral">
          {detailOf(failed) ?? text.unavailable}
        </p>
      )}
    </div>
  )
}
