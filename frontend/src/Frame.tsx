import type { ReactNode } from 'react'
import { NavLink } from 'react-router'

import { Ask } from './ask/Ask'
import { formatWhen } from './lib/format'
import { inbox } from './overview/inbox'
import { useOverview } from './overview/useOverview'
import { LANGUAGES } from './text/locales.ts'
import { useText } from './text/useText.ts'
import { UpdateNotice } from './version/UpdateNotice'

const tab =
  'rounded-full px-3 py-1.5 text-sm font-medium text-tide hover:text-ink aria-[current=page]:bg-ink aria-[current=page]:text-foam dark:text-haze dark:hover:text-mist dark:aria-[current=page]:bg-mist dark:aria-[current=page]:text-deep'

/**
 * The frame around every screen: NaIA's name with its light, its screens, when GitHub was last
 * read, and the language. The light next to the name is on when something needs the owner.
 */
export function Frame({ children }: { children: ReactNode }) {
  const { text, language, setLanguage } = useText()
  const overview = useOverview()
  const waiting = inbox(overview.data).length

  return (
    <div className="mx-auto max-w-7xl px-4 sm:px-6">
      <header className="flex flex-wrap items-center gap-x-6 gap-y-3 py-5">
        <NavLink to="/" className="flex items-center gap-2 text-xl font-semibold tracking-tight">
          <span
            aria-hidden="true"
            className={`size-3 rounded-full ${waiting > 0 ? 'bg-beacon' : 'border-2 border-shoal dark:border-trench'}`}
          />
          NaIA
        </NavLink>

        <nav className="flex items-center gap-1">
          <NavLink to="/" end className={tab}>
            {text.navNeedsYou}
            {waiting > 0 && (
              <span className="ml-2 rounded-full bg-beacon px-1.5 py-0.5 text-xs font-semibold text-ink">
                {waiting}
              </span>
            )}
          </NavLink>
          <NavLink to="/board" className={tab}>
            {text.navBoard}
          </NavLink>
          <NavLink to="/sessions" className={tab}>
            {text.navSessions}
          </NavLink>
          <NavLink to="/how" className={tab}>
            {text.navGuide}
          </NavLink>
        </nav>

        <Ask />

        <div className="ml-auto flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-tide dark:text-haze">
          {overview.data && (
            <span>{text.readWhen(formatWhen(overview.data.read_at, language))}</span>
          )}
          <button
            type="button"
            onClick={() => void overview.refresh()}
            disabled={overview.refreshing}
            className="rounded-full border border-shoal px-3 py-1 font-medium text-ink hover:border-tide disabled:opacity-50 dark:border-trench dark:text-mist dark:hover:border-haze"
          >
            {text.refresh}
          </button>
          <fieldset className="flex rounded-full border border-shoal p-0.5 dark:border-trench">
            <legend className="sr-only">{text.language}</legend>
            {LANGUAGES.map((option) => (
              <button
                key={option}
                type="button"
                aria-pressed={language === option}
                onClick={() => setLanguage(option)}
                className="rounded-full px-2.5 py-0.5 text-xs font-semibold aria-pressed:bg-shoal aria-pressed:text-ink dark:aria-pressed:bg-trench dark:aria-pressed:text-mist"
              >
                {option.toUpperCase()}
              </button>
            ))}
          </fieldset>
        </div>
      </header>
      <UpdateNotice />
      <main className="pb-16">{children}</main>
    </div>
  )
}
