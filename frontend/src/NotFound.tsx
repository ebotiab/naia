import { Link } from 'react-router'

import { text } from './text'

/** The screen for an address no <Route> in src/App.tsx matches. */
export function NotFound() {
  return (
    <>
      <h1>{text.notFound}</h1>
      <p>
        <Link to="/">{text.backHome}</Link>
      </p>
    </>
  )
}
