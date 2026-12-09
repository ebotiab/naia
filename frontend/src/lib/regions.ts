// Where two pictures of one screen differ, as boxes to draw over the second one, so that a small
// change on a long page is found at a glance. The pictures come out the same every time when
// nothing changed (the project takes them that way), so any pixel that differs is a real change.

/** A picture's pixels as a canvas gives them: four numbers (red, green, blue, alpha) each. */
export type Pixels = { data: Uint8ClampedArray; width: number; height: number }
/** A box, in the pixels of the after picture. */
export type Region = { x: number; y: number; width: number; height: number }

/** Changed rows with up to this many unchanged rows between them are one box. */
export const GAP = 16
/** The room a box leaves around what changed. */
export const PAD = 6

/**
 * The boxes around what changed from `before` to `after`, top first. Changed rows that are close
 * make one box, as wide as what changed in them. Where the after picture is larger, what it added
 * is a change; where it is smaller, only what both have is compared.
 */
export function changedRegions(before: Pixels, after: Pixels): Region[] {
  const { width, height } = after
  const old = words(before)
  const now = words(after)
  const bothWide = Math.min(before.width, width)
  const bothHigh = Math.min(before.height, height)

  const bands: { top: number; bottom: number; left: number; right: number }[] = []
  for (let y = 0; y < height; y++) {
    let left = -1
    let right = -1
    if (y >= bothHigh) {
      left = 0
      right = width - 1
    } else {
      const oldRow = y * before.width
      const nowRow = y * width
      for (let x = 0; x < bothWide; x++) {
        if (old[oldRow + x] !== now[nowRow + x]) {
          if (left < 0) left = x
          right = x
        }
      }
      if (width > bothWide) {
        if (left < 0) left = bothWide
        right = width - 1
      }
    }
    if (left < 0) continue
    const last = bands.at(-1)
    if (last && y - last.bottom - 1 <= GAP) {
      last.bottom = y
      last.left = Math.min(last.left, left)
      last.right = Math.max(last.right, right)
    } else {
      bands.push({ top: y, bottom: y, left, right })
    }
  }

  return bands.map((band) => {
    const x = Math.max(0, band.left - PAD)
    const y = Math.max(0, band.top - PAD)
    return {
      x,
      y,
      width: Math.min(width, band.right + 1 + PAD) - x,
      height: Math.min(height, band.bottom + 1 + PAD) - y,
    }
  })
}

/**
 * What the before picture has and the after picture has no room for, as boxes in the before
 * picture's pixels: the strip at the side of a page that got narrower, then the strip below one
 * that got shorter. `changedRegions` cannot show these: there is nothing on the after picture to
 * box.
 */
export function removedRegions(before: Pixels, after: Pixels): Region[] {
  const regions: Region[] = []
  const kept = Math.min(before.height, after.height)
  if (before.width > after.width) {
    regions.push({ x: after.width, y: 0, width: before.width - after.width, height: kept })
  }
  if (before.height > after.height) {
    regions.push({ x: 0, y: kept, width: before.width, height: before.height - kept })
  }
  return regions
}

/** One number a pixel, so that two pixels are compared at once. */
function words(pixels: Pixels): Uint32Array {
  const { data } = pixels
  return new Uint32Array(data.buffer, data.byteOffset, data.byteLength >> 2)
}
