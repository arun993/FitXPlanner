import { cn } from '@/lib/cn'
import { formatNumber } from '@/lib/format'
import type { MacroTargets } from '@/types/api'

const MACROS = [
  { key: 'protein', label: 'Protein', kcalPerGram: 4, swatch: 'bg-protein' },
  { key: 'carbs', label: 'Carbohydrates', kcalPerGram: 4, swatch: 'bg-carbs' },
  { key: 'fat', label: 'Fat', kcalPerGram: 9, swatch: 'bg-fat' },
] as const

interface MacroSplitProps {
  macros: MacroTargets
  /** Adds kcal per macro and the fibre row. */
  detailed?: boolean
  className?: string
}

/** Share of the calorie target from each macronutrient, as a bar and a legend. */
export function MacroSplit({ macros, detailed = false, className }: MacroSplitProps) {
  const rows = MACROS.map((macro) => ({
    ...macro,
    grams: macros[`${macro.key}_g`],
    percent: macros[`${macro.key}_pct`],
  }))

  return (
    <div className={className}>
      {/* The legend below carries the same information as text. */}
      <div aria-hidden className="flex h-3 overflow-hidden rounded-full bg-surface-muted">
        {rows.map((row) => (
          <div key={row.key} className={row.swatch} style={{ width: `${row.percent}%` }} />
        ))}
      </div>
      <dl
        aria-label="Macro targets"
        className={cn('mt-4 grid gap-3', detailed ? 'sm:grid-cols-2' : 'grid-cols-3')}
      >
        {rows.map((row) => (
          <div key={row.key} className="flex items-start gap-2">
            <span aria-hidden className={cn('mt-1.5 size-2.5 shrink-0 rounded-full', row.swatch)} />
            <div className="min-w-0">
              <dt className="text-xs text-muted">{row.label}</dt>
              <dd className="font-semibold tabular-nums">
                {formatNumber(row.grams)} g{' '}
                <span className="text-xs font-normal text-muted">
                  {row.percent}%{detailed && ` · ${formatNumber(row.grams * row.kcalPerGram)} kcal`}
                </span>
              </dd>
            </div>
          </div>
        ))}
        {detailed && (
          <div className="flex items-start gap-2">
            <span aria-hidden className="mt-1.5 size-2.5 shrink-0 rounded-full bg-fibre" />
            <div>
              <dt className="text-xs text-muted">Fibre</dt>
              <dd className="font-semibold tabular-nums">{formatNumber(macros.fibre_g)} g</dd>
            </div>
          </div>
        )}
      </dl>
    </div>
  )
}
