import { useId, useState } from 'react'

import { $api } from '../api/client'
import { detailOf } from '../api/errors'
import { formatWhen } from '../lib/format'
import { useOwnerToken } from '../overview/useSession'
import { useText } from '../text/useText.ts'
import { useVersion } from './useVersion'

const box = 'mb-2 rounded-2xl border bg-white px-5 py-4 dark:bg-reef'
const calm = `${box} border-shoal dark:border-trench`
const alarm = `${box} border-coral/40 dark:border-coral/60`
const primary =
  'rounded-full bg-ink px-4 py-1.5 text-sm font-semibold text-foam hover:bg-ink/85 disabled:opacity-50 dark:bg-mist dark:text-deep dark:hover:bg-mist/85'
const summary =
  'cursor-pointer text-sm font-medium text-tide underline underline-offset-4 hover:text-ink dark:text-haze dark:hover:text-mist'

/**
 * Above every screen of the copy that stays running on the owner's Mac: a newer NaIA is ready,
 * with what changed and one button. The copy brings it by itself within a few minutes (`auto`,
 * the owner's choice of 2026-12-15); the button brings it now. Nothing on a working copy.
 */
export function UpdateNotice() {
  const { text, language } = useText()
  const token = useOwnerToken()
  const start = $api.useMutation('post', '/api/update')
  // From the press until the page loads again: NaIA is away for part of it and cannot say so.
  const [sent, setSent] = useState(false)
  const version = useVersion(sent)
  const heading = useId()
  if (!version) return sent ? <Updating text={text.updating} /> : null

  const failed = version.update?.state === 'failed' ? version.update : null
  const running = version.update?.state === 'running' || (sent && !failed && !start.isError)
  if (running) return <Updating text={text.updating} />

  // The newest commit is the way out of a failed update too: a fix may have landed since. Only
  // an update cut short on the commit that already runs has nothing newer to go to.
  const target = version.newer[0]?.sha ?? failed?.to
  if (!target) return null

  function update(to: string) {
    setSent(true)
    start.mutate(
      { body: { to }, params: { header: { 'x-naia-token': token } } },
      { onError: () => setSent(false) },
    )
  }

  const button = (
    <button
      type="button"
      onClick={() => update(target)}
      disabled={!token || start.isPending}
      className={`${primary} ml-auto`}
    >
      {failed ? text.updateRetry : version.auto ? text.updateNow : text.update}
    </button>
  )
  const refused = start.isError && (
    <p role="alert" className="mt-2 text-sm text-coral">
      {detailOf(start.error) ?? text.unavailable}
    </p>
  )

  if (failed) {
    return (
      <div role="alert" className={alarm}>
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
          <p>
            <span className="font-semibold">{text.updateFailed}</span>{' '}
            {failed.ended && text.updateEnded[failed.ended]}
          </p>
          {button}
        </div>
        {(failed.step || failed.output) && (
          <details className="mt-2">
            <summary className={summary}>{text.details}</summary>
            <pre className="mt-2 overflow-x-auto rounded-xl bg-foam p-3 font-mono text-xs whitespace-pre-wrap dark:bg-deep">
              {[failed.step, failed.output].filter(Boolean).join('\n')}
            </pre>
          </details>
        )}
        {refused}
      </div>
    )
  }

  return (
    <section aria-labelledby={heading} className={calm}>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <span aria-hidden="true" className="size-2.5 rounded-full bg-beacon" />
        <h2 id={heading} className="font-semibold">
          {version.auto ? text.updateReadyAuto : text.updateReady}
        </h2>
        {button}
      </div>
      <details className="mt-1 pl-6.5">
        <summary className={summary}>{text.updateWhat}</summary>
        <ul className="mt-2 grid gap-1 text-sm">
          {version.newer.map((change) => (
            <li key={change.sha} className="flex flex-wrap gap-x-3">
              <span>{change.title}</span>
              <span className="text-tide dark:text-haze">{formatWhen(change.at, language)}</span>
            </li>
          ))}
        </ul>
      </details>
      {refused}
    </section>
  )
}

function Updating({ text }: { text: string }) {
  return (
    <output className={`${calm} flex items-center gap-3 font-semibold`}>
      <span aria-hidden="true" className="size-2.5 animate-pulse rounded-full bg-beacon" />
      {text}
    </output>
  )
}
