import type { Page } from '@playwright/test'

import { en } from '../src/text/en.ts'
import { es } from '../src/text/es.ts'
import { expect, mockApi, test } from './api.ts'
import { overview, project } from './overview.ts'

// The guide, "How it works": a chapter at a time, each at its own address, in both languages.
// What the chapters say is checked next to their words (src/guide/guide.test.ts).

const chapters = en.guide.chapters
const [first, second] = chapters
if (!first || !second) throw new Error('The guide needs chapters to test.')

async function open(page: Page, address: string) {
  await mockApi(page, { 'GET /api/overview': { json: overview([]) } })
  await page.goto(address)
}

/** Picks a chapter the way the screen offers it: a list on a wide screen, a folded one on a phone. */
async function choose(page: Page, chapter: { id: string; title: string }) {
  const folded = page.getByRole('combobox', { name: en.guideChapters })
  if (await folded.isVisible()) {
    await folded.selectOption(chapter.id)
  } else {
    await page
      .getByRole('navigation', { name: en.guideChapters, exact: true })
      .getByRole('link', { name: chapter.title })
      .click()
  }
}

test('the guide opens from the frame, on its first chapter', async ({ page }) => {
  await open(page, '/')
  await page.getByRole('navigation').getByRole('link', { name: en.navGuide }).click()
  await expect(page).toHaveURL('/how')
  await expect(page.getByRole('heading', { level: 1, name: first.lead })).toBeVisible()
  await expect(page.getByText(en.guideChapter(1, chapters.length))).toBeVisible()
})

test('every chapter opens from the list, at an address of its own', async ({ page }) => {
  await open(page, '/how')
  for (const chapter of chapters.toReversed()) {
    await choose(page, chapter)
    await expect(page).toHaveURL(`/how/${chapter.id}`)
    await expect(page.getByRole('heading', { level: 1, name: chapter.lead })).toBeVisible()
  }
})

test('a chapter’s address opens that chapter', async ({ page }) => {
  await open(page, `/how/${second.id}`)
  await expect(page.getByRole('heading', { level: 1, name: second.lead })).toBeVisible()
  // The frame's tab stays lit on every chapter.
  await expect(
    page.getByRole('navigation').getByRole('link', { name: en.navGuide }),
  ).toHaveAttribute('aria-current', 'page')
})

test('next and previous walk the chapters, from the first to the last', async ({ page }) => {
  await open(page, '/how')
  const turns = page.getByRole('navigation', { name: en.guideOtherChapters })
  await expect(turns.getByRole('link')).toHaveCount(1)
  for (const chapter of chapters.slice(1)) {
    await turns.getByRole('link', { name: en.guideNext }).click()
    await expect(page.getByRole('heading', { level: 1, name: chapter.lead })).toBeVisible()
  }
  await expect(turns.getByRole('link', { name: en.guideNext })).toHaveCount(0)
  await turns.getByRole('link', { name: en.guidePrevious }).click()
  await expect(page).toHaveURL(`/how/${chapters.at(-2)?.id}`)
})

test('the same chapter reads in Spanish once Spanish is chosen', async ({ page }) => {
  await open(page, `/how/${second.id}`)
  await page.getByRole('button', { name: 'ES', exact: true }).click()
  const same = es.guide.chapters.find((chapter) => chapter.id === second.id)
  await expect(page.getByRole('heading', { level: 1, name: same?.lead })).toBeVisible()
  await expect(page).toHaveURL(`/how/${second.id}`)
  await expect(page.getByText(es.guideChapter(2, chapters.length))).toBeVisible()
})

test('an address that is no chapter says so', async ({ page }) => {
  await open(page, '/how/nowhere')
  await expect(page.getByRole('heading', { name: en.notFound })).toBeVisible()
})

test('a chapter says where it can be checked, with links to the repository', async ({ page }) => {
  await open(page, '/how/request')
  await page.getByText(en.guideSources).click()
  await expect(page.getByRole('link', { name: 'backend/src/naia/ask.py' })).toHaveAttribute(
    'href',
    'https://github.com/ebotiab/naia/blob/main/backend/src/naia/ask.py',
  )
  await expect(page.getByRole('link', { name: en.guidePull(6) })).toHaveAttribute(
    'href',
    'https://github.com/ebotiab/naia/pull/6',
  )
})

test('the guide marks what is planned apart from what works today', async ({ page }) => {
  await open(page, '/how/models')
  const legend = page.getByRole('list', { name: en.guideLegend })
  await expect(legend.getByText(en.guideYourTurn)).toBeVisible()
  await expect(legend.getByText(en.guideStatus.planned)).toBeVisible()
  const planned = page
    .getByRole('listitem')
    .filter({ hasText: 'Agent, model and effort per launch' })
  await expect(planned.getByText(en.guideStatus.planned)).toBeVisible()
  const today = page.getByRole('listitem').filter({ hasText: 'Two agents write' })
  await expect(today.getByText(en.guideStatus.today)).toBeVisible()
})

test('the owner’s projects are shown as NaIA reads them', async ({ page }) => {
  await mockApi(page, {
    'GET /api/overview': {
      json: overview([project('naia', [], { can_ask: true }), project('enver', [])]),
    },
  })
  await page.goto('/how/projects')
  const block = en.guide.chapters
    .flatMap((chapter) => chapter.blocks)
    .find((each) => each.kind === 'projects')
  if (!block) throw new Error('The guide has no list of projects.')
  const card = (name: string) =>
    page.getByRole('listitem').filter({ has: page.getByText(name, { exact: true }) })
  await expect(card('naia')).toContainText(block.canAsk)
  await expect(card('enver')).toContainText(block.boardOnly)
})

test('with no project on the list, the chapter says so', async ({ page }) => {
  await open(page, '/how/projects')
  await expect(page.getByText('There is no project on your list yet.')).toBeVisible()
})

test('no chapter is wider than the screen, in either language', async ({ page }) => {
  await open(page, '/how')
  for (const language of ['EN', 'ES']) {
    await page.getByRole('button', { name: language, exact: true }).click()
    for (const chapter of chapters) {
      await page.goto(`/how/${chapter.id}`)
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
      // Every folded part open: a table inside one must fit too.
      await page.evaluate(() => {
        for (const folded of document.querySelectorAll('details')) folded.open = true
      })
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      )
      expect(overflow, `${chapter.id} in ${language}`).toBeLessThanOrEqual(0)
    }
  }
})

test('every chapter opens with its points in short, in both languages', async ({ page }) => {
  await open(page, `/how/${second.id}`)
  const box = page.getByRole('region', { name: en.guideSummary })
  await expect(box.getByRole('listitem')).toContainText(second.summary)
  await page.getByRole('button', { name: 'ES', exact: true }).click()
  const spanish = es.guide.chapters.find((chapter) => chapter.id === second.id)
  if (!spanish) throw new Error(`The Spanish guide has no chapter ${second.id}.`)
  await expect(
    page.getByRole('region', { name: es.guideSummary }).getByRole('listitem'),
  ).toContainText(spanish.summary)
})
