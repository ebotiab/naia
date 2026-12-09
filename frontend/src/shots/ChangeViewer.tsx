import { useId, useRef, useState } from 'react'

import { ApproveControl } from '../overview/ApproveControl'
import type { Task } from '../overview/useOverview'
import { useText } from '../text/useText.ts'
import {
  shotUrl,
  sidesOf,
  useDifference,
  type Marks,
  type Screen,
  type ShotSet,
  type Side,
} from './useShots'

const pressed =
  'rounded-full px-4 py-1.5 text-sm font-semibold text-tide hover:text-ink aria-pressed:bg-ink aria-pressed:text-foam dark:text-haze dark:hover:text-mist dark:aria-pressed:bg-mist dark:aria-pressed:text-deep'
const switcher = 'flex rounded-full border border-shoal p-0.5 dark:border-trench'

/** Opens the dialog over everything else as soon as it is on the page. */
function showOver(dialog: HTMLDialogElement | null) {
  if (dialog && !dialog.open) dialog.showModal()
}

/**
 * A change's screens, one at a time, each before and after, over the whole window. The two
 * pictures share one scrolling area, so a long page moves as one; what differs is boxed in the
 * colour that means "look here". The change is approved from here too, at
 * the commit these pictures were taken from.
 */
export function ChangeViewer({
  task,
  pull,
  head,
  approveLabel,
  shots,
  startAt,
  onClose,
}: {
  task: Task
  pull: number
  head: string
  approveLabel: string
  shots: ShotSet
  startAt: number
  onClose: () => void
}) {
  const { text } = useText()
  const title = useId()
  const [current, setCurrent] = useState(startAt)
  const [together, setTogether] = useState(true)
  const [side, setSide] = useState<Side>('after')
  const [marked, setMarked] = useState(true)

  const screen = shots.screens.find((one) => one.id === current) ?? shots.screens[0]
  const comparable = screen?.status === 'changed'
  const url = (which: Side) => (screen ? shotUrl(task.repo, head, screen.id, which) : '')
  const difference = useDifference(
    comparable ? url('before') : null,
    comparable ? url('after') : null,
  )
  const shown = marked ? difference.data : undefined
  // The first mark of a screen is brought into view once: on a long page the change may be far
  // below. After that the page stays where the owner left it, whatever he switches.
  const revealed = useRef<number | null>(null)
  function reveal(mark: HTMLElement | null) {
    if (!mark || !screen || revealed.current === screen.id) return
    revealed.current = screen.id
    mark.scrollIntoView({ block: 'center', inline: 'nearest' })
  }
  const line = 'border-shoal dark:border-trench'

  return (
    <dialog
      ref={showOver}
      onClose={onClose}
      aria-labelledby={title}
      className="m-auto h-[calc(100dvh-1rem)] max-h-none w-[calc(100vw-1rem)] max-w-none overflow-hidden rounded-3xl bg-white text-ink backdrop:bg-ink/70 sm:h-[calc(100dvh-3rem)] sm:w-[calc(100vw-3rem)] dark:bg-reef dark:text-mist"
    >
      <div className="grid h-full grid-cols-[minmax(0,1fr)] grid-rows-[auto_minmax(0,1fr)_auto]">
        <header className={`flex items-start gap-4 border-b px-5 py-4 sm:px-6 ${line}`}>
          <div className="min-w-0 flex-1">
            <p className="text-sm text-tide dark:text-haze">{task.project}</p>
            <h2 id={title} className="truncate text-xl font-semibold tracking-tight">
              {task.title}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-full border border-shoal px-4 py-2 text-sm font-semibold hover:border-tide dark:border-trench dark:hover:border-haze"
          >
            {text.close}
          </button>
        </header>

        <div className="grid min-h-0 grid-cols-[minmax(0,1fr)] grid-rows-[auto_minmax(0,1fr)] lg:grid-cols-[15rem_minmax(0,1fr)] lg:grid-rows-1">
          <nav
            aria-label={text.screens}
            className={`overflow-auto border-b p-3 lg:border-r lg:border-b-0 ${line}`}
          >
            <ul className="flex gap-2 lg:flex-col">
              {shots.screens.map((one) => (
                <li key={one.id} className="shrink-0">
                  <button
                    type="button"
                    onClick={() => setCurrent(one.id)}
                    aria-current={one.id === screen?.id}
                    className="flex w-44 items-center gap-3 rounded-xl p-2 text-left hover:bg-foam aria-[current=true]:bg-shoal/70 lg:w-full dark:hover:bg-deep dark:aria-[current=true]:bg-trench"
                  >
                    <img
                      src={shotUrl(task.repo, head, one.id, sidesOf(one).at(-1) ?? 'after')}
                      alt=""
                      loading="lazy"
                      decoding="async"
                      className="h-10 w-14 shrink-0 rounded-md border border-shoal object-cover object-top dark:border-trench"
                    />
                    <span className="min-w-0">
                      <span className="block truncate text-sm font-semibold">{one.name}</span>
                      <span className="block truncate text-xs text-tide dark:text-haze">
                        {one.view}
                      </span>
                      {one.status !== 'changed' && (
                        <span className="block truncate text-xs font-semibold text-kelp dark:text-haze">
                          {text.screenStatus[one.status]}
                        </span>
                      )}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
            {shots.same > 0 && (
              <p className="mt-3 hidden px-2 text-sm text-tide lg:block dark:text-haze">
                {text.shotsSame(shots.same)}
              </p>
            )}
          </nav>

          {screen && (
            <section className="grid min-h-0 grid-cols-[minmax(0,1fr)] grid-rows-[auto_minmax(0,1fr)]">
              <div
                className={`flex flex-wrap items-center gap-x-5 gap-y-2 border-b px-5 py-3 sm:px-6 ${line}`}
              >
                <h3 className="mr-auto font-semibold">
                  {screen.name}{' '}
                  <span className="font-normal text-tide dark:text-haze">{screen.view}</span>
                </h3>
                {comparable ? (
                  <>
                    <fieldset className={switcher}>
                      <legend className="sr-only">{text.compareHow}</legend>
                      <button
                        type="button"
                        aria-pressed={together}
                        onClick={() => setTogether(true)}
                        className={pressed}
                      >
                        {text.sideBySide}
                      </button>
                      <button
                        type="button"
                        aria-pressed={!together}
                        onClick={() => setTogether(false)}
                        className={pressed}
                      >
                        {text.oneAtATime}
                      </button>
                    </fieldset>
                    {!together && (
                      <fieldset className={switcher}>
                        <legend className="sr-only">{text.whichSide}</legend>
                        <button
                          type="button"
                          aria-pressed={side === 'before'}
                          onClick={() => setSide('before')}
                          className={pressed}
                        >
                          {text.before}
                        </button>
                        <button
                          type="button"
                          aria-pressed={side === 'after'}
                          onClick={() => setSide('after')}
                          className={pressed}
                        >
                          {text.after}
                        </button>
                      </fieldset>
                    )}
                    <label className="flex items-center gap-2 text-sm font-semibold">
                      <input
                        type="checkbox"
                        checked={marked}
                        onChange={(event) => setMarked(event.target.checked)}
                        className="size-4 accent-beacon"
                      />
                      {text.markChanges}
                    </label>
                    {shown && (
                      <output className="text-sm text-tide dark:text-haze">
                        {text.marks(shown.before.regions.length + shown.after.regions.length)}
                      </output>
                    )}
                  </>
                ) : (
                  <p className="text-sm font-semibold">{text.screenStatus[screen.status]}</p>
                )}
              </div>

              <div
                key={screen.id}
                data-testid="stage"
                className="overflow-auto bg-foam p-4 sm:p-6 dark:bg-deep"
              >
                {comparable && together ? (
                  <div className="grid grid-cols-2 items-start gap-4 sm:gap-6">
                    <Shown label={text.before}>
                      <Picture
                        src={url('before')}
                        alt={text.beforeOf(screen.name, screen.view)}
                        marks={shown?.before}
                        onMark={reveal}
                      />
                    </Shown>
                    <Shown label={text.after}>
                      <Picture
                        src={url('after')}
                        alt={text.afterOf(screen.name, screen.view)}
                        marks={shown?.after}
                        onMark={reveal}
                      />
                    </Shown>
                  </div>
                ) : (
                  <One
                    screen={screen}
                    side={comparable ? side : sidesOf(screen)[0]}
                    url={url}
                    marks={comparable ? shown?.[side] : undefined}
                    onMark={reveal}
                  />
                )}
              </div>
            </section>
          )}
        </div>

        <footer className={`flex border-t px-5 py-4 sm:px-6 ${line}`}>
          <ApproveControl task={task} pull={pull} head={head} label={approveLabel} />
        </footer>
      </div>
    </dialog>
  )
}

/** One picture alone: a screen that is new or gone, or one side of a screen that changed. */
function One({
  screen,
  side = 'after',
  url,
  marks,
  onMark,
}: {
  screen: Screen
  side?: Side
  url: (side: Side) => string
  marks?: Marks
  onMark: (mark: HTMLElement | null) => void
}) {
  const { text } = useText()
  const alt = side === 'before' ? text.beforeOf : text.afterOf
  return (
    <Shown label={side === 'before' ? text.before : text.after}>
      <Picture src={url(side)} alt={alt(screen.name, screen.view)} marks={marks} onMark={onMark} />
    </Shown>
  )
}

/** A picture under its label, which stays in view while a long page scrolls. */
function Shown({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <figure className="min-w-0">
      <figcaption className="sticky top-0 z-10 mx-auto mb-3 w-fit rounded-full bg-ink px-3 py-1 text-xs font-semibold text-foam dark:bg-mist dark:text-deep">
        {label}
      </figcaption>
      {children}
    </figure>
  )
}

const percent = (part: number, whole: number) => `${(part / whole) * 100}%`

/**
 * A screenshot at its own size or smaller, never stretched, with boxes over it. `onMark` is given
 * the first box when it is drawn.
 */
function Picture({
  src,
  alt,
  marks,
  onMark,
}: {
  src: string
  alt: string
  marks?: Marks
  onMark: (mark: HTMLElement | null) => void
}) {
  return (
    <div className="relative mx-auto w-fit max-w-full overflow-hidden rounded-lg bg-white outline outline-shoal dark:outline-trench">
      <img src={src} alt={alt} className="block h-auto max-w-full" />
      {marks && (
        <div aria-hidden="true" className="pointer-events-none absolute inset-0">
          {marks.regions.map((region, index) => (
            <span
              key={`${region.x}-${region.y}`}
              ref={index === 0 ? onMark : undefined}
              data-testid="mark"
              className="absolute rounded-md border-2 border-beacon ring-4 ring-beacon/30"
              style={{
                left: percent(region.x, marks.width),
                top: percent(region.y, marks.height),
                width: percent(region.width, marks.width),
                height: percent(region.height, marks.height),
              }}
            />
          ))}
        </div>
      )}
    </div>
  )
}
