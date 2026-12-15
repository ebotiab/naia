import type { ReactNode } from 'react'

/** A string of the guide, with what stands between backticks set as code. */
export function rich(text: string): ReactNode {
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
