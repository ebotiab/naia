import { useQuery } from '@tanstack/react-query'

import { $api } from '../api/client'
import type { components } from '../api/schema'
import { changedRegions, removedRegions, type Region } from '../lib/regions'

export type ShotSet = components['schemas']['ShotSet']
export type Screen = components['schemas']['Screen']
export type Side = 'before' | 'after'

/** How often to ask again for screenshots a project has not sent yet. */
const ASK_AGAIN = 60_000

/**
 * The screens one commit of a pull request changed (GET /api/shots). A set never changes, so it
 * is read once; only "none yet" is asked again, in case the project's pictures were still coming.
 */
export function useShots(repo: string, head: string) {
  return $api.useQuery(
    'get',
    '/api/shots',
    { params: { query: { repo, head } } },
    {
      staleTime: Infinity,
      refetchInterval: (query) => (query.state.data?.state === 'none' ? ASK_AGAIN : false),
    },
  )
}

/** The sides a screen has a picture of: a new screen has no before, a removed one no after. */
export function sidesOf(screen: Screen): Side[] {
  if (screen.status === 'added') return ['after']
  if (screen.status === 'removed') return ['before']
  return ['before', 'after']
}

/** The address of one picture (GET /api/shots/image), for an `<img>`. */
export function shotUrl(repo: string, head: string, screen: number, side: Side): string {
  return `/api/shots/image?${new URLSearchParams({ repo, head, screen: String(screen), side })}`
}

/** Boxes over one picture, in its own pixels, and its size to place them by. */
export type Marks = { regions: Region[]; width: number; height: number }
/** What to box on each picture of a pair. */
export type Difference = { before: Marks; after: Marks }

/**
 * Where two pictures of a screen differ: on the after picture, what changed or was added; on the
 * before picture, what a page that got smaller lost. Not a request to the API: the browser
 * compares two pictures it already has. It goes through the query cache only so that a pair is
 * compared once, however often its screen is opened.
 */
export function useDifference(before: string | null, after: string | null) {
  return useQuery({
    queryKey: ['difference', before, after],
    queryFn: async (): Promise<Difference> => {
      const [old, now] = await Promise.all([pixelsOf(before ?? ''), pixelsOf(after ?? '')])
      return {
        before: { regions: removedRegions(old, now), width: old.width, height: old.height },
        after: { regions: changedRegions(old, now), width: now.width, height: now.height },
      }
    },
    enabled: before !== null && after !== null,
    staleTime: Infinity,
  })
}

async function pixelsOf(url: string): Promise<ImageData> {
  const image = new Image()
  image.src = url
  await image.decode()
  const canvas = new OffscreenCanvas(image.naturalWidth, image.naturalHeight)
  const context = canvas.getContext('2d', { willReadFrequently: true })
  if (!context) throw new Error('This browser cannot read the pixels of a picture.')
  context.drawImage(image, 0, 0)
  return context.getImageData(0, 0, canvas.width, canvas.height)
}
