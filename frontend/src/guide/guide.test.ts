import { describe, expect, it } from 'vitest'

import { en } from '../text/en'
import { es } from '../text/es'
import { sourceUrl } from './sources'
import type { Block, Guide } from './types'

const LANGUAGES = { en, es }

/** A guide with its words taken out: what both languages must share. */
function skeleton(guide: Guide) {
  const bare = (block: Block): unknown => {
    switch (block.kind) {
      case 'roles':
        return [block.kind, block.roles.map((role) => role.actor)]
      case 'steps':
        return [block.kind, block.steps.map((step) => step.actor)]
      case 'flow':
        return [block.kind, block.nodes.map((node) => node.lit)]
      case 'fork':
        return [block.kind, block.paths.map((path) => path.lit)]
      case 'cards':
        return [block.kind, block.cards.map((card) => card.status)]
      case 'facts':
        return [block.kind, block.facts.length]
      case 'table':
        return [block.kind, block.head.length, block.rows.map((row) => row.length)]
      case 'list':
        return [block.kind, block.items.length]
      case 'note':
        return [block.kind, block.status]
      case 'details':
        return [block.kind, block.blocks.map(bare)]
      default:
        return [block.kind]
    }
  }
  return guide.chapters.map((chapter) => ({
    id: chapter.id,
    sources: chapter.sources,
    summary: chapter.summary.length,
    blocks: chapter.blocks.map(bare),
  }))
}

/** Every block of a guide, the folded ones included. */
function everyBlock(guide: Guide): Block[] {
  const open = (block: Block): Block[] =>
    block.kind === 'details' ? [block, ...block.blocks.flatMap(open)] : [block]
  return guide.chapters.flatMap((chapter) => chapter.blocks.flatMap(open))
}

/** Every sentence the guide says, as one text. */
function words(guide: Guide): string {
  const strings = (value: unknown): string[] =>
    typeof value === 'string'
      ? [value]
      : typeof value === 'object' && value !== null
        ? Object.values(value).flatMap(strings)
        : []
  return strings(guide).join('\n')
}

/** What the visor says outside the guide: the names of its buttons, screens and states. */
function labels(text: typeof en): Set<string> {
  const strings = (value: unknown): string[] =>
    typeof value === 'string'
      ? [value]
      : typeof value === 'object' && value !== null
        ? Object.values(value).flatMap(strings)
        : []
  const { guide: _guide, ...rest } = text
  return new Set(strings(rest))
}

// The files of the repository a chapter may give as a source, from the repository's root. Vite
// lists them when the tests start; nothing is read.
const FILES = new Set(
  Object.keys(
    import.meta.glob([
      '../../../*.{md,toml}',
      '../../../docs/**/*.{md,yml,ts}',
      '../../../spike/phase-0/*.md',
      '../../../scripts/*.sh',
      '../../../backend/src/naia/**/*.py',
      '../../../.agents/skills/*/SKILL.md',
      '../../../.github/workflows/*.yml',
      '../../e2e/*.ts',
      '../**/*.{ts,tsx,css}',
    ]),
  ).map((path) =>
    path.startsWith('../../../')
      ? path.slice('../../../'.length)
      : path.startsWith('../../')
        ? `frontend/${path.slice('../../'.length)}`
        : `frontend/src/${path.replace(/^(\.\.\/|\.\/)/, '')}`,
  ),
)

describe('the guide', () => {
  it('has the same chapters, blocks and sources in both languages', () => {
    expect(skeleton(es.guide)).toEqual(skeleton(en.guide))
  })

  it.each(Object.entries(LANGUAGES))(
    'opens every chapter with a short heading and three short points, in %s',
    (_, text) => {
      const wrong = text.guide.chapters.flatMap((chapter) => [
        ...(chapter.lead.length > 80 ? [`${chapter.id}: the heading is long`] : []),
        ...(chapter.summary.length === 3 ? [] : [`${chapter.id}: not three points`]),
        ...chapter.summary
          .filter((point) => point.length > 160 || !/^\p{Extended_Pictographic}\S* /u.test(point))
          .map((point) => `${chapter.id}: ${point}`),
      ])
      // Each point is short and opens with the picture of what it says, then a space.
      expect(wrong).toEqual([])
    },
  )

  it('gives each chapter an address of its own', () => {
    const ids = en.guide.chapters.map((chapter) => chapter.id)
    expect(new Set(ids).size).toBe(ids.length)
    for (const id of ids) expect(id).toMatch(/^[a-z][a-z-]*$/)
  })

  it.each(Object.entries(LANGUAGES))('says something in every part, in %s', (_, text) => {
    expect(text.guide.asOf).not.toBe('')
    for (const chapter of text.guide.chapters) {
      expect(chapter.title).not.toBe('')
      expect(chapter.lead).not.toBe('')
      expect(chapter.blocks.length).toBeGreaterThan(0)
    }
    expect(words(text.guide)).not.toMatch(/\bTODO\b|\bTBD\b/)
  })

  it('says where each chapter can be checked: a file of the repository, or a pull request', () => {
    expect(FILES.has('AGENTS.md')).toBe(true)
    const unknown = en.guide.chapters.flatMap((chapter) =>
      chapter.sources
        .filter((source) => !/^pull\/\d+$/.test(source) && !FILES.has(source))
        .map((source) => `${chapter.id}: ${source}`),
    )
    expect(unknown).toEqual([])
    const without = en.guide.chapters.filter((chapter) => chapter.sources.length === 0)
    expect(without.map((chapter) => chapter.id)).toEqual([])
  })

  it('links a source to its page on GitHub', () => {
    expect(sourceUrl('docs/plan.md')).toBe('https://github.com/ebotiab/naia/blob/main/docs/plan.md')
    expect(sourceUrl('pull/8')).toBe('https://github.com/ebotiab/naia/pull/8')
  })

  it.each(Object.entries(LANGUAGES))(
    'names the board’s six states as the board does, in %s',
    (_, text) => {
      const flows = everyBlock(text.guide).filter((block) => block.kind === 'flow')
      const titles = flows.map((flow) => flow.nodes.map((node) => node.title))
      expect(titles).toContainEqual(Object.values(text.states))
    },
  )

  it.each(Object.entries(LANGUAGES))(
    'tells why a task needs the owner in the cards’ own words, in %s',
    (_, text) => {
      const said = words(text.guide)
      for (const reason of Object.values(text.reasons)) expect(said).toContain(reason.what)
    },
  )

  // A button or a screen named in the guide is written between “ ” (« » in Spanish), exactly as
  // the visor says it: a label that changes must change here too.
  it.each([
    ['en', en, /“([^”]+)”/g],
    ['es', es, /«([^»]+)»/g],
  ] as const)('quotes the visor’s buttons and screens as they are, in %s', (_, text, quoted) => {
    const known = labels(text)
    const named = [...words(text.guide).matchAll(quoted)].map((match) => match[1])
    expect(named.length).toBeGreaterThan(10)
    expect(named.filter((label) => !known.has(label ?? ''))).toEqual([])
  })

  // What the owner can open or be told is described here under its own name: a new screen, or a
  // new status of a session, that the guide does not mention fails this test (AGENTS.md).
  it.each([
    ['en', en, /“([^”]+)”/g],
    ['es', es, /«([^»]+)»/g],
  ] as const)(
    'names every screen of the frame and every status of a session, in %s',
    (_, text, quoted) => {
      const named = new Set([...words(text.guide).matchAll(quoted)].map((match) => match[1]))
      const shown = [
        text.navNeedsYou,
        text.navBoard,
        text.navSessions,
        text.navGuide,
        text.ask,
        ...Object.values(text.sessionStatus),
      ]
      expect(shown.filter((label) => !named.has(label))).toEqual([])
    },
  )

  it('marks what is planned as planned, and says what cannot be done', () => {
    const marks = everyBlock(en.guide).flatMap((block) =>
      block.kind === 'note'
        ? [block.status]
        : block.kind === 'cards'
          ? block.cards.map((card) => card.status)
          : [],
    )
    expect(marks).toContain('planned')
    expect(marks).toContain('limit')
    expect(marks).toContain('today')
  })
})
