import { useEffect, useRef } from 'react'

import { $api } from '../api/client'
import type { components } from '../api/schema'

export type Version = components['schemas']['Version']

/** How often the visor asks whether a newer NaIA is ready. NaIA asks GitHub far less often. */
const EVERY = 60_000
/** How often it asks while an update runs: NaIA is away for a moment and comes back changed. */
const WHILE_UPDATING = 2_000

/**
 * Which NaIA runs and what is newer (GET /api/version). Undefined on a working copy and until it
 * has been read. When NaIA comes back on another commit, the page loads again: the visor on
 * screen belongs to the version before.
 */
export function useVersion(updating: boolean): Version | undefined {
  const { data } = $api.useQuery(
    'get',
    '/api/version',
    {},
    { refetchInterval: updating ? WHILE_UPDATING : EVERY, retry: false },
  )
  // Anything but a version of an installed copy is nothing to show: a working copy, or an answer
  // that is not one (a test that does not answer this route gets an empty list).
  const version = data?.installed ? data : undefined
  const first = useRef<string | null>(null)
  const commit = version?.commit ?? null

  useEffect(() => {
    if (commit === null) return
    if (first.current === null) first.current = commit
    else if (first.current !== commit) window.location.reload()
  }, [commit])

  return version
}
