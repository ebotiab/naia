import { useEffect } from 'react'
import { Link, NavLink, useNavigate, useParams } from 'react-router'

import { NotFound } from '../NotFound'
import { useText } from '../text/useText.ts'
import { Blocks, StatusMark } from './Blocks'
import { rich } from './rich'
import { pullOf, sourceUrl } from './sources'
import type { Chapter, Status } from './types'

const STATUSES: Status[] = ['today', 'planned', 'limit']

const entry =
  'flex gap-3 rounded-xl px-3 py-2 text-tide hover:text-ink aria-[current=page]:bg-shoal/70 aria-[current=page]:font-semibold aria-[current=page]:text-ink dark:text-haze dark:hover:text-mist dark:aria-[current=page]:bg-trench dark:aria-[current=page]:text-mist'
const turn =
  'rounded-2xl border border-shoal p-4 hover:border-tide dark:border-trench dark:hover:border-haze'

/**
 * How NaIA works, for its owner: a chapter at a time, each at its own address (/how/<id>; /how is
 * the first). The words are the language's `guide` (src/text/guide.en.ts, guide.es.ts), and
 * Blocks.tsx draws them. Every chapter opens with its conclusion, says what is planned apart from
 * what works today, and ends with the files where it can be checked.
 */
export function Guide() {
  const { text } = useText()
  const { chapter: id } = useParams()
  const navigate = useNavigate()
  const chapters = text.guide.chapters
  const index = id === undefined ? 0 : chapters.findIndex((chapter) => chapter.id === id)
  const chapter = chapters[index]

  // A chapter starts at its top, also when the one before was left at its end.
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [chapter?.id])

  if (!chapter) return <NotFound />
  const previous = chapters[index - 1]
  const next = chapters[index + 1]

  return (
    <div className="pt-8 lg:grid lg:grid-cols-[16rem_minmax(0,1fr)] lg:gap-x-12">
      <div className="lg:sticky lg:top-6 lg:self-start">
        <p className="text-sm font-semibold">{text.navGuide}</p>
        {/* A narrow screen picks the chapter from a list that folds; a wide one keeps it in sight. */}
        <label className="mt-3 block lg:hidden">
          <span className="sr-only">{text.guideChapters}</span>
          <select
            value={chapter.id}
            onChange={(event) => void navigate(`/how/${event.target.value}`)}
            className="w-full rounded-2xl border border-shoal bg-white px-4 py-3 font-medium dark:border-trench dark:bg-reef"
          >
            {chapters.map((each, position) => (
              <option key={each.id} value={each.id}>
                {position + 1}. {each.title}
              </option>
            ))}
          </select>
        </label>
        <nav aria-label={text.guideChapters} className="mt-3 -ml-3 hidden lg:block">
          <ol className="grid gap-0.5">
            {chapters.map((each, position) => (
              <li key={each.id}>
                <NavLink
                  to={`/how/${each.id}`}
                  aria-current={each.id === chapter.id ? 'page' : undefined}
                  className={entry}
                >
                  <span aria-hidden="true" className="w-4 shrink-0 text-right tabular-nums">
                    {position + 1}
                  </span>
                  {each.title}
                </NavLink>
              </li>
            ))}
          </ol>
        </nav>
        <ul
          aria-label={text.guideLegend}
          className="mt-5 flex flex-wrap gap-x-5 gap-y-2 border-t border-shoal pt-4 lg:flex-col dark:border-trench"
        >
          <li className="inline-flex items-center gap-2 text-sm font-semibold">
            <span aria-hidden="true" className="size-2.5 shrink-0 rounded-full bg-beacon" />
            {text.guideYourTurn}
          </li>
          {STATUSES.map((status) => (
            <li key={status} className="inline-flex">
              <StatusMark status={status} />
            </li>
          ))}
        </ul>
      </div>

      <article className="mt-8 max-w-3xl lg:mt-0">
        <p className="text-sm font-medium text-tide dark:text-haze">
          {text.guideChapter(index + 1, chapters.length)} · {chapter.title}
        </p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-balance sm:text-4xl">
          {chapter.lead}
        </h1>
        <Summary points={chapter.summary} />
        <div className="mt-8">
          <Blocks blocks={chapter.blocks} />
        </div>
        <Sources chapter={chapter} />

        <nav
          aria-label={text.guideOtherChapters}
          className="mt-10 grid gap-3 border-t border-shoal pt-6 sm:grid-cols-2 dark:border-trench"
        >
          {previous ? (
            <Link to={`/how/${previous.id}`} className={turn}>
              <span className="block text-sm text-tide dark:text-haze">← {text.guidePrevious}</span>
              <span className="mt-1 block font-semibold">{previous.title}</span>
            </Link>
          ) : (
            <span aria-hidden="true" className="hidden sm:block" />
          )}
          {next && (
            <Link to={`/how/${next.id}`} className={`${turn} sm:text-right`}>
              <span className="block text-sm text-tide dark:text-haze">{text.guideNext} →</span>
              <span className="mt-1 block font-semibold">{next.title}</span>
            </Link>
          )}
        </nav>
        <p className="mt-6 text-sm text-tide dark:text-haze">{text.guide.asOf}</p>
      </article>
    </div>
  )
}

/** The chapter in a few points, numbered, in a box of its own under the heading. */
function Summary({ points }: { points: string[] }) {
  const { text } = useText()
  return (
    <section
      aria-label={text.guideSummary}
      className="mt-6 rounded-2xl border border-kelp/40 bg-kelp/10 p-5 sm:p-6"
    >
      <p className="text-sm font-semibold tracking-wide text-kelp uppercase">{text.guideSummary}</p>
      <ol className="mt-3 grid gap-3">
        {points.map((point, position) => (
          <li key={point} className="flex gap-3 text-lg">
            <span
              aria-hidden="true"
              className="grid size-7 shrink-0 place-items-center rounded-full bg-kelp text-sm font-bold text-white"
            >
              {position + 1}
            </span>
            <span>{rich(point)}</span>
          </li>
        ))}
      </ol>
    </section>
  )
}

/** Where the chapter can be checked: the files of the repository it was written from. */
function Sources({ chapter }: { chapter: Chapter }) {
  const { text } = useText()
  return (
    <details className="mt-14 rounded-2xl border border-shoal dark:border-trench">
      <summary className="px-5 py-4 font-semibold">{text.guideSources}</summary>
      <div className="px-5 pb-5">
        <p className="text-tide dark:text-haze">{text.guideSourcesNote}</p>
        <ul className="mt-3 grid gap-1.5">
          {chapter.sources.map((source) => {
            const pull = pullOf(source)
            return (
              <li key={source}>
                <a
                  href={sourceUrl(source)}
                  target="_blank"
                  rel="noreferrer"
                  className="font-mono text-sm break-all underline underline-offset-4"
                >
                  {pull === null ? source : text.guidePull(pull)}
                </a>
              </li>
            )
          })}
        </ul>
      </div>
    </details>
  )
}
