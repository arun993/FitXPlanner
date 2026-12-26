import { useId, useState } from 'react'
import { CartesianGrid, Line, LineChart, ReferenceLine, Tooltip, XAxis, YAxis } from 'recharts'

import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { Select } from '@/components/ui/Select'
import { cn } from '@/lib/cn'
import { fromLocalDate, mediumDate, shortDay, toLocalDate } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import {
  formatMetric,
  inRange,
  metric,
  METRICS,
  type ChartRange,
  type MetricKey,
} from '@/lib/progress'
import type { ProgressRecord } from '@/types/api'

const TICK = { fill: 'var(--color-muted)', fontSize: 12 }
const dayOf = (time: number) => shortDay(toLocalDate(new Date(time)))
const RANGES: { value: ChartRange; label: string }[] = [
  { value: '30', label: '30 days' },
  { value: '90', label: '90 days' },
  { value: 'all', label: 'All' },
]

interface ProgressChartProps {
  records: readonly ProgressRecord[]
  targetWeight: number | null
}

/** Weight, or one measurement, over time; the target weight as a dashed line. */
export function ProgressChart({ records, targetWeight }: ProgressChartProps) {
  const captionId = useId()
  const [chartRange, setChartRange] = useState<ChartRange>('90')
  const [key, setKey] = useState<MetricKey>('weight_kg')
  const shown = metric(key)
  const points = inRange(records, chartRange)
    .filter((record) => record[key] != null)
    .map((record) => ({
      date: record.recorded_on,
      // A time axis, so the gaps between check-ins show as they were.
      time: fromLocalDate(record.recorded_on).getTime(),
      value: record[key] as number,
    }))
  const first = points[0]
  const last = points.at(-1)
  const target = key === 'weight_kg' ? targetWeight : null

  const caption =
    first && last && points.length > 1
      ? `${shown.label} went from ${formatMetric(first.value, shown.unit)} on ${mediumDate(first.date)} to ${formatMetric(last.value, shown.unit)} on ${mediumDate(last.date)}.`
      : first
        ? `One ${shown.label.toLowerCase()} entry so far: ${formatMetric(first.value, shown.unit)} on ${mediumDate(first.date)}. Add another check-in to see a trend.`
        : `No ${shown.label.toLowerCase()} entries in this period.`

  return (
    <Card>
      <CardHeader title="Progress over time" description="From your check-ins." />
      <CardContent className="space-y-4 pt-3">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <Select
            label="Show"
            value={key}
            options={METRICS.map((m) => ({ value: m.key, label: m.label }))}
            onChange={(event) => setKey(event.target.value as MetricKey)}
            containerClassName="w-40"
          />
          <div
            role="group"
            aria-label="Period"
            className="inline-flex gap-1 rounded-xl bg-surface-muted p-1"
          >
            {RANGES.map((option) => (
              <button
                key={option.value}
                type="button"
                aria-pressed={chartRange === option.value}
                onClick={() => setChartRange(option.value)}
                className={cn(
                  'rounded-lg px-3 py-1.5 text-sm font-medium transition-colors',
                  chartRange === option.value
                    ? 'bg-surface text-foreground shadow-sm'
                    : 'text-muted hover:text-foreground',
                )}
              >
                {option.label}
              </button>
            ))}
          </div>
        </div>
        <figure aria-labelledby={captionId}>
          {points.length > 0 && (
            <div aria-hidden>
              <LineChart
                responsive
                style={{ width: '100%', height: 256 }}
                data={points}
                margin={{ top: 8, right: 12, bottom: 0, left: -8 }}
                accessibilityLayer={false}
              >
                <CartesianGrid vertical={false} stroke="var(--color-border)" />
                <XAxis
                  dataKey="time"
                  type="number"
                  scale="time"
                  domain={['dataMin', 'dataMax']}
                  tickFormatter={dayOf}
                  tick={TICK}
                  tickLine={false}
                  axisLine={false}
                  minTickGap={24}
                />
                <YAxis
                  domain={[
                    (low: number) => Math.floor(Math.min(low, target ?? low) - 1),
                    (high: number) => Math.ceil(Math.max(high, target ?? high) + 1),
                  ]}
                  tick={TICK}
                  tickLine={false}
                  axisLine={false}
                  width={44}
                  allowDecimals={false}
                />
                <Tooltip
                  formatter={(value) => [formatMetric(Number(value), shown.unit), shown.label]}
                  labelFormatter={(label) => mediumDate(toLocalDate(new Date(Number(label))))}
                  contentStyle={{
                    background: 'var(--color-surface)',
                    border: '1px solid var(--color-border)',
                    borderRadius: 8,
                    color: 'var(--color-foreground)',
                  }}
                />
                {target !== null && (
                  <ReferenceLine
                    y={target}
                    stroke="var(--color-brand-600)"
                    strokeDasharray="4 4"
                    label={{
                      value: `Target ${formatNumber(target)} kg`,
                      position: 'insideTopRight',
                      fill: 'var(--color-muted)',
                      fontSize: 12,
                    }}
                  />
                )}
                <Line
                  type="monotone"
                  dataKey="value"
                  stroke="var(--color-protein)"
                  strokeWidth={2}
                  dot={{ r: 3, fill: 'var(--color-protein)' }}
                  isAnimationActive={false}
                />
              </LineChart>
            </div>
          )}
          <figcaption id={captionId} className="mt-2 text-sm text-muted">
            {caption}
          </figcaption>
        </figure>
      </CardContent>
    </Card>
  )
}
