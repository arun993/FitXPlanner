import { Inbox, type LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'

import { cn } from '@/lib/cn'

interface EmptyStateProps {
  icon?: LucideIcon
  title: string
  description?: ReactNode
  /** Buttons or links that help the user get started. */
  action?: ReactNode
  children?: ReactNode
  /** Heading level: h2 directly under a page title, h3 inside a titled card. */
  as?: 'h2' | 'h3'
  className?: string
}

/** Shown when there is nothing to display yet, with a hint about what to do next. */
export function EmptyState({
  icon: Icon = Inbox,
  title,
  description,
  action,
  children,
  as: Heading = 'h2',
  className,
}: EmptyStateProps) {
  return (
    <div className={cn('flex flex-col items-center px-6 py-12 text-center', className)}>
      <span className="grid size-12 place-items-center rounded-2xl bg-brand-50 text-brand-700 dark:bg-brand-950 dark:text-brand-300">
        <Icon className="size-6" aria-hidden />
      </span>
      <Heading className="mt-4 text-base font-semibold tracking-tight">{title}</Heading>
      {description && <p className="mt-1.5 max-w-md text-sm text-muted">{description}</p>}
      {children && <div className="mt-5 w-full max-w-md">{children}</div>}
      {action && <div className="mt-6 flex flex-wrap justify-center gap-2">{action}</div>}
    </div>
  )
}
