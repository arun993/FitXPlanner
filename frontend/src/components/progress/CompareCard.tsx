import { useState } from 'react'

import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { Select } from '@/components/ui/Select'
import { cn } from '@/lib/cn'
import { mediumDate } from '@/lib/dates'
import { compareRecords, formatDelta, formatMetric } from '@/lib/progress'
import type { ProgressRecord } from '@/types/api'

/** Two check-ins side by side, with the change in every measurement. Oldest and newest
 * by default. */
export function CompareCard({ records }: { records: readonly ProgressRecord[] }) {
  const [fromId, setFromId] = useState<number | null>(null)
  const [toId, setToId] = useState<number | null>(null)
  if (records.length < 2) return null

  const find = (id: number | null, fallback: ProgressRecord) =>
    records.find((record) => record.id === id) ?? fallback
  const from = find(fromId, records[0])
  const to = find(toId, records[records.length - 1])
  const options = [...records].reverse().map((record) => ({
    value: String(record.id),
    label: mediumDate(record.recorded_on),
  }))
  const rows = compareRecords(from, to).filter((row) => row.from != null || row.to != null)

  return (
    <Card>
      <CardHeader title="Compare check-ins" description="See what changed between two dates." />
      <CardContent className="space-y-4 pt-3">
        <div className="grid grid-cols-2 gap-3">
          <Select
            label="From"
            value={String(from.id)}
            options={options}
            onChange={(event) => setFromId(Number(event.target.value))}
          />
          <Select
            label="To"
            value={String(to.id)}
            options={options}
            onChange={(event) => setToId(Number(event.target.value))}
          />
        </div>
        <table className="w-full text-sm">
          <caption className="sr-only">
            Measurements on {mediumDate(from.recorded_on)} and {mediumDate(to.recorded_on)}
          </caption>
          <thead>
            <tr className="text-xs text-muted">
              <th scope="col" className="py-1 text-left font-medium">
                Measurement
              </th>
              <th scope="col" className="py-1 text-right font-medium">
                From
              </th>
              <th scope="col" className="py-1 text-right font-medium">
                To
              </th>
              <th scope="col" className="py-1 text-right font-medium">
                Change
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {rows.map(({ metric: m, from: a, to: b, change }) => (
              <tr key={m.key}>
                <th scope="row" className="py-2 text-left font-medium">
                  {m.label}
                </th>
                <td className="py-2 text-right tabular-nums">{formatMetric(a, m.unit)}</td>
                <td className="py-2 text-right tabular-nums">{formatMetric(b, m.unit)}</td>
                <td
                  className={cn(
                    'py-2 text-right tabular-nums',
                    change === null ? 'text-muted' : 'font-medium',
                  )}
                >
                  {change === null ? '—' : formatDelta(change, m.unit)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </CardContent>
    </Card>
  )
}
