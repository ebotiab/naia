import { useQuery } from '@tanstack/react-query'

import { $api } from '../api/client'
import type { components } from '../api/schema'
import { changedRegions, type Region } from '../lib/regions'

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

export type Marks = { regions: Region[]; width: number; height: number }

/**
 * Where the after picture differs from the before one, as boxes in the after picture's pixels.
 * Not a request to the API: the browser compares two pictures it already has. It goes through the
 * query cache only so that a pair is compared once, however often its screen is opened.
 */
export function useMarks(before: string | null, after: string | null) {
  return useQuery({
    queryKey: ['marks', before, after],
    queryFn: async (): Promise<Marks> => {
      const [old, now] = await Promise.all([pixelsOf(before ?? ''), pixelsOf(after ?? '')])
      return { regions: changedRegions(old, now), width: now.width, height: now.height }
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
