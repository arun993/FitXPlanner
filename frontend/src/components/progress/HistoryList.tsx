import { Pencil, Trash2 } from 'lucide-react'

import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { longDay } from '@/lib/dates'
import { formatDelta, formatMetric, MEASUREMENTS } from '@/lib/progress'
import type { ProgressRecord } from '@/types/api'

interface HistoryListProps {
  /** Oldest first, as the API sends them. */
  records: readonly ProgressRecord[]
  onEdit: (record: ProgressRecord) => void
  onDelete: (record: ProgressRecord) => void
}

/** Every check-in, newest first, with the change in weight since the one before. */
export function HistoryList({ records, onEdit, onDelete }: HistoryListProps) {
  if (records.length === 0) return null
  const newestFirst = [...records].reverse()

  return (
    <Card>
      <CardHeader
        title="Measurement history"
        description={`${records.length} check-in${records.length === 1 ? '' : 's'}, newest first.`}
      />
      <CardContent className="pt-2">
        <ul className="divide-y divide-border" aria-label="Check-ins">
          {newestFirst.map((record, index) => {
            const previous = newestFirst[index + 1]
            const measured = MEASUREMENTS.filter((m) => record[m.key] != null)
            return (
              <li key={record.id} className="flex items-start gap-3 py-3">
                <div className="min-w-0 flex-1">
                  <p className="font-medium">{longDay(record.recorded_on)}</p>
                  <p className="text-sm tabular-nums">
                    <span className="font-semibold">{formatMetric(record.weight_kg, 'kg')}</span>
                    {previous && (
                      <span className="text-muted">
                        {' '}
                        · {formatDelta(record.weight_kg - previous.weight_kg, 'kg')}
                      </span>
                    )}
                  </p>
                  {measured.length > 0 && (
                    <p className="text-sm text-muted tabular-nums">
                      {measured
                        .map((m) => `${m.label} ${formatMetric(record[m.key], m.unit)}`)
                        .join(' · ')}
                    </p>
                  )}
                  {record.notes && <p className="mt-0.5 text-sm text-muted">{record.notes}</p>}
                </div>
                <Button
                  variant="ghost"
                  size="icon"
                  icon={Pencil}
                  aria-label={`Change the check-in of ${longDay(record.recorded_on)}`}
                  onClick={() => onEdit(record)}
                />
                <Button
                  variant="ghost"
                  size="icon"
                  icon={Trash2}
                  aria-label={`Delete the check-in of ${longDay(record.recorded_on)}`}
                  onClick={() => onDelete(record)}
                />
              </li>
            )
          })}
        </ul>
      </CardContent>
    </Card>
  )
}
