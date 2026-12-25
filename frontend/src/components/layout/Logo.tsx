import { Leaf } from 'lucide-react'

import { cn } from '@/lib/cn'

interface LogoProps {
  /** Mark only (collapsed sidebar); the name stays available to screen readers. */
  compact?: boolean
  /** White wordmark for dark brand backgrounds. */
  inverted?: boolean
  className?: string
}

export function Logo({ compact = false, inverted = false, className }: LogoProps) {
  return (
    <span className={cn('inline-flex items-center gap-2.5', className)}>
      <span
        className={cn(
          'grid size-9 shrink-0 place-items-center rounded-xl shadow-sm',
          inverted ? 'bg-white/15 text-white ring-1 ring-white/25' : 'bg-brand-600 text-white',
        )}
      >
        <Leaf className="size-5" aria-hidden />
      </span>
      {compact ? (
        <span className="sr-only">FitPlanner</span>
      ) : (
        <span className="text-lg font-semibold tracking-tight">
          Fit
          <span className={inverted ? 'text-brand-200' : 'text-brand-700 dark:text-brand-400'}>
            Planner
          </span>
        </span>
      )}
    </span>
  )
}
