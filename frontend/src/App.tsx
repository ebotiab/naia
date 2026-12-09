import { Link, Route, Routes } from 'react-router'

import { MessageList } from './messages/MessageList'
import { MessagePage } from './messages/MessagePage'
import { NotFound } from './NotFound'

// The frame around every screen and the table of screens: one <Route> per address. A screen is a
// component in its own file (src/<feature>/…) that reads its data with $api.useQuery
// (src/api/client.ts).
export function App() {
  return (
    <>
      <header>
        <Link to="/">{document.title}</Link>
      </header>
      <main>
        <Routes>
          <Route index element={<MessageList />} />
          <Route path="messages/:id" element={<MessagePage />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
    </>
  )
}
