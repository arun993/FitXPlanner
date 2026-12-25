import type { ComponentProps, ReactNode } from 'react'

import { cn } from '@/lib/cn'

/** Rounded surface that groups related content. Compose with CardHeader and CardContent. */
export function Card({ className, ...props }: ComponentProps<'div'>) {
  return (
    <div
      className={cn('rounded-card border border-border bg-surface shadow-card', className)}
      {...props}
    />
  )
}

interface CardHeaderProps {
  title: ReactNode
  description?: ReactNode
  /** Buttons or links shown on the right of the title. */
  action?: ReactNode
  /** Heading level; use h3 when the card sits under a section heading. */
  as?: 'h2' | 'h3'
  className?: string
}

export function CardHeader({
  title,
  description,
  action,
  as: Heading = 'h2',
  className,
}: CardHeaderProps) {
  return (
    <div
      className={cn('flex items-start justify-between gap-4 px-5 pt-5 sm:px-6 sm:pt-6', className)}
    >
      <div className="min-w-0">
        <Heading className="text-base font-semibold tracking-tight">{title}</Heading>
        {description && <p className="mt-1 text-sm text-muted">{description}</p>}
      </div>
      {action && <div className="flex shrink-0 items-center gap-2">{action}</div>}
    </div>
  )
}

export function CardContent({ className, ...props }: ComponentProps<'div'>) {
  return <div className={cn('p-5 sm:p-6', className)} {...props} />
}
