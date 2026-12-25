import { QueryClientProvider } from '@tanstack/react-query'
import { createBrowserRouter, Navigate } from 'react-router'
import { RouterProvider } from 'react-router/dom'

import { ThemeProvider } from '@/context/ThemeProvider'
import { queryClient } from '@/lib/queryClient'
import NotFoundPage from '@/pages/NotFoundPage'
import SystemStatusPage from '@/pages/SystemStatusPage'

// Phase 1 routes. Phase 2 adds the authenticated app shell and the ten sidebar sections.
const router = createBrowserRouter([
  { path: '/', element: <Navigate to="/status" replace /> },
  { path: '/status', element: <SystemStatusPage /> },
  { path: '*', element: <NotFoundPage /> },
])

export default function App() {
  return (
    <ThemeProvider>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </ThemeProvider>
  )
}
