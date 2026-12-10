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
 * has been read. When NaIA starts again, the page loads again: the visor on screen may belong to
 * the version before.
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
  // The mark of the start of NaIA this page was loaded from. An update usually changes the
  // commit too, but finishing one that was cut short does not: the mark always changes.
  const first = useRef<string | null>(null)
  const start = version?.start ?? null

  useEffect(() => {
    if (start === null) return
    if (first.current === null) first.current = start
    else if (first.current !== start) window.location.reload()
  }, [start])

  return version
}
