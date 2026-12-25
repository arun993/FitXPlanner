import { cn } from '@/lib/cn'

// WHO adult ranges, drawn on a 15 to 40 scale.
const SCALE_MIN = 15
const SCALE_MAX = 40
const BANDS = [
  { label: 'Under', from: SCALE_MIN, to: 18.5, colour: 'bg-sky-300 dark:bg-sky-700' },
  { label: 'Normal', from: 18.5, to: 25, colour: 'bg-brand-400 dark:bg-brand-600' },
  { label: 'Over', from: 25, to: 30, colour: 'bg-amber-300 dark:bg-amber-600' },
  { label: 'Obese', from: 30, to: SCALE_MAX, colour: 'bg-red-300 dark:bg-red-700' },
]

const position = (bmi: number) =>
  ((Math.min(Math.max(bmi, SCALE_MIN), SCALE_MAX) - SCALE_MIN) / (SCALE_MAX - SCALE_MIN)) * 100

/** Where a BMI falls in the WHO ranges. Decorative: the BMI card states the same in text. */
export function BmiScale({ bmi, className }: { bmi: number; className?: string }) {
  return (
    <div aria-hidden className={cn('pt-6', className)}>
      <div className="relative">
        <div className="flex h-2.5 overflow-hidden rounded-full">
          {BANDS.map((band) => (
            <div
              key={band.label}
              className={band.colour}
              style={{ width: `${((band.to - band.from) / (SCALE_MAX - SCALE_MIN)) * 100}%` }}
            />
          ))}
        </div>
        <div className="absolute -top-6 -translate-x-1/2" style={{ left: `${position(bmi)}%` }}>
          <span className="block rounded-md bg-foreground px-1.5 py-0.5 text-xs font-semibold text-background tabular-nums">
            {bmi.toFixed(1)}
          </span>
          <span className="mx-auto block h-2 w-0.5 bg-foreground" />
        </div>
      </div>
      <div className="mt-1.5 flex text-[11px] text-muted">
        {BANDS.map((band) => (
          <span
            key={band.label}
            className="text-center"
            style={{ width: `${((band.to - band.from) / (SCALE_MAX - SCALE_MIN)) * 100}%` }}
          >
            {band.label}
          </span>
        ))}
      </div>
    </div>
  )
}
