import { LoaderCircle } from 'lucide-react'

import { cn } from '@/lib/cn'

interface SpinnerProps {
  /** Announced to screen readers (role="status"); omit for purely decorative spinners. */
  label?: string
  className?: string
}

export function Spinner({ label, className }: SpinnerProps) {
  return (
    <span role={label ? 'status' : undefined} className="inline-flex">
      <LoaderCircle
        className={cn('size-5 animate-spin text-brand-600 dark:text-brand-400', className)}
        aria-hidden
      />
      {label && <span className="sr-only">{label}</span>}
    </span>
  )
}
