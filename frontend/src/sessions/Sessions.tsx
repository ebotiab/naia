import { $api } from '../api/client'
import { problem } from '../api/errors'
import type { components } from '../api/schema'
import { formatWhen } from '../lib/format'
import { useText } from '../text/useText.ts'

type Status = components['schemas']['SessionView']['status']

/** A dot for each status: beacon only for what needs the owner, as everywhere else. */
const DOT: Record<Status, string> = {
  working: 'border-2 border-tide dark:border-haze',
  finished: 'bg-kelp',
  needs_you: 'bg-beacon',
  unknown: 'bg-shoal dark:bg-trench',
}

/** How often the screen asks again, like the board: a session's task moves on GitHub. */
const EVERY = 30_000

/**
 * The Claude sessions and Codex tasks NaIA launched, newest first (GET /api/sessions): the
 * project, task and agent of each, whether it is still working (read off its task on GitHub),
 * and its page on claude.ai. A Codex task has no page NaIA knows: it is followed on its task.
 */
export function Sessions() {
  const { text, language } = useText()
  const sessions = $api.useQuery('get', '/api/sessions', {}, { refetchInterval: EVERY })

  return (
    <>
      <h1 className="pt-8 text-4xl font-semibold tracking-tight">{text.sessionsHeading}</h1>
      <p className="mt-2 text-sm text-tide dark:text-haze">{text.sessionsNote}</p>
      {sessions.isPending ? (
        <p className="pt-10 text-tide dark:text-haze">{text.loading}</p>
      ) : sessions.isError ? (
        <p role="alert" className="pt-10 text-coral">
          {problem(sessions.error, text)}
        </p>
      ) : sessions.data.length === 0 ? (
        <p className="mt-8 text-tide dark:text-haze">{text.noSessions}</p>
      ) : (
        <ul className="mt-8 grid gap-2">
          {sessions.data.map((session) => (
            <li
              key={`${session.repo}#${session.issue.number}@${session.launched_at}`}
              className={`grid gap-x-4 gap-y-2 rounded-xl border bg-white p-4 sm:grid-cols-[1fr_auto] sm:items-center dark:bg-reef ${session.status === 'needs_you' ? 'border-beacon' : 'border-shoal dark:border-trench'}`}
            >
              <div className="min-w-0">
                <a
                  href={session.issue.url}
                  target="_blank"
                  rel="noreferrer"
                  className="block font-medium hover:underline"
                >
                  {session.title ?? text.sessionTask(session.issue.number)}
                </a>
                <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-tide dark:text-haze">
                  <span>{session.project}</span>
                  <span>{text.engineName[session.engine]}</span>
                  <span>{formatWhen(session.launched_at, language)}</span>
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
                <span className="flex items-center gap-2 font-medium">
                  <span
                    aria-hidden="true"
                    className={`size-2.5 rounded-full ${DOT[session.status]}`}
                  />
                  {text.sessionStatus[session.status]}
                </span>
                {session.session_url ? (
                  <a
                    href={session.session_url}
                    target="_blank"
                    rel="noreferrer"
                    className="rounded-full bg-ink px-3 py-1.5 text-xs font-semibold text-foam hover:bg-ink/85 dark:bg-mist dark:text-deep dark:hover:bg-mist/85"
                  >
                    {text.openSession}
                  </a>
                ) : (
                  <span className="text-xs text-tide dark:text-haze">
                    {session.engine === 'codex' ? text.codexNoPage : text.noSessionPage}
                  </span>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </>
  )
}
