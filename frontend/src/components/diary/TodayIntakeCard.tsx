import { useQuery } from '@tanstack/react-query'
import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router'

import { buttonVariants } from '@/components/ui/button-variants'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { ProgressBar } from '@/components/ui/ProgressBar'
import { Skeleton } from '@/components/ui/Skeleton'
import { todayLocal } from '@/lib/dates'
import { remainingText } from '@/lib/diary'
import { formatNumber } from '@/lib/format'
import { diaryDayQueryKey } from '@/lib/queryKeys'
import { getDiaryDay } from '@/services/diary'

/** The dashboard's view of today's diary: calories and protein so far. */
export function TodayIntakeCard() {
  const today = todayLocal()
  const day = useQuery({
    queryKey: diaryDayQueryKey(today),
    queryFn: ({ signal }) => getDiaryDay(today, signal),
  })
  const data = day.data
  const targets = data?.targets

  return (
    <Card>
      <CardHeader
        title="Eaten today"
        description={
          data
            ? data.entry_count === 0
              ? 'Nothing logged yet.'
              : `${data.entry_count} food${data.entry_count === 1 ? '' : 's'} logged.`
            : 'From your food diary.'
        }
        action={
          <Link to="/diary" className={buttonVariants({ variant: 'secondary', size: 'sm' })}>
            {data?.entry_count ? 'Open the diary' : 'Log food'}
            <ArrowRight className="size-4" aria-hidden />
          </Link>
        }
      />
      <CardContent className="space-y-4">
        {day.isPending && <Skeleton className="h-16 w-full" />}
        {day.isError && <p className="text-sm text-muted">{day.error.message}</p>}
        {data && targets && (
          <>
            <ProgressBar
              label="Calories"
              value={data.totals.kcal}
              max={targets.kcal}
              tone={(data.remaining_kcal ?? 0) < 0 ? 'warning' : 'brand'}
              valueLabel={`${formatNumber(data.totals.kcal, 0)} of ${formatNumber(targets.kcal, 0)} kcal · ${remainingText(data.remaining_kcal ?? 0)}`}
            />
            <ProgressBar
              label="Protein"
              value={data.totals.protein_g}
              max={targets.protein_g}
              tone="protein"
              valueLabel={`${formatNumber(data.totals.protein_g, 0)} of ${formatNumber(targets.protein_g, 0)} g`}
            />
          </>
        )}
      </CardContent>
    </Card>
  )
}
