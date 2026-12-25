import { isRouteErrorResponse, useRouteError } from 'react-router'

import { FullPageError } from '@/components/routing/FullPageStatus'
import { useDocumentTitle } from '@/hooks/useDocumentTitle'
import NotFoundPage from '@/pages/NotFoundPage'

// Browsers word a failed dynamic import differently; all mean "this build's files are gone".
const STALE_BUILD_PATTERN =
  /dynamically imported module|importing a module script failed|error loading dynamically imported/i

/** Last-resort screen for errors thrown while rendering or loading a route. */
export default function RouteErrorPage() {
  const error = useRouteError()
  useDocumentTitle('Something went wrong')

  if (isRouteErrorResponse(error) && error.status === 404) return <NotFoundPage />

  // After a new deployment, old page chunks no longer exist on the server.
  const staleBuild = error instanceof Error && STALE_BUILD_PATTERN.test(error.message)

  return (
    <FullPageError
      title={staleBuild ? 'FitPlanner has been updated' : 'Something went wrong'}
      message={
        staleBuild
          ? 'Reload the page to load the latest version.'
          : 'An unexpected error stopped this page from loading. Reloading usually fixes it.'
      }
      retryLabel="Reload page"
      onRetry={() => window.location.reload()}
    />
  )
}
