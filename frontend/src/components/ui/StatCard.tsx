import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'

import { Card } from '@/components/ui/Card'
import { Skeleton } from '@/components/ui/Skeleton'
import { cn } from '@/lib/cn'

export type StatTone = 'brand' | 'protein' | 'carbs' | 'fat' | 'neutral'

const ICON_TONES: Record<StatTone, string> = {
  brand: 'bg-brand-50 text-brand-700 dark:bg-brand-950 dark:text-brand-300',
  protein: 'bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-blue-300',
  carbs: 'bg-amber-50 text-amber-700 dark:bg-amber-950 dark:text-amber-300',
  fat: 'bg-red-50 text-red-700 dark:bg-red-950 dark:text-red-300',
  neutral: 'bg-surface-muted text-muted',
}

interface StatCardProps {
  label: string
  value: ReactNode
  unit?: string
  icon?: LucideIcon
  tone?: StatTone
  /** One line of context under the value, e.g. "Estimate, Mifflin-St Jeor". */
  hint?: ReactNode
  loading?: boolean
  /** Extra content below, such as a ProgressBar. */
  children?: ReactNode
  className?: string
}

/** A single metric with its label, unit and optional context. */
export function StatCard({
  label,
  value,
  unit,
  icon: Icon,
  tone = 'brand',
  hint,
  loading = false,
  children,
  className,
}: StatCardProps) {
  return (
    <Card className={cn('p-5', className)} aria-busy={loading || undefined}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-sm font-medium text-muted">{label}</p>
          <div className="mt-2 flex items-baseline gap-1">
            {loading ? (
              <Skeleton className="h-8 w-24" />
            ) : (
              <>
                <span className="text-2xl font-semibold tracking-tight tabular-nums">{value}</span>
                {unit && <span className="text-sm font-medium text-muted">{unit}</span>}
              </>
            )}
          </div>
        </div>
        {Icon && (
          <span
            className={cn('grid size-10 shrink-0 place-items-center rounded-xl', ICON_TONES[tone])}
          >
            <Icon className="size-5" aria-hidden />
          </span>
        )}
      </div>
      {hint && <div className="mt-3 text-xs text-muted">{hint}</div>}
      {children && <div className="mt-4">{children}</div>}
    </Card>
  )
}
