// The shape of the guide ("How it works"): chapters made of blocks. The words live in
// src/text/guide.en.ts and guide.es.ts, one object of this shape per language; Blocks.tsx draws
// each kind of block. Both languages must have the same skeleton (guide.test.ts): the same
// chapters, the same blocks in the same order, the same sources. Only the words differ.
//
// A string may hold `code` between backticks: Blocks.tsx sets it in a fixed-width face.

/** Who does a step. `you` is the owner, and is drawn lit: it is his turn. */
export type Actor = 'you' | 'naia' | 'github' | 'claude'

/**
 * How true a statement is today: it works (`today`), it is planned and not built (`planned`), or
 * it is something NaIA cannot do today (`limit`). Nothing planned is written without its mark.
 */
export type Status = 'today' | 'planned' | 'limit'

export type Step = { actor: Actor; title: string; text: string }
/** `lit`: this one is the owner's, or waits for him. */
export type Node = { title: string; text: string; lit: boolean }
export type Path = { when: string; then: string; lit: boolean }
export type Card = { title: string; text: string; status: Status | null }
export type Fact = { value: string; label: string; text: string }

export type Block =
  | { kind: 'text'; text: string }
  | { kind: 'heading'; text: string }
  /** Who does what, side by side. */
  | { kind: 'roles'; roles: Step[] }
  /** What happens, in order, and who does each thing. */
  | { kind: 'steps'; steps: Step[] }
  /** Stages something travels through, joined by arrows. */
  | { kind: 'flow'; nodes: Node[] }
  /** One question and where each answer leads. */
  | { kind: 'fork'; question: string; paths: Path[] }
  | { kind: 'cards'; cards: Card[] }
  /** Numbers that were measured, large. */
  | { kind: 'facts'; facts: Fact[] }
  /** The first column names the row. */
  | { kind: 'table'; head: string[]; rows: string[][] }
  | { kind: 'list'; items: string[] }
  | { kind: 'note'; status: Status; text: string }
  /** The owner's own projects, read from NaIA as it runs: which can start sessions. */
  | { kind: 'projects'; canAsk: string; boardOnly: string; none: string }
  /** The detail, folded until asked for. */
  | { kind: 'details'; summary: string; blocks: Block[] }

export type Chapter = {
  /** Its address, /how/<id>: the same in every language. */
  id: string
  /** Its name in the list of chapters. */
  title: string
  /** The conclusion, in one sentence: the chapter's heading. */
  lead: string
  /**
   * The chapter in three short points, shown in a box under the heading, each opening with one
   * emoji that pictures it. Someone who reads only these knows what the chapter says; the blocks
   * below are for whoever wants more.
   */
  summary: string[]
  blocks: Block[]
  /**
   * Where each statement can be checked: files of this repository, from its root, or `pull/<n>`
   * for the description of one of its pull requests.
   */
  sources: string[]
}

export type Guide = {
  /** The day the guide was last checked against the code, as a sentence. */
  asOf: string
  chapters: Chapter[]
}
