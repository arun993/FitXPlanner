import type { LucideIcon } from 'lucide-react'
import type { ComponentProps } from 'react'

import { cn } from '@/lib/cn'

export type BadgeTone = 'neutral' | 'brand' | 'info' | 'warning' | 'danger'

const TONES: Record<BadgeTone, string> = {
  neutral: 'bg-surface-muted text-muted ring-border',
  brand:
    'bg-brand-50 text-brand-700 ring-brand-700/15 dark:bg-brand-950 dark:text-brand-300 dark:ring-brand-400/20',
  info: 'bg-sky-50 text-sky-700 ring-sky-700/15 dark:bg-sky-950 dark:text-sky-300 dark:ring-sky-400/20',
  warning:
    'bg-amber-50 text-amber-800 ring-amber-700/20 dark:bg-amber-950 dark:text-amber-300 dark:ring-amber-400/20',
  danger:
    'bg-red-50 text-red-700 ring-red-700/15 dark:bg-red-950 dark:text-red-300 dark:ring-red-400/20',
}

interface BadgeProps extends ComponentProps<'span'> {
  tone?: BadgeTone
  icon?: LucideIcon
}

export function Badge({ tone = 'neutral', icon: Icon, className, children, ...props }: BadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap ring-1 ring-inset',
        TONES[tone],
        className,
      )}
      {...props}
    >
      {Icon && <Icon className="size-3.5" aria-hidden />}
      {children}
    </span>
  )
}
