import { useState } from 'react'

import { detailOf } from '../api/errors'
import type { Task } from '../overview/useOverview'
import { useText } from '../text/useText.ts'
import { ChangeViewer } from './ChangeViewer'
import { shotUrl, sidesOf, useShots } from './useShots'

/** How many screens the card shows; the rest are one press away, in the viewer. */
const SHOWN = 4

/**
 * What a visible change looks like, on its card: one small picture of each screen it changed.
 * Pressing one opens the viewer on that screen, before and after. A project that takes no
 * screenshots only says so: the change can still be opened on GitHub and approved.
 */
export function ShotStrip({
  task,
  pull,
  head,
  approveLabel,
}: {
  task: Task
  pull: number
  head: string
  approveLabel: string
}) {
  const { text } = useText()
  const shots = useShots(task.repo, head)
  const [open, setOpen] = useState<number | null>(null)
  const quiet = 'mt-5 text-sm text-tide dark:text-haze'

  if (shots.isPending) return null
  if (shots.isError) {
    return (
      <p role="alert" className="mt-5 text-sm text-coral">
        {detailOf(shots.error) ?? text.shotsProblem}
      </p>
    )
  }
  // Only `ready` carries pictures: anything else is a project that sent none.
  if (shots.data.state !== 'ready') return <p className={quiet}>{text.noShots}</p>
  const { screens, same } = shots.data
  if (screens.length === 0) return <p className={quiet}>{text.shotsNoDifference}</p>
  const next = screens[SHOWN]

  return (
    <div className="mt-6">
      <p className="text-sm text-tide dark:text-haze">
        <span className="font-semibold text-ink dark:text-mist">
          {text.shotsChanged(screens.length)}
        </span>
        {same > 0 && ` ${text.shotsSame(same)}`}
      </p>
      <ul className="mt-3 flex flex-wrap gap-4">
        {screens.slice(0, SHOWN).map((screen) => (
          <li key={screen.id}>
            <button
              type="button"
              onClick={() => setOpen(screen.id)}
              aria-label={text.seeScreen(screen.name, screen.view)}
              className="group grid w-40 gap-2 rounded-xl text-left"
            >
              <span className="relative block h-28 overflow-hidden rounded-xl border border-shoal bg-foam group-hover:border-tide dark:border-trench dark:bg-deep dark:group-hover:border-haze">
                <img
                  src={shotUrl(task.repo, head, screen.id, sidesOf(screen).at(-1) ?? 'after')}
                  alt=""
                  className="size-full object-cover object-top"
                />
                {screen.status !== 'changed' && (
                  <span className="absolute top-2 left-2 rounded-full bg-ink/85 px-2 py-0.5 text-xs font-semibold text-foam">
                    {text.screenStatus[screen.status]}
                  </span>
                )}
              </span>
              <span className="min-w-0">
                <span className="block truncate text-sm font-semibold">{screen.name}</span>
                <span className="block truncate text-xs text-tide dark:text-haze">
                  {screen.view}
                </span>
              </span>
            </button>
          </li>
        ))}
        {next && (
          <li>
            <button
              type="button"
              onClick={() => setOpen(next.id)}
              className="grid h-28 w-28 place-items-center rounded-xl border border-dashed border-shoal px-3 text-center text-sm font-semibold text-tide hover:border-tide dark:border-trench dark:text-haze dark:hover:border-haze"
            >
              {text.moreScreens(screens.length - SHOWN)}
            </button>
          </li>
        )}
      </ul>
      {open !== null && (
        <ChangeViewer
          task={task}
          pull={pull}
          head={head}
          approveLabel={approveLabel}
          shots={shots.data}
          startAt={open}
          onClose={() => setOpen(null)}
        />
      )}
    </div>
  )
}
