import { Route, Routes } from 'react-router'

import { Frame } from './Frame'
import { NotFound } from './NotFound'
import { Board } from './overview/Board'
import { NeedsYou } from './overview/NeedsYou'
import { Sessions } from './sessions/Sessions'

// The table of screens: one <Route> per address, inside the frame they share. Both screens read
// the same data, useOverview (src/overview/useOverview.ts).
export function App() {
  return (
    <Frame>
      <Routes>
        <Route index element={<NeedsYou />} />
        <Route path="board" element={<Board />} />
        <Route path="sessions" element={<Sessions />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Frame>
  )
}
