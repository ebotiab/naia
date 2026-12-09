import { useText } from '../text/useText.ts'

/** What waits for the owner. */
export function NeedsYou() {
  const { text } = useText()
  return <h1>{text.navNeedsYou}</h1>
}
