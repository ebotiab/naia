// Where a chapter of the guide can be checked. A source is a file of NaIA's repository, from its
// root, or `pull/<n>` for the description of one of its pull requests (src/guide/types.ts).

/** NaIA's own repository: the guide describes this project, whatever others the owner lists. */
const REPOSITORY = 'https://github.com/ebotiab/naia'

/** The number of the pull request a source names; null when the source is a file. */
export function pullOf(source: string): number | null {
  const named = /^pull\/(\d+)$/.exec(source)
  return named ? Number(named[1]) : null
}

/** The source's page on GitHub. */
export function sourceUrl(source: string): string {
  return pullOf(source) === null ? `${REPOSITORY}/blob/main/${source}` : `${REPOSITORY}/${source}`
}
