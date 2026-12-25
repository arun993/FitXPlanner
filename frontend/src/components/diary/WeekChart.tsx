import { useQuery } from '@tanstack/react-query'
import { useId } from 'react'
import { Bar, BarChart, CartesianGrid, Cell, ReferenceLine, Tooltip, XAxis, YAxis } from 'recharts'

import { Alert } from '@/components/ui/Alert'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { Skeleton } from '@/components/ui/Skeleton'
import { addDays, daysBetween, longDay, shortDay, weekday } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { DIARY_QUERY_KEY } from '@/lib/queryKeys'
import { getDiarySummary } from '@/services/diary'
import type { LocalDate } from '@/types/api'

const TICK = { fill: 'var(--color-muted)', fontSize: 12 }

interface WeekChartProps {
  /** The day shown in the diary, highlighted. */
  date: LocalDate
  today: LocalDate
  onSelect: (date: LocalDate) => void
}

/** Calories on seven days against the calorie target: the last seven while the diary shows
 * one of them (so picking a day does not move the chart), else the week up to that day. */
export function WeekChart({ date, today, onSelect }: WeekChartProps) {
  const captionId = useId()
  const end = daysBetween(date, today) < 7 ? today : date
  const start = addDays(end, -6)
  const summary = useQuery({
    queryKey: [...DIARY_QUERY_KEY, 'summary', start, end],
    queryFn: ({ signal }) => getDiarySummary(start, end, signal),
  })
  const data = summary.data
  const target = data?.targets?.kcal ?? null
  const rows =
    data?.days.map((day) => ({
      date: day.date,
      label: weekday(day.date),
      kcal: Math.round(day.totals.kcal),
      entries: day.entry_count,
    })) ?? []

  return (
    <Card>
      <CardHeader
        title={end === today ? 'Last 7 days' : `7 days to ${shortDay(end)}`}
        description={
          data?.averages
            ? `Average ${formatNumber(data.averages.kcal, 0)} kcal on ${data.logged_days} logged day${data.logged_days === 1 ? '' : 's'}.`
            : 'Calories on each day you logged.'
        }
      />
      <CardContent className="pt-3">
        {summary.isPending && <Skeleton className="h-48 w-full" />}
        {summary.isError && <Alert tone="danger">{summary.error.message}</Alert>}
        {data && (
          <figure aria-labelledby={captionId}>
            <div aria-hidden>
              <BarChart
                responsive
                style={{ width: '100%', height: 192 }}
                data={rows}
                margin={{ top: 8, right: 4, bottom: 0, left: 0 }}
                accessibilityLayer={false}
              >
                <CartesianGrid vertical={false} stroke="var(--color-border)" />
                <XAxis dataKey="label" tick={TICK} tickLine={false} axisLine={false} />
                <YAxis
                  tick={TICK}
                  tickLine={false}
                  axisLine={false}
                  width={48}
                  tickFormatter={(value: number) => formatNumber(value, 0)}
                />
                <Tooltip
                  cursor={{ fill: 'var(--color-surface-muted)' }}
                  formatter={(value) => [`${formatNumber(Number(value), 0)} kcal`, 'Eaten']}
                  labelFormatter={(_, payload) => {
                    const row = payload?.[0]?.payload as { date?: string } | undefined
                    return row?.date ? longDay(row.date) : ''
                  }}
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
                    stroke="var(--color-muted)"
                    strokeDasharray="4 4"
                    ifOverflow="extendDomain"
                  />
                )}
                <Bar
                  dataKey="kcal"
                  radius={[6, 6, 0, 0]}
                  isAnimationActive={false}
                  cursor="pointer"
                  onClick={(bar) => {
                    const row = (bar as { payload?: { date?: string } }).payload
                    if (row?.date) onSelect(row.date)
                  }}
                >
                  {rows.map((row) => (
                    <Cell
                      key={row.date}
                      fill="var(--color-brand-600)"
                      fillOpacity={row.date === date ? 1 : 0.45}
                    />
                  ))}
                </Bar>
              </BarChart>
            </div>
            <figcaption id={captionId} className="mt-2 text-xs text-muted">
              {target !== null
                ? `The dashed line is your target of ${formatNumber(target, 0)} kcal. Choose a day below to open it.`
                : 'Choose a day below to open it.'}
            </figcaption>
            <ul className="mt-3 grid grid-cols-7 gap-1 text-center" aria-label="Days">
              {rows.map((row) => (
                <li key={row.date}>
                  <button
                    type="button"
                    onClick={() => onSelect(row.date)}
                    aria-current={row.date === date ? 'date' : undefined}
                    aria-label={`${longDay(row.date)}: ${row.entries ? `${formatNumber(row.kcal, 0)} kcal` : 'nothing logged'}`}
                    className="w-full rounded-lg px-0.5 py-1.5 text-xs tabular-nums hover:bg-surface-muted aria-[current=date]:bg-brand-50 aria-[current=date]:font-semibold aria-[current=date]:text-brand-800 dark:aria-[current=date]:bg-brand-950 dark:aria-[current=date]:text-brand-200"
                  >
                    <span className="block text-muted">{row.label}</span>
                    {row.entries ? formatNumber(row.kcal, 0) : '—'}
                  </button>
                </li>
              ))}
            </ul>
          </figure>
        )}
      </CardContent>
    </Card>
  )
}
