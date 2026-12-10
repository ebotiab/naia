import { Route, Routes } from 'react-router'

import { Frame } from './Frame'
import { Guide } from './guide/Guide'
import { NotFound } from './NotFound'
import { Board } from './overview/Board'
import { NeedsYou } from './overview/NeedsYou'
import { Sessions } from './sessions/Sessions'

// The table of screens: one <Route> per address, inside the frame they share. The first two read
// the same data, useOverview (src/overview/useOverview.ts); the guide's chapters each have their
// own address under /how.
export function App() {
  return (
    <Frame>
      <Routes>
        <Route index element={<NeedsYou />} />
        <Route path="board" element={<Board />} />
        <Route path="sessions" element={<Sessions />} />
        <Route path="how" element={<Guide />} />
        <Route path="how/:chapter" element={<Guide />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Frame>
  )
}
