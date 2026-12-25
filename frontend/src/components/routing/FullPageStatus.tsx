import { CircleAlert, RefreshCw } from 'lucide-react'

import { Logo } from '@/components/layout/Logo'
import { Button } from '@/components/ui/Button'
import { Spinner } from '@/components/ui/Spinner'

export function FullPageLoader({ label = 'Loading FitPlanner' }: { label?: string }) {
  return (
    <main className="grid min-h-svh place-items-center px-4">
      <div className="flex flex-col items-center gap-5">
        <Logo />
        <Spinner label={label} className="size-6" />
      </div>
    </main>
  )
}

interface FullPageErrorProps {
  title?: string
  message: string
  onRetry?: () => void
  retryLabel?: string
}

export function FullPageError({
  title = 'Something went wrong',
  message,
  onRetry,
  retryLabel = 'Try again',
}: FullPageErrorProps) {
  return (
    <main className="grid min-h-svh place-items-center px-4 text-center">
      <div className="flex max-w-sm flex-col items-center">
        <span className="grid size-12 place-items-center rounded-2xl bg-red-50 text-red-600 dark:bg-red-950 dark:text-red-400">
          <CircleAlert className="size-6" aria-hidden />
        </span>
        <h1 className="mt-4 text-lg font-semibold tracking-tight">{title}</h1>
        <p role="alert" className="mt-1.5 text-sm text-muted">
          {message}
        </p>
        {onRetry && (
          <Button className="mt-6" variant="outline" icon={RefreshCw} onClick={onRetry}>
            {retryLabel}
          </Button>
        )}
      </div>
    </main>
  )
}
