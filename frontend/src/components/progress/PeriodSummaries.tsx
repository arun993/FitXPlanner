import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { Tabs } from '@/components/ui/Tabs'
import { monthName, shortDay } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { formatDelta } from '@/lib/progress'
import type { PeriodSummary, ProgressSummary } from '@/types/api'

function PeriodTable({
  rows,
  kind,
  targetKcal,
}: {
  rows: PeriodSummary[]
  kind: 'week' | 'month'
  targetKcal: number | null
}) {
  const label = (row: PeriodSummary) =>
    kind === 'week' ? `${shortDay(row.start)} – ${shortDay(row.end)}` : monthName(row.start)

  return (
    <table className="w-full text-sm">
      <caption className="sr-only">
        {kind === 'week' ? 'Weekly' : 'Monthly'} summaries, newest first
      </caption>
      <thead>
        <tr className="text-xs text-muted">
          <th scope="col" className="py-1 pr-3 text-left font-medium">
            {kind === 'week' ? 'Week' : 'Month'}
          </th>
          <th scope="col" className="px-3 py-1 text-right font-medium">
            Weight
          </th>
          <th scope="col" className="py-1 pl-3 text-right font-medium">
            Food diary
          </th>
        </tr>
      </thead>
      <tbody className="divide-y divide-border">
        {rows.map((row) => (
          <tr key={row.start}>
            <th scope="row" className="py-2.5 pr-3 text-left font-medium">
              {label(row)}
              <span className="block text-xs font-normal text-muted">
                {row.check_ins} check-in{row.check_ins === 1 ? '' : 's'}
              </span>
            </th>
            <td className="px-3 py-2.5 text-right whitespace-nowrap tabular-nums">
              {row.average_weight_kg === null ? (
                <span className="text-muted">—</span>
              ) : (
                <>
                  {formatNumber(row.average_weight_kg)} kg
                  <span className="block text-xs text-muted">
                    {row.weight_change_kg === null
                      ? 'average'
                      : formatDelta(row.weight_change_kg, 'kg')}
                  </span>
                </>
              )}
            </td>
            <td className="py-2.5 pl-3 text-right tabular-nums">
              {row.average_kcal === null ? (
                <span className="text-muted">Nothing logged</span>
              ) : (
                <>
                  {formatNumber(row.average_kcal, 0)} kcal a day
                  <span className="block text-xs text-muted">
                    {row.logged_days} day{row.logged_days === 1 ? '' : 's'} logged
                    {targetKcal
                      ? ` · ${Math.round((row.average_kcal / targetKcal) * 100)}% of target`
                      : ''}
                  </span>
                </>
              )}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

/** Weekly and monthly averages of weight and of the diary's calories. */
export function PeriodSummaries({ summary }: { summary: ProgressSummary }) {
  return (
    <Card>
      <CardHeader
        title="Summaries"
        description="Average weight, its change since the period before, and your logged calories."
      />
      <CardContent className="pt-3">
        <Tabs
          label="Summary period"
          items={[
            {
              id: 'weeks',
              label: 'Weekly',
              content: (
                <PeriodTable rows={summary.weeks} kind="week" targetKcal={summary.target_kcal} />
              ),
            },
            {
              id: 'months',
              label: 'Monthly',
              content: (
                <PeriodTable rows={summary.months} kind="month" targetKcal={summary.target_kcal} />
              ),
            },
          ]}
        />
      </CardContent>
    </Card>
  )
}
