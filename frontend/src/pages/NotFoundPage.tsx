import { Compass } from 'lucide-react'
import { Link } from 'react-router'

import { buttonVariants } from '@/components/ui/button-variants'
import { useDocumentTitle } from '@/hooks/useDocumentTitle'

export default function NotFoundPage() {
  useDocumentTitle('Page not found')

  return (
    <main className="grid min-h-svh place-items-center px-4 text-center">
      <div className="flex flex-col items-center">
        <span className="grid size-12 place-items-center rounded-2xl bg-brand-50 text-brand-700 dark:bg-brand-950 dark:text-brand-300">
          <Compass className="size-6" aria-hidden />
        </span>
        <p className="mt-4 text-sm font-semibold text-brand-700 dark:text-brand-400">404</p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight">Page not found</h1>
        <p className="mt-2 text-muted">The page you are looking for does not exist.</p>
        <Link to="/" className={buttonVariants({ className: 'mt-6' })}>
          Back to FitPlanner
        </Link>
      </div>
    </main>
  )
}
