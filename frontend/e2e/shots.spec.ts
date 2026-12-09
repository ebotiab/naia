import { en } from '../src/text/en.ts'
import { expect, mockApi, test } from './api.ts'
import { overview, project, task } from './overview.ts'
import { png, serveShots, type ShotSet } from './png.ts'

const HEAD = 'a'.repeat(40)
const PULL = 'https://github.com/ebotiab/naia-sandbox/pull/14'
const waiting = task({
  state: 'needs_you',
  reason: 'design',
  pull: { number: 14, url: PULL },
  head: HEAD,
  checks: [
    { name: 'Frontend', state: 'success' },
    { name: 'Design', state: 'pending' },
  ],
})
const board = { json: overview([project('naia-sandbox', [waiting])]) }

/** The home screen changed in one block, and the settings screen is new. */
const changes: ShotSet = {
  state: 'ready',
  screens: [
    { id: 0, name: 'home', view: 'desktop', status: 'changed' },
    { id: 1, name: 'settings', view: 'mobile', status: 'added' },
  ],
  same: 3,
}
const pictures = {
  '0-before': png(200, 120),
  '0-after': png(200, 120, [[40, 30, 20, 10]]),
  '1-after': png(100, 200),
}

test('the card of a visible change shows the screens that changed', async ({ page }) => {
  const asked: string[] = []
  await mockApi(page, {
    'GET /api/overview': board,
    'GET /api/shots': (request) => {
      asked.push(new URL(request.url()).search)
      return { json: changes }
    },
  })
  const loaded = await serveShots(page, pictures)
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card).toContainText(en.shotsChanged(2))
  await expect(card).toContainText(en.shotsSame(3))
  const home = card.getByRole('button', { name: en.seeScreen('home', 'desktop') })
  await expect(home.locator('img')).toHaveJSProperty('naturalWidth', 200)
  const settings = card.getByRole('button', { name: en.seeScreen('settings', 'mobile') })
  await expect(settings.locator('img')).toHaveJSProperty('naturalWidth', 100)
  expect(asked[0]).toBe(`?repo=ebotiab%2Fnaia-sandbox&head=${HEAD}`)
  // A thumbnail is the screen as it will be.
  expect(loaded).toContain(`repo=ebotiab%2Fnaia-sandbox&head=${HEAD}&screen=0&side=after`)
})

test('a project that sent no screenshots says so, and the change can still be approved', async ({
  page,
}) => {
  await mockApi(page, { 'GET /api/overview': board, 'GET /api/shots': { json: { state: 'none' } } })
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card).toContainText(en.noShots)
  await expect(card.getByRole('button', { name: en.approve })).toBeVisible()
})

test('screenshots with no difference say so', async ({ page }) => {
  const nothing: ShotSet = { state: 'ready', screens: [], same: 5 }
  await mockApi(page, { 'GET /api/overview': board, 'GET /api/shots': { json: nothing } })
  await page.goto('/')
  await expect(page.getByRole('article')).toContainText(en.shotsNoDifference)
})

test('screenshots that cannot be used say why, and the change can still be approved', async ({
  page,
}) => {
  const detail = 'The screenshots of this change cannot be used: a picture is too large.'
  await mockApi(page, {
    'GET /api/overview': board,
    'GET /api/shots': { status: 502, json: { detail } },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card.getByRole('alert')).toHaveText(detail)
  await expect(card.getByRole('button', { name: en.approve })).toBeVisible()
})

test('a task that waits for something else asks for no screenshots', async ({ page }) => {
  const blocked = task({ state: 'needs_you', reason: 'blocked' })
  const api = await mockApi(page, {
    'GET /api/overview': { json: overview([project('naia-sandbox', [blocked])]) },
  })
  await page.goto('/')
  await expect(page.getByRole('article')).toContainText(en.reasons.blocked.what)
  expect(api.requests.filter((request) => request.key === 'GET /api/shots')).toEqual([])
})

test('more screens than fit on the card are one press away', async ({ page }) => {
  const many: ShotSet = {
    state: 'ready',
    screens: [0, 1, 2, 3, 4, 5].map((id) => ({
      id,
      name: `screen ${id}`,
      view: 'desktop',
      status: 'added',
    })),
    same: 0,
  }
  await mockApi(page, { 'GET /api/overview': board, 'GET /api/shots': { json: many } })
  await serveShots(
    page,
    Object.fromEntries(many.screens.map((s) => [`${s.id}-after`, png(60, 40)])),
  )
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card.getByRole('button', { name: /^See before and after/ })).toHaveCount(4)
  await card.getByRole('button', { name: en.moreScreens(2) }).click()
  const viewer = page.getByRole('dialog')
  await expect(viewer.getByRole('img', { name: en.afterOf('screen 4', 'desktop') })).toBeVisible()
})

async function openViewer(page: import('@playwright/test').Page, overviewOf = board) {
  const api = await mockApi(page, {
    'GET /api/overview': overviewOf,
    'GET /api/shots': { json: changes },
    'GET /api/session': { json: { token: 'the-token' } },
    'POST /api/approve': { json: { merged: 'when_checks_pass' } },
  })
  await serveShots(page, pictures)
  await page.goto('/')
  await page
    .getByRole('article')
    .getByRole('button', { name: en.seeScreen('home', 'desktop') })
    .click()
  const viewer = page.getByRole('dialog')
  await expect(viewer).toBeVisible()
  return { api, viewer }
}

test('the viewer shows a screen before and after, side by side', async ({ page }) => {
  const { viewer } = await openViewer(page)
  await expect(viewer.getByRole('heading', { level: 2 })).toHaveText('Make the main heading green')
  const before = viewer.getByRole('img', { name: en.beforeOf('home', 'desktop') })
  const after = viewer.getByRole('img', { name: en.afterOf('home', 'desktop') })
  await expect(before).toHaveJSProperty('naturalWidth', 200)
  await expect(after).toHaveJSProperty('naturalWidth', 200)
  const [left, right] = [await before.boundingBox(), await after.boundingBox()]
  expect(left && right && left.x + left.width <= right.x).toBe(true)
  // Both are drawn at one size, so the eye compares like with like.
  expect(left?.width).toBeCloseTo(right?.width ?? 0, 0)
})

test('a long title never pushes the viewer wider than the window', async ({ page }) => {
  const long = task({
    ...waiting,
    title: 'Keep the next set in sight, and what comes after it '.repeat(6),
  })
  const { viewer } = await openViewer(page, { json: overview([project('naia-sandbox', [long])]) })
  // The title is cut short; the way out and the pictures stay where a person can reach them.
  await expect(viewer.getByRole('button', { name: en.close })).toBeInViewport()
  expect(await viewer.evaluate((dialog) => dialog.scrollWidth <= dialog.clientWidth)).toBe(true)
})

test('a new screen has only its after picture', async ({ page }) => {
  const { viewer } = await openViewer(page)
  const screens = viewer.getByRole('navigation', { name: en.screens })
  await expect(screens.getByRole('button')).toHaveCount(2)
  await expect(screens.getByRole('button', { name: /home/ })).toHaveAttribute(
    'aria-current',
    'true',
  )
  await screens.getByRole('button', { name: /settings/ }).click()
  await expect(screens.getByRole('button', { name: /settings/ })).toHaveAttribute(
    'aria-current',
    'true',
  )
  await expect(viewer.getByRole('img', { name: en.afterOf('settings', 'mobile') })).toBeVisible()
  await expect(viewer.getByRole('img', { name: en.beforeOf('settings', 'mobile') })).toHaveCount(0)
  await expect(viewer.getByText(en.screenStatus.added).last()).toBeVisible()
  // Nothing to compare: no way to compare is offered.
  await expect(viewer.getByRole('button', { name: en.oneAtATime })).toHaveCount(0)
})

test('one at a time shows the same place before and after, in turn', async ({ page }) => {
  const { viewer } = await openViewer(page)
  await viewer.getByRole('button', { name: en.oneAtATime }).click()
  const before = viewer.getByRole('img', { name: en.beforeOf('home', 'desktop') })
  const after = viewer.getByRole('img', { name: en.afterOf('home', 'desktop') })
  await expect(after).toBeVisible()
  await expect(before).toHaveCount(0)
  const place = await after.boundingBox()
  await viewer.getByRole('button', { name: en.before, exact: true }).click()
  await expect(before).toBeVisible()
  await expect(after).toHaveCount(0)
  expect(await before.boundingBox()).toEqual(place)
  await viewer.getByRole('button', { name: en.sideBySide }).click()
  await expect(before).toBeVisible()
  await expect(after).toBeVisible()
})

test('what changed is marked on the after picture, and the marks can be taken off', async ({
  page,
}) => {
  const { viewer } = await openViewer(page)
  await expect(viewer.getByText(en.marks(1))).toBeVisible()
  const mark = viewer.getByTestId('mark')
  await expect(mark).toHaveCount(1)
  const picture = await viewer
    .getByRole('img', { name: en.afterOf('home', 'desktop') })
    .boundingBox()
  const box = await mark.boundingBox()
  if (!picture || !box) throw new Error('The picture or its mark is not on screen.')
  // The block is at (40, 30) and 20 by 10, in a picture of 200 by 120; a mark leaves 6 around it.
  const scale = picture.width / 200
  expect(box.x - picture.x).toBeCloseTo(34 * scale, 0)
  expect(box.y - picture.y).toBeCloseTo(24 * scale, 0)
  expect(box.width).toBeCloseTo(32 * scale, 0)
  expect(box.height).toBeCloseTo(22 * scale, 0)

  await viewer.getByRole('checkbox', { name: en.markChanges }).uncheck()
  await expect(mark).toHaveCount(0)
  await expect(viewer.getByText(en.marks(1))).toBeHidden()
})

test('the change can be approved from the viewer, at the commit whose pictures it shows', async ({
  page,
}) => {
  const { api, viewer } = await openViewer(page)
  await viewer.getByRole('button', { name: en.approve }).click()
  await viewer.getByRole('button', { name: en.approveYes }).click()
  await expect.poll(() => api.sent('POST /api/approve')).toHaveLength(1)
  expect(api.sent('POST /api/approve')).toEqual([
    { repo: 'ebotiab/naia-sandbox', pull: 14, head: HEAD },
  ])
})

test('the viewer closes with its button and with Escape, and the card is still there', async ({
  page,
}) => {
  const { viewer } = await openViewer(page)
  await viewer.getByRole('button', { name: en.close }).click()
  await expect(viewer).toBeHidden()
  const home = page.getByRole('article').getByRole('button', {
    name: en.seeScreen('home', 'desktop'),
  })
  await home.click()
  await expect(viewer).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(viewer).toBeHidden()
  await expect(home).toBeVisible()
})

/** The viewer on one changed screen whose two pictures are these. */
async function compare(page: import('@playwright/test').Page, before: Buffer, after: Buffer) {
  const one: ShotSet = {
    state: 'ready',
    screens: [{ id: 0, name: 'home', view: 'desktop', status: 'changed' }],
    same: 0,
  }
  await mockApi(page, { 'GET /api/overview': board, 'GET /api/shots': { json: one } })
  await serveShots(page, { '0-before': before, '0-after': after })
  await page.goto('/')
  await page
    .getByRole('article')
    .getByRole('button', { name: en.seeScreen('home', 'desktop') })
    .click()
  return page.getByRole('dialog')
}

test('a page that got shorter has what it lost marked on the before picture', async ({ page }) => {
  const viewer = await compare(page, png(200, 160), png(200, 120))
  await expect(viewer.getByText(en.marks(1))).toBeVisible()
  const mark = viewer.getByTestId('mark')
  await expect(mark).toHaveCount(1)
  const before = await viewer
    .getByRole('img', { name: en.beforeOf('home', 'desktop') })
    .boundingBox()
  const box = await mark.boundingBox()
  if (!before || !box) throw new Error('The picture or its mark is not on screen.')
  // The last 40 of its 160 rows, across the whole picture.
  expect(box.x).toBeCloseTo(before.x, 0)
  expect(box.width).toBeCloseTo(before.width, 0)
  expect(box.y - before.y).toBeCloseTo(before.height * 0.75, 0)
  expect(box.height).toBeCloseTo(before.height * 0.25, 0)
})

test('a change far down a long page is brought into view once, and then the page stays put', async ({
  page,
}) => {
  const viewer = await compare(page, png(200, 3000), png(200, 3000, [[40, 2600, 20, 10]]))
  const mark = viewer.getByTestId('mark')
  await expect(mark).toBeInViewport()
  // The owner scrolls back up and takes the marks off and on: the page does not jump down again.
  const stage = viewer.getByTestId('stage')
  await stage.evaluate((area) => area.scrollTo(0, 0))
  const marks = viewer.getByRole('checkbox', { name: en.markChanges })
  await marks.uncheck()
  await marks.check()
  await expect(mark).toHaveCount(1)
  expect(await stage.evaluate((area) => area.scrollTop)).toBe(0)
})

test('the card says the screenshots are coming while NaIA brings them', async ({ page }) => {
  await mockApi(page, { 'GET /api/overview': board })
  await serveShots(page, pictures)
  await page.route(
    (url) => url.pathname === '/api/shots',
    async (route) => {
      await new Promise((done) => setTimeout(done, 1500))
      await route.fulfill({ json: changes })
    },
  )
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card).toContainText(en.loadingShots)
  await expect(card).toContainText(en.shotsChanged(2))
  await expect(card).not.toContainText(en.loadingShots)
})

test('screenshots already on the card stay when reading them again fails', async ({ page }) => {
  let down = false
  let failed = 0
  await mockApi(page, {
    'GET /api/overview': board,
    'GET /api/session': { json: { token: 'the-token' } },
    'POST /api/approve': () => {
      down = true
      return { status: 409, json: { detail: 'This change moved on.' } }
    },
    'GET /api/shots': () => {
      if (!down) return { json: changes }
      failed += 1
      return { status: 502, json: { detail: 'GitHub is down.' } }
    },
  })
  await serveShots(page, pictures)
  await page.goto('/')
  const card = page.getByRole('article')
  const home = card.getByRole('button', { name: en.seeScreen('home', 'desktop') })
  await expect(home).toBeVisible()
  // A refused approval makes the visor read everything again; this time the screenshots fail.
  await card.getByRole('button', { name: en.approve }).click()
  await card.getByRole('button', { name: en.approveYes }).click()
  await expect(card.getByText('This change moved on.')).toBeVisible()
  // It is tried twice (one more try after a 5xx) before the visor gives up.
  await expect.poll(() => failed, { timeout: 10_000 }).toBeGreaterThanOrEqual(2)
  await expect(home).toBeVisible()
  await expect(card.getByText('GitHub is down.')).toHaveCount(0)
})
