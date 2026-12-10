import { useId, useState } from 'react'

import { $api } from '../api/client'
import { detailOf } from '../api/errors'
import { useOverview, type ProjectView } from '../overview/useOverview'
import { useOwnerToken } from '../overview/useSession'
import { useText } from '../text/useText.ts'

/** Where the project he asked for last is kept, so the next request starts on it. */
const LAST = 'naia.ask.project'

const primary =
  'rounded-full bg-ink px-5 py-2.5 font-semibold text-foam hover:bg-ink/85 disabled:opacity-50 dark:bg-mist dark:text-deep dark:hover:bg-mist/85'
const quiet =
  'rounded-full border border-shoal px-5 py-2.5 font-semibold hover:border-tide dark:border-trench dark:hover:border-haze'

/** The request itself: making the task and starting its session (POST /api/ask). */
function useAsk() {
  return $api.useMutation('post', '/api/ask')
}

function lastProject(): string | null {
  try {
    return localStorage.getItem(LAST)
  } catch {
    return null
  }
}

/** Opens the dialog over everything else as soon as it is on the page. */
function showOver(dialog: HTMLDialogElement | null) {
  if (dialog && !dialog.open) dialog.showModal()
}

/**
 * The button in the frame that lets the owner say what he wants in his own words. NaIA makes a
 * task of it in the project he picks and starts a Claude cloud session on it (POST /api/ask).
 * What he wrote, the project and the request itself live here, not in the dialog: closing it by
 * accident loses nothing, not even what came of a request that was still being sent.
 */
export function Ask() {
  const { text } = useText()
  const overview = useOverview()
  const ask = useAsk()
  const [open, setOpen] = useState(false)
  const [words, setWords] = useState('')
  // Asked for each request, and kept with his words: closing the dialog by accident must not
  // turn "show me the plan first" into code he has not seen planned.
  const [plan, setPlan] = useState(false)
  const [chosen, setChosen] = useState<string | null>(lastProject)
  const projects = (overview.data?.projects ?? []).filter((project) => project.can_ask)
  // The project he picked, while it can still take a request; else the first that can.
  const repo = projects.find((project) => project.repo === chosen)?.repo ?? projects[0]?.repo

  function choose(next: string) {
    setChosen(next)
    try {
      localStorage.setItem(LAST, next)
    } catch {
      // No storage (private mode): the choice lasts while the page does.
    }
  }

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        disabled={!overview.data}
        // An outline, not a filled pill: next to it the filled pill is the screen he is on.
        className="flex items-center gap-1.5 rounded-full border-[1.5px] border-ink px-3.5 py-1 text-sm font-semibold hover:bg-ink hover:text-foam disabled:opacity-50 dark:border-mist dark:hover:bg-mist dark:hover:text-deep"
      >
        <span aria-hidden="true" className="text-base leading-none">
          +
        </span>
        {text.ask}
      </button>
      {open && (
        <AskDialog
          ask={ask}
          projects={projects}
          repo={repo}
          onChoose={choose}
          words={words}
          onWords={setWords}
          plan={plan}
          onPlan={setPlan}
          onClose={() => setOpen(false)}
        />
      )}
    </>
  )
}

function AskDialog({
  ask,
  projects,
  repo,
  onChoose,
  words,
  onWords,
  plan,
  onPlan,
  onClose,
}: {
  ask: ReturnType<typeof useAsk>
  projects: ProjectView[]
  repo: string | undefined
  onChoose: (repo: string) => void
  words: string
  onWords: (words: string) => void
  plan: boolean
  onPlan: (plan: boolean) => void
  onClose: () => void
}) {
  const { text } = useText()
  const token = useOwnerToken()
  const heading = useId()
  const box = useId()
  const ready = Boolean(token && repo && words.trim()) && !ask.isPending

  function send() {
    if (!ready || !repo) return
    ask.mutate(
      { body: { repo, text: words, plan }, params: { header: { 'x-naia-token': token } } },
      {
        onSuccess: () => {
          onWords('')
          // A plan first is the exception: the next request starts without it.
          onPlan(false)
        },
      },
    )
  }

  return (
    <dialog
      ref={showOver}
      onClose={onClose}
      aria-labelledby={heading}
      className="m-auto w-[min(40rem,calc(100vw-1.5rem))] max-w-none rounded-3xl bg-white p-6 text-ink backdrop:bg-ink/70 sm:p-8 dark:bg-reef dark:text-mist"
    >
      <h2 id={heading} className="text-2xl font-semibold tracking-tight text-balance">
        {text.askHeading}
      </h2>

      {ask.isSuccess ? (
        <div className="mt-5 grid gap-5">
          {ask.data.launched ? (
            <output className="grid gap-2">
              <span className="font-semibold text-kelp">{text.askSent(ask.data.issue.number)}</span>
              {ask.data.launched.session_url && (
                <a
                  href={ask.data.launched.session_url}
                  target="_blank"
                  rel="noreferrer"
                  className="justify-self-start font-medium underline underline-offset-4"
                >
                  {text.openSession}
                </a>
              )}
            </output>
          ) : (
            <div role="alert" className="grid gap-1">
              <p className="font-semibold">{text.askNotStarted(ask.data.issue.number)}</p>
              {ask.data.problem && <p className="text-coral">{ask.data.problem}</p>}
              <p className="text-sm text-tide dark:text-haze">{text.askLaunchLater}</p>
            </div>
          )}
          <div className="flex flex-wrap gap-3">
            <button type="button" onClick={() => ask.reset()} className={primary}>
              {text.askAnother}
            </button>
            <button type="button" onClick={onClose} className={quiet}>
              {text.close}
            </button>
          </div>
        </div>
      ) : projects.length === 0 ? (
        <div className="mt-5 grid gap-5">
          <p className="text-tide dark:text-haze">{text.askNoProject}</p>
          <button type="button" onClick={onClose} className={`${quiet} justify-self-start`}>
            {text.close}
          </button>
        </div>
      ) : (
        <form
          className="mt-5 grid gap-5"
          onSubmit={(event) => {
            event.preventDefault()
            send()
          }}
        >
          <fieldset className="flex flex-wrap items-center gap-2">
            <legend className="mb-2 text-sm font-medium text-tide dark:text-haze">
              {text.askProject}
            </legend>
            {projects.map((project) => (
              <label
                key={project.repo}
                className="relative cursor-pointer rounded-full border border-shoal px-3.5 py-1.5 text-sm font-medium has-checked:border-ink has-checked:bg-ink has-checked:text-foam has-focus-visible:outline-2 has-focus-visible:outline-offset-2 dark:border-trench dark:has-checked:border-mist dark:has-checked:bg-mist dark:has-checked:text-deep"
              >
                <input
                  type="radio"
                  name="project"
                  // Over the whole pill and unseen: the pill is what is pressed.
                  className="absolute inset-0 cursor-pointer opacity-0"
                  checked={project.repo === repo}
                  onChange={() => onChoose(project.repo)}
                />
                {project.name}
              </label>
            ))}
          </fieldset>

          <div className="grid gap-2">
            <label htmlFor={box} className="text-sm font-medium text-tide dark:text-haze">
              {text.askWords}
            </label>
            <textarea
              id={box}
              // The dialog was opened to write: start in the box.
              autoFocus
              rows={6}
              maxLength={10_000}
              // What is being sent is what he wrote when he pressed: it does not change under it.
              readOnly={ask.isPending}
              value={words}
              onChange={(event) => onWords(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && (event.metaKey || event.ctrlKey)) send()
              }}
              placeholder={text.askPlaceholder}
              className="w-full resize-y rounded-2xl border border-shoal bg-foam p-4 text-base placeholder:text-tide/70 focus:border-ink focus:outline-none dark:border-trench dark:bg-deep dark:placeholder:text-haze/70 dark:focus:border-mist"
            />
            <p className="text-sm text-tide dark:text-haze">{text.askNote}</p>
          </div>

          <label className="flex cursor-pointer items-center gap-3">
            <input
              type="checkbox"
              checked={plan}
              disabled={ask.isPending}
              onChange={(event) => onPlan(event.target.checked)}
              className="size-4 shrink-0 accent-ink dark:accent-mist"
            />
            <span>{text.askPlan}</span>
          </label>

          {ask.isError && (
            <p role="alert" className="text-sm text-coral">
              {detailOf(ask.error) ?? text.unavailable}
            </p>
          )}

          <div className="flex flex-wrap gap-3">
            <button type="submit" disabled={!ready} className={primary}>
              {ask.isPending ? text.askSending : text.askSend}
            </button>
            <button type="button" onClick={onClose} className={quiet}>
              {text.close}
            </button>
          </div>
        </form>
      )}
    </dialog>
  )
}
