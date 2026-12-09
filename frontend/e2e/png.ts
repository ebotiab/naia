import { crc32, deflateSync } from 'node:zlib'

import type { Page } from '@playwright/test'

import type { components } from '../src/api/schema.d.ts'

// What the tests of a change's screenshots need: pictures made here, and an answer for the route
// that serves them. mockApi (api.ts) answers in JSON only, so call `serveShots` after it: of two
// routes that match a request, Playwright asks the one added last.

export type ShotSet = components['schemas']['ShotSet']

/** A block of ink on the picture: where it starts and how large it is. */
export type Block = [x: number, y: number, width: number, height: number]

/** A white PNG of this size with `blocks` painted dark. */
export function png(width: number, height: number, blocks: Block[] = []): Buffer {
  const row = width * 4 + 1
  const pixels = Buffer.alloc(row * height, 255)
  // Every row starts with how it is filtered: 0, not at all.
  for (let y = 0; y < height; y++) pixels[y * row] = 0
  for (const [left, top, wide, high] of blocks) {
    for (let y = top; y < top + high; y++) {
      for (let x = left; x < left + wide; x++) pixels.set([16, 34, 46, 255], y * row + 1 + x * 4)
    }
  }
  const header = Buffer.alloc(13)
  header.writeUInt32BE(width, 0)
  header.writeUInt32BE(height, 4)
  header.set([8, 6, 0, 0, 0], 8) // 8 bits a channel, red green blue alpha, not interlaced
  return Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    chunk('IHDR', header),
    chunk('IDAT', deflateSync(pixels)),
    chunk('IEND', Buffer.alloc(0)),
  ])
}

function chunk(type: string, data: Buffer): Buffer {
  const body = Buffer.concat([Buffer.from(type, 'latin1'), data])
  const length = Buffer.alloc(4)
  length.writeUInt32BE(data.length)
  const sum = Buffer.alloc(4)
  sum.writeUInt32BE(crc32(body))
  return Buffer.concat([length, body, sum])
}

/**
 * Answers GET /api/shots/image from `pictures`, whose keys are `<screen>-<side>` ('0-before').
 * Returns the query of every picture the visor asked for.
 */
export async function serveShots(page: Page, pictures: Record<string, Buffer>) {
  const asked: string[] = []
  await page.route(
    (url) => url.pathname === '/api/shots/image',
    (route) => {
      const query = new URL(route.request().url()).searchParams
      asked.push(query.toString())
      const picture = pictures[`${query.get('screen')}-${query.get('side')}`]
      return picture
        ? route.fulfill({ body: picture, contentType: 'image/png' })
        : route.fulfill({ status: 404, json: { detail: 'NaIA does not hold this picture.' } })
    },
  )
  return asked
}
