import { cn } from '@/lib/cn'
import { energySplit, NUTRIENT_ROWS } from '@/lib/foods'
import { formatNumber } from '@/lib/format'
import type { NutrientAmounts } from '@/types/api'

const SPLIT = [
  { key: 'protein', label: 'Protein', swatch: 'bg-protein' },
  { key: 'carbs', label: 'Carbohydrates', swatch: 'bg-carbs' },
  { key: 'fat', label: 'Fat', swatch: 'bg-fat' },
] as const

/** Share of energy from protein, carbohydrate and fat, as a bar with a text legend. */
export function EnergySplit({
  amounts,
  className,
}: {
  amounts: Pick<NutrientAmounts, 'protein_g' | 'carbs_g' | 'fat_g'>
  className?: string
}) {
  const split = energySplit(amounts)
  if (!split) return null
  return (
    <div className={className}>
      <div aria-hidden className="flex h-2.5 overflow-hidden rounded-full bg-surface-muted">
        {SPLIT.map((part) => (
          <div key={part.key} className={part.swatch} style={{ width: `${split[part.key]}%` }} />
        ))}
      </div>
      <p className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted">
        <span className="sr-only">Energy from:</span>
        {SPLIT.map((part) => (
          <span key={part.key} className="inline-flex items-center gap-1.5">
            <span aria-hidden className={cn('size-2 rounded-full', part.swatch)} />
            {part.label} {split[part.key]}%
          </span>
        ))}
      </p>
    </div>
  )
}

interface NutrientListProps {
  amounts: NutrientAmounts
  /** Optional nutrients that some foods in a total do not list. */
  incomplete?: readonly string[]
  /** Leave out the energy row (when it is shown larger elsewhere). */
  hideEnergy?: boolean
  label: string
  className?: string
}

/** Every nutrient FitPlanner stores, with "Not listed" where the source has no value. */
export function NutrientList({
  amounts,
  incomplete = [],
  hideEnergy = false,
  label,
  className,
}: NutrientListProps) {
  const rows = NUTRIENT_ROWS.filter((row) => !(hideEnergy && row.key === 'kcal'))
  return (
    <dl aria-label={label} className={cn('divide-y divide-border text-sm', className)}>
      {rows.map((row) => {
        const value = amounts[row.key]
        const partial = incomplete.includes(row.key)
        return (
          <div key={row.key} className="flex items-baseline justify-between gap-4 py-1.5">
            <dt className={cn(row.optional && 'text-muted')}>{row.label}</dt>
            <dd className="font-medium tabular-nums">
              {value === null ? (
                <span className="font-normal text-muted">Not listed</span>
              ) : (
                <>
                  {partial && <span className="font-normal text-muted">at least </span>}
                  {formatNumber(value, row.unit === 'kcal' ? 0 : 1)} {row.unit}
                </>
              )}
            </dd>
          </div>
        )
      })}
    </dl>
  )
}
