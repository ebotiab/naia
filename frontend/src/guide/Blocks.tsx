import type { ReactNode } from 'react'

import { useOverview } from '../overview/useOverview'
import { useText } from '../text/useText.ts'
import type { Actor, Block, Card, Fact, Node, Path, Status, Step } from './types'

// How each kind of block of the guide is drawn (src/guide/types.ts). The drawings are made of the
// visor's own pieces, boxes and text, so they follow the language, the width and the dark theme.
// One rule from src/index.css holds here too: the warm colour, `beacon`, marks what is the
// owner's to do, and nothing else.

const surface = 'border-shoal bg-white dark:border-trench dark:bg-reef'
const quiet = 'text-tide dark:text-haze'
const litBox = 'border-beacon bg-beacon/15 dark:bg-beacon/10'

/** A string of the guide, with what stands between backticks set as code. */
function rich(text: string): ReactNode {
  return text.split('`').map((part, index) =>
    index % 2 === 1 ? (
      // The parts of one sentence never change places: their position names them.
      // oxlint-disable-next-line react/no-array-index-key
      <code
        key={index}
        className="rounded bg-shoal/60 px-1 py-0.5 text-[0.9em] sm:whitespace-nowrap dark:bg-trench"
      >
        {part}
      </code>
    ) : (
      part
    ),
  )
}

/** The dot that says "this one is yours". */
function Light() {
  return <span aria-hidden="true" className="size-2.5 shrink-0 rounded-full bg-beacon" />
}

const chip: Record<Actor, string> = {
  you: 'bg-beacon text-ink',
  naia: 'bg-ink text-foam dark:bg-mist dark:text-deep',
  github: 'border border-tide text-ink dark:border-haze dark:text-mist',
  claude: 'bg-shoal text-ink dark:bg-trench dark:text-mist',
}

function Who({ actor }: { actor: Actor }) {
  const { text } = useText()
  return (
    <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${chip[actor]}`}>
      {text.guideActors[actor]}
    </span>
  )
}

const mark: Record<Status, string> = {
  today: 'bg-kelp',
  planned: 'border-2 border-dashed border-tide dark:border-haze',
  limit: 'bg-coral',
}

/** Whether something works today, is only planned, or cannot be done. */
export function StatusMark({ status }: { status: Status }) {
  const { text } = useText()
  return (
    <span className="inline-flex items-center gap-2 text-sm font-semibold">
      <span aria-hidden="true" className={`size-2.5 shrink-0 rounded-full ${mark[status]}`} />
      {text.guideStatus[status]}
    </span>
  )
}

const frame: Record<Status, string> = {
  today: 'border-kelp/50',
  planned: 'border-dashed border-tide dark:border-haze',
  limit: 'border-coral/50',
}

function Roles({ roles }: { roles: Step[] }) {
  return (
    <ul className="mt-6 grid gap-3 sm:grid-cols-2">
      {roles.map((role) => (
        <li
          key={role.title}
          className={`rounded-2xl border p-5 ${role.actor === 'you' ? litBox : surface}`}
        >
          <Who actor={role.actor} />
          <p className="mt-3 text-lg font-semibold">{role.title}</p>
          <p className={`mt-1 ${quiet}`}>{rich(role.text)}</p>
        </li>
      ))}
    </ul>
  )
}

function Steps({ steps }: { steps: Step[] }) {
  return (
    <ol className="mt-6">
      {steps.map((step, index) => (
        <li key={step.title} className="grid grid-cols-[2.25rem_minmax(0,1fr)] gap-x-4">
          <div className="flex flex-col items-center">
            <span
              className={`flex size-9 shrink-0 items-center justify-center rounded-full text-sm font-semibold ${
                step.actor === 'you'
                  ? 'bg-beacon text-ink'
                  : 'border-2 border-shoal bg-white dark:border-trench dark:bg-reef'
              }`}
            >
              {index + 1}
            </span>
            {index < steps.length - 1 && (
              <span aria-hidden="true" className="w-0.5 flex-1 bg-shoal dark:bg-trench" />
            )}
          </div>
          <div className="pb-7">
            <p className="flex min-h-9 flex-wrap items-center gap-x-2.5 gap-y-1">
              <Who actor={step.actor} />
              <span className="text-lg font-semibold">{step.title}</span>
            </p>
            <p className={`mt-1 ${quiet}`}>{rich(step.text)}</p>
          </div>
        </li>
      ))}
    </ol>
  )
}

function Flow({ nodes }: { nodes: Node[] }) {
  return (
    <ol
      className={`mt-6 grid gap-x-1 gap-y-1 sm:gap-y-3 ${nodes.length % 3 === 0 ? 'sm:grid-cols-3' : 'sm:grid-cols-2 lg:grid-cols-4'}`}
    >
      {nodes.map((node, index) => (
        <li key={node.title} className="flex flex-col items-stretch gap-1 sm:flex-row">
          <div className={`flex-1 rounded-2xl border p-4 ${node.lit ? litBox : surface}`}>
            <p className="flex items-center gap-2 font-semibold">
              {node.lit && <Light />}
              {node.title}
            </p>
            <p className={`mt-1 text-sm ${quiet}`}>{rich(node.text)}</p>
          </div>
          {index < nodes.length - 1 && (
            <span aria-hidden="true" className={`self-center ${quiet}`}>
              <span className="sm:hidden">↓</span>
              <span className="hidden sm:inline">→</span>
            </span>
          )}
        </li>
      ))}
    </ol>
  )
}

const columns: Record<number, string> = {
  2: 'sm:grid-cols-2',
  3: 'sm:grid-cols-3',
  4: 'sm:grid-cols-2',
}

function Fork({ question, paths }: { question: string; paths: Path[] }) {
  return (
    <div className="mt-6">
      <p className="rounded-2xl bg-ink px-5 py-4 text-lg font-semibold text-balance text-foam dark:bg-mist dark:text-deep">
        {rich(question)}
      </p>
      <p aria-hidden="true" className={`py-1 text-center ${quiet}`}>
        ↓
      </p>
      <ul className={`grid gap-3 ${columns[paths.length] ?? ''}`}>
        {paths.map((path) => (
          <li key={path.when} className={`rounded-2xl border p-5 ${path.lit ? litBox : surface}`}>
            <p className={`text-sm font-medium ${quiet}`}>{rich(path.when)}</p>
            <p className="mt-2 flex items-baseline gap-2 font-semibold">
              {path.lit && <Light />}
              <span>{rich(path.then)}</span>
            </p>
          </li>
        ))}
      </ul>
    </div>
  )
}

function Cards({ cards }: { cards: Card[] }) {
  return (
    <ul
      className={`mt-6 grid gap-3 ${cards.length % 3 === 0 ? 'lg:grid-cols-3' : 'sm:grid-cols-2'}`}
    >
      {cards.map((card) => (
        <li
          key={card.title}
          className={`rounded-2xl border p-5 ${
            card.status === 'planned' ? 'border-dashed border-tide dark:border-haze' : surface
          }`}
        >
          {card.status && (
            <p className="mb-2">
              <StatusMark status={card.status} />
            </p>
          )}
          <p className="text-lg font-semibold">{rich(card.title)}</p>
          <p className={`mt-1 ${quiet}`}>{rich(card.text)}</p>
        </li>
      ))}
    </ul>
  )
}

function Facts({ facts }: { facts: Fact[] }) {
  return (
    <ul className="mt-6 grid gap-3 sm:grid-cols-3">
      {facts.map((fact) => (
        <li key={fact.label} className="rounded-2xl bg-shoal/50 p-5 dark:bg-reef">
          <p className="text-4xl font-semibold tracking-tight">{fact.value}</p>
          <p className="mt-2 font-semibold">{fact.label}</p>
          <p className={`mt-1 text-sm ${quiet}`}>{rich(fact.text)}</p>
        </li>
      ))}
    </ul>
  )
}

/** A table on a wide screen; on a narrow one, each row is a small card that names its cells. */
function Table({ head, rows }: { head: string[]; rows: string[][] }) {
  return (
    <>
      <table className="mt-6 hidden w-full border-collapse text-left sm:table">
        <thead>
          <tr className="border-b border-shoal dark:border-trench">
            {head.map((name) => (
              <th key={name} scope="col" className={`py-2 pr-4 text-sm font-medium ${quiet}`}>
                {name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row[0]} className="border-b border-shoal align-top dark:border-trench">
              {row.map((cell, index) =>
                index === 0 ? (
                  <th key={head[index]} scope="row" className="py-3 pr-4 font-semibold">
                    {rich(cell)}
                  </th>
                ) : (
                  <td key={head[index]} className="py-3 pr-4">
                    {rich(cell)}
                  </td>
                ),
              )}
            </tr>
          ))}
        </tbody>
      </table>
      <ul className="mt-6 grid gap-3 sm:hidden">
        {rows.map((row) => (
          <li key={row[0]} className={`rounded-2xl border p-4 ${surface}`}>
            <p className="font-semibold">{rich(row[0] ?? '')}</p>
            <dl className="mt-2 grid gap-2">
              {row.slice(1).map((cell, index) => (
                <div key={head[index + 1]}>
                  <dt className={`text-sm font-medium ${quiet}`}>{head[index + 1]}</dt>
                  <dd>{rich(cell)}</dd>
                </div>
              ))}
            </dl>
          </li>
        ))}
      </ul>
    </>
  )
}

function List({ items }: { items: string[] }) {
  return (
    <ul className="mt-4 grid gap-2">
      {items.map((item) => (
        <li key={item} className="grid grid-cols-[1rem_minmax(0,1fr)] gap-x-2">
          <span aria-hidden="true" className="mt-[0.65em] size-1.5 rounded-full bg-tide" />
          <span>{rich(item)}</span>
        </li>
      ))}
    </ul>
  )
}

function Note({ status, text }: { status: Status; text: string }) {
  return (
    <aside className={`mt-6 rounded-2xl border p-5 ${frame[status]}`}>
      <StatusMark status={status} />
      <p className="mt-2">{rich(text)}</p>
    </aside>
  )
}

/** The owner's projects as NaIA reads them right now: which can start sessions. */
function Projects({ block }: { block: Extract<Block, { kind: 'projects' }> }) {
  const { text } = useText()
  const overview = useOverview()
  if (overview.isPending) return <p className={`mt-6 ${quiet}`}>{text.loading}</p>
  // Read as the frame reads it: an answer that is no overview shows as no projects.
  const projects = overview.data?.projects ?? []
  if (projects.length === 0) return <p className={`mt-6 ${quiet}`}>{block.none}</p>
  return (
    <ul className="mt-6 grid gap-3 sm:grid-cols-2">
      {projects.map((project) => (
        <li key={project.repo} className={`rounded-2xl border p-5 ${surface}`}>
          <p className="text-lg font-semibold">{project.name}</p>
          <p className={`mt-1 flex items-baseline gap-2 ${quiet}`}>
            <span
              aria-hidden="true"
              className={`size-2.5 shrink-0 rounded-full ${project.can_ask ? mark.today : mark.planned}`}
            />
            {project.can_ask ? block.canAsk : block.boardOnly}
          </p>
        </li>
      ))}
    </ul>
  )
}

function BlockView({ block }: { block: Block }) {
  switch (block.kind) {
    case 'text':
      return <p className="mt-4 text-lg leading-relaxed">{rich(block.text)}</p>
    case 'heading':
      return <h2 className="mt-14 text-2xl font-semibold tracking-tight">{block.text}</h2>
    case 'roles':
      return <Roles roles={block.roles} />
    case 'steps':
      return <Steps steps={block.steps} />
    case 'flow':
      return <Flow nodes={block.nodes} />
    case 'fork':
      return <Fork question={block.question} paths={block.paths} />
    case 'cards':
      return <Cards cards={block.cards} />
    case 'facts':
      return <Facts facts={block.facts} />
    case 'table':
      return <Table head={block.head} rows={block.rows} />
    case 'list':
      return <List items={block.items} />
    case 'note':
      return <Note status={block.status} text={block.text} />
    case 'projects':
      return <Projects block={block} />
    case 'details':
      return (
        <details className="mt-6 rounded-2xl border border-shoal open:bg-white dark:border-trench dark:open:bg-reef">
          <summary className="px-5 py-4 font-semibold">{block.summary}</summary>
          <div className="px-5 pb-5 [&>*:first-child]:mt-0">
            <Blocks blocks={block.blocks} />
          </div>
        </details>
      )
  }
}

/** A chapter's blocks, in order. */
export function Blocks({ blocks }: { blocks: Block[] }) {
  return blocks.map((block, index) => (
    // A chapter's blocks never change places: their position names them.
    // oxlint-disable-next-line react/no-array-index-key
    <BlockView key={index} block={block} />
  ))
}
