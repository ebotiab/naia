import { describe, expect, it } from 'vitest'

import { changedRegions, removedRegions, type Pixels } from './regions'

/** A picture of one colour, with the pixels `paint` names in another. */
function picture(width: number, height: number, paint: [x: number, y: number][] = []): Pixels {
  const data = new Uint8ClampedArray(width * height * 4).fill(255)
  for (const [x, y] of paint) data.set([0, 0, 0, 255], (y * width + x) * 4)
  return { data, width, height }
}

describe('changedRegions', () => {
  it('finds nothing in two pictures that are the same', () => {
    expect(changedRegions(picture(100, 100), picture(100, 100))).toEqual([])
  })

  it('puts a box with some room around one changed pixel', () => {
    expect(changedRegions(picture(100, 100), picture(100, 100, [[10, 20]]))).toEqual([
      { x: 4, y: 14, width: 13, height: 13 },
    ])
  })

  it('sees a change in the before picture too', () => {
    expect(changedRegions(picture(100, 100, [[10, 20]]), picture(100, 100))).toEqual([
      { x: 4, y: 14, width: 13, height: 13 },
    ])
  })

  it('sees a change in the alpha channel alone', () => {
    const after = picture(100, 100)
    after.data[(20 * 100 + 10) * 4 + 3] = 128
    expect(changedRegions(picture(100, 100), after)).toHaveLength(1)
  })

  it('joins changes that are a few rows apart into one box', () => {
    const after = picture(100, 100, [
      [10, 20],
      [60, 30],
    ])
    expect(changedRegions(picture(100, 100), after)).toEqual([
      { x: 4, y: 14, width: 63, height: 23 },
    ])
  })

  it('keeps changes that are far apart in boxes of their own, top first', () => {
    const after = picture(100, 100, [
      [60, 70],
      [10, 30],
    ])
    expect(changedRegions(picture(100, 100), after)).toEqual([
      { x: 4, y: 24, width: 13, height: 13 },
      { x: 54, y: 64, width: 13, height: 13 },
    ])
  })

  it('keeps a box inside the picture', () => {
    const after = picture(100, 100, [
      [0, 0],
      [99, 99],
    ])
    expect(changedRegions(picture(100, 100), after)).toEqual([
      { x: 0, y: 0, width: 7, height: 7 },
      { x: 93, y: 93, width: 7, height: 7 },
    ])
  })

  it('marks what a taller page added below', () => {
    expect(changedRegions(picture(100, 100), picture(100, 140))).toEqual([
      { x: 0, y: 94, width: 100, height: 46 },
    ])
  })

  it('marks what a wider page added at the side', () => {
    expect(changedRegions(picture(100, 30), picture(120, 30))).toEqual([
      { x: 94, y: 0, width: 26, height: 30 },
    ])
  })

  it('compares only what both have when the page got smaller', () => {
    expect(changedRegions(picture(100, 100), picture(80, 60))).toEqual([])
    expect(changedRegions(picture(100, 100), picture(80, 60, [[10, 20]]))).toEqual([
      { x: 4, y: 14, width: 13, height: 13 },
    ])
  })

  it('reads each row of the before picture by its own width', () => {
    // The same pixel is painted in both: with different widths it sits at different offsets.
    expect(changedRegions(picture(100, 60, [[10, 20]]), picture(80, 60, [[10, 20]]))).toEqual([])
  })
})

describe('removedRegions', () => {
  it('finds nothing when the page kept its size or grew', () => {
    expect(removedRegions(picture(100, 100), picture(100, 100))).toEqual([])
    expect(removedRegions(picture(100, 100), picture(120, 140))).toEqual([])
  })

  it('marks, on the before picture, what a shorter page lost below', () => {
    expect(removedRegions(picture(100, 140), picture(100, 100))).toEqual([
      { x: 0, y: 100, width: 100, height: 40 },
    ])
  })

  it('marks what a narrower page lost at the side', () => {
    expect(removedRegions(picture(120, 30), picture(100, 30))).toEqual([
      { x: 100, y: 0, width: 20, height: 30 },
    ])
  })

  it('marks both when the page got shorter and narrower', () => {
    expect(removedRegions(picture(120, 140), picture(100, 100))).toEqual([
      { x: 100, y: 0, width: 20, height: 100 },
      { x: 0, y: 100, width: 120, height: 40 },
    ])
  })
})
