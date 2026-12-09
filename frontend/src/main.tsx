import { QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router'

import { queryClient } from './api/queryClient'
import { App } from './App'
import './index.css'
import { startTelemetry } from './telemetry'
import { LanguageProvider } from './text/LanguageProvider'

startTelemetry()

const root = document.getElementById('root')
if (!root) throw new Error('Missing #root element')

createRoot(root).render(
  <StrictMode>
    {/* The cache of what the API answered (src/api/queryClient.ts) and the address bar. */}
    <QueryClientProvider client={queryClient}>
      <LanguageProvider>
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </LanguageProvider>
    </QueryClientProvider>
  </StrictMode>,
)
