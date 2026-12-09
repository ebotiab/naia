import { useText } from '../text/useText.ts'
import type { Overview } from './useOverview'

/** What a first entry of the list of projects looks like. The file is TOML: not translated. */
const EXAMPLE = '[[project]]\nrepo = "your-user/your-repository"'

const alertBox =
  'rounded-2xl border border-coral/40 bg-coral/5 px-5 py-4 text-sm dark:border-coral/60 dark:bg-coral/10'

/**
 * What the owner should know before reading a screen: the list of projects cannot be used, a
 * project could not be read, a project shows only part of its tasks, or there are no projects yet.
 * Nothing when all is well.
 */
export function Notices({ overview }: { overview: Overview }) {
  const { text } = useText()
  const unread = overview.projects.filter((project) => project.problem)
  const partial = overview.projects.filter((project) => project.truncated)
  const first = !overview.problem && overview.projects.length === 0
  if (!overview.problem && !first && unread.length === 0 && partial.length === 0) return null

  return (
    <div className="mt-6 grid max-w-3xl gap-3">
      {overview.problem && (
        <div role="alert" className={alertBox}>
          <p className="font-semibold">{text.projectsFileProblem}</p>
          <p className="mt-1">{overview.problem}</p>
        </div>
      )}
      {unread.map((project) => (
        <div key={project.repo} role="alert" className={alertBox}>
          <p className="font-semibold">{text.projectProblem(project.name)}</p>
          <p className="mt-1">{project.problem}</p>
        </div>
      ))}
      {partial.map((project) => (
        <p key={project.repo} className="text-sm text-tide dark:text-haze">
          {text.truncated(project.name)}
        </p>
      ))}
      {first && (
        <section className="rounded-2xl border border-shoal bg-white p-6 dark:border-trench dark:bg-reef">
          <h2 className="text-xl font-semibold">{text.noProjectsHeading}</h2>
          <p className="mt-2 text-tide dark:text-haze">{text.noProjectsBody}</p>
          <p className="mt-3 font-mono text-sm break-all">{overview.projects_file}</p>
          <pre className="mt-3 overflow-x-auto rounded-xl bg-foam p-4 font-mono text-sm dark:bg-deep">
            {EXAMPLE}
          </pre>
        </section>
      )}
    </div>
  )
}
