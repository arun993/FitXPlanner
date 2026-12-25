import { cn } from '@/lib/cn'

export type ProgressTone = 'brand' | 'protein' | 'carbs' | 'fat' | 'fibre' | 'warning' | 'danger'

const TONES: Record<ProgressTone, string> = {
  brand: 'bg-brand-600 dark:bg-brand-500',
  protein: 'bg-protein',
  carbs: 'bg-carbs',
  fat: 'bg-fat',
  fibre: 'bg-fibre',
  warning: 'bg-amber-500',
  danger: 'bg-red-600 dark:bg-red-500',
}

interface ProgressBarProps {
  value: number
  max?: number
  /** Accessible name, also shown above the bar unless hideLabel is set. */
  label: string
  /** Human-readable value, e.g. "1,450 of 2,200 kcal". Read by screen readers too. */
  valueLabel?: string
  hideLabel?: boolean
  tone?: ProgressTone
  size?: 'sm' | 'md'
  className?: string
}

/** Horizontal meter. Values outside 0..max are clamped for the bar; say so in valueLabel. */
export function ProgressBar({
  value,
  max = 100,
  label,
  valueLabel,
  hideLabel = false,
  tone = 'brand',
  size = 'md',
  className,
}: ProgressBarProps) {
  const safeMax = max > 0 ? max : 1
  const clamped = Math.min(Math.max(Number.isFinite(value) ? value : 0, 0), safeMax)
  const percent = (clamped / safeMax) * 100

  return (
    <div className={className}>
      {!hideLabel && (
        <div className="mb-1.5 flex items-baseline justify-between gap-3 text-sm">
          <span className="font-medium">{label}</span>
          {valueLabel && <span className="text-muted tabular-nums">{valueLabel}</span>}
        </div>
      )}
      <div
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={safeMax}
        aria-valuenow={clamped}
        aria-valuetext={valueLabel}
        className={cn(
          'overflow-hidden rounded-full bg-surface-muted',
          size === 'sm' ? 'h-1.5' : 'h-2.5',
        )}
      >
        <div
          className={cn(
            'h-full rounded-full transition-[width] duration-500 ease-out',
            TONES[tone],
          )}
          style={{ width: `${percent}%` }}
        />
      </div>
    </div>
  )
}
