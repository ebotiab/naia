import { useText } from '../text/useText.ts'

/** Every task, by state. */
export function Board() {
  const { text } = useText()
  return <h1>{text.boardHeading}</h1>
}
