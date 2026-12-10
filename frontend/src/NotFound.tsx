import { Link } from 'react-router'

import { useText } from './text/useText.ts'

/** The screen for an address no <Route> in src/App.tsx matches. */
export function NotFound() {
  const { text } = useText()
  return (
    <div className="max-w-2xl pt-10">
      <h1 className="text-3xl font-semibold tracking-tight">{text.notFound}</h1>
      <p className="mt-4">
        <Link to="/" className="font-medium underline underline-offset-4">
          {text.backHome}
        </Link>
      </p>
    </div>
  )
}
