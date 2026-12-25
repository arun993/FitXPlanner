import { Alert } from '@/components/ui/Alert'
import { ADVISORY_TONES } from '@/lib/body-analysis'
import { cn } from '@/lib/cn'
import type { Advisory } from '@/types/api'

interface AdvisoryListProps {
  advisories: Advisory[]
  className?: string
}

/** Safety notes and caveats from the analysis. "Important" ones carry a title. */
export function AdvisoryList({ advisories, className }: AdvisoryListProps) {
  if (advisories.length === 0) return null
  return (
    <ul className={cn('space-y-3', className)}>
      {advisories.map((advisory) => (
        <li key={advisory.code}>
          <Alert
            tone={ADVISORY_TONES[advisory.severity]}
            title={advisory.severity === 'important' ? 'Important' : undefined}
          >
            {advisory.message}
          </Alert>
        </li>
      ))}
    </ul>
  )
}
