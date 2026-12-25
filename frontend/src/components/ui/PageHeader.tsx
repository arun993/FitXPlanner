import type { ReactNode } from 'react'

import { useDocumentTitle } from '@/hooks/useDocumentTitle'
import { cn } from '@/lib/cn'

interface PageHeaderProps {
  title: string
  description?: ReactNode
  /** Browser tab title when it differs from the heading (defaults to the heading). */
  documentTitle?: string
  /** Page-level actions, shown on the right on wide screens. */
  actions?: ReactNode
  className?: string
}

/** The page's single <h1>. The app layout focuses it after navigation for screen readers. */
export function PageHeader({
  title,
  description,
  documentTitle,
  actions,
  className,
}: PageHeaderProps) {
  useDocumentTitle(documentTitle ?? title)

  return (
    <div
      className={cn(
        'mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between lg:mb-8',
        className,
      )}
    >
      <div className="min-w-0">
        <h1
          tabIndex={-1}
          className="text-2xl font-semibold tracking-tight focus:outline-none sm:text-3xl"
        >
          {title}
        </h1>
        {description && (
          <p className="mt-1.5 max-w-2xl text-sm text-muted sm:text-base">{description}</p>
        )}
      </div>
      {actions && <div className="flex shrink-0 flex-wrap gap-2">{actions}</div>}
    </div>
  )
}
