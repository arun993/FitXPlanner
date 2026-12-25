import { useMutation, useQuery } from '@tanstack/react-query'
import { CalendarDays, ChevronLeft, ChevronRight, ClipboardList, NotebookPen } from 'lucide-react'
import { useId, useState } from 'react'
import { Link, useSearchParams } from 'react-router'

import { DiaryDaySummary } from '@/components/diary/DiaryDaySummary'
import { DiaryMealCard } from '@/components/diary/DiaryMealCard'
import { EditEntryDialog } from '@/components/diary/EditEntryDialog'
import { WeekChart } from '@/components/diary/WeekChart'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { buttonVariants } from '@/components/ui/button-variants'
import { Card } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { controlClasses } from '@/components/ui/field-utils'
import { PageHeader } from '@/components/ui/PageHeader'
import { Skeleton } from '@/components/ui/Skeleton'
import { useDiaryRefresh } from '@/hooks/useDiaryRefresh'
import { useToast } from '@/hooks/useToast'
import { cn } from '@/lib/cn'
import { addDays, dayName, isLocalDate, longDay, todayLocal } from '@/lib/dates'
import { formatNumber } from '@/lib/format'
import { diaryDayQueryKey, FOLLOWED_PLAN_QUERY_KEY, PROFILE_QUERY_KEY } from '@/lib/queryKeys'
import { ApiError } from '@/services/api'
import { getCurrentPlan } from '@/services/diet'
import { copyPlanToDiary, getDiaryDay } from '@/services/diary'
import { getProfile } from '@/services/profile'
import type { DiaryEntry, LocalDate, MealType } from '@/types/api'

/** The day in the address (?date=2026-12-24), so past days can be bookmarked and the back
 * button works; today when it is missing, malformed or in the future. */
function useDiaryDate(today: LocalDate): [LocalDate, (date: LocalDate) => void] {
  const [params, setParams] = useSearchParams()
  const requested = params.get('date')
  const date = isLocalDate(requested) && requested <= today ? requested : today
  const setDate = (next: LocalDate) =>
    setParams(next === today ? {} : { date: next }, { preventScrollReset: true })
  return [date, setDate]
}

function DayPicker({
  date,
  today,
  onChange,
}: {
  date: LocalDate
  today: LocalDate
  onChange: (date: LocalDate) => void
}) {
  const inputId = useId()
  return (
    <Card className="mb-6 flex flex-wrap items-center gap-3 p-3 sm:p-4">
      <Button
        variant="outline"
        size="icon"
        icon={ChevronLeft}
        aria-label="Previous day"
        onClick={() => onChange(addDays(date, -1))}
      />
      <div className="min-w-0 flex-1">
        <p className="font-semibold" aria-live="polite">
          {dayName(date, today)}
        </p>
        {dayName(date, today) !== longDay(date) && (
          <p className="text-sm text-muted">{longDay(date)}</p>
        )}
      </div>
      <label htmlFor={inputId} className="sr-only">
        Date
      </label>
      <input
        id={inputId}
        type="date"
        value={date}
        max={today}
        min="2000-01-01"
        onChange={(event) => {
          if (isLocalDate(event.target.value) && event.target.value <= today) {
            onChange(event.target.value)
          }
        }}
        className={cn(controlClasses, 'w-auto')}
      />
      {date !== today && (
        <Button variant="secondary" icon={CalendarDays} onClick={() => onChange(today)}>
          Today
        </Button>
      )}
      <Button
        variant="outline"
        size="icon"
        icon={ChevronRight}
        aria-label="Next day"
        disabled={date >= today}
        onClick={() => onChange(addDays(date, 1))}
      />
    </Card>
  )
}

export default function DiaryPage() {
  const today = todayLocal()
  const [date, setDate] = useDiaryDate(today)
  const [editing, setEditing] = useState<DiaryEntry | null>(null)
  const toast = useToast()
  const refresh = useDiaryRefresh()

  const day = useQuery({
    queryKey: diaryDayQueryKey(date),
    queryFn: ({ signal }) => getDiaryDay(date, signal),
  })
  const plan = useQuery({
    queryKey: FOLLOWED_PLAN_QUERY_KEY,
    queryFn: ({ signal }) => getCurrentPlan(signal, true),
  })
  const profile = useQuery({
    queryKey: PROFILE_QUERY_KEY,
    queryFn: ({ signal }) => getProfile(signal),
  })
  const noPlan = plan.error instanceof ApiError && plan.error.status === 404
  const planKcal = new Map<MealType, number>(
    plan.data?.meals.map((meal) => [meal.meal_type, meal.totals.kcal]) ?? [],
  )
  const wholePlan = useMutation({
    mutationFn: () => copyPlanToDiary(date),
    onSuccess: async (result) => {
      await refresh()
      toast.success(`Added your saved plan (${result.added} foods)`)
    },
    onError: (error) => toast.error(error.message),
  })
  const data = day.data

  return (
    <>
      <PageHeader
        title="Food Diary"
        description="Log what you eat at each meal and see how the day compares with your targets."
      />
      <DayPicker date={date} today={today} onChange={setDate} />

      {day.isPending && (
        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]">
          <Skeleton className="h-72 w-full" />
          <Skeleton className="h-72 w-full" />
        </div>
      )}
      {day.isError && <Alert tone="danger">{day.error.message}</Alert>}

      {data && (
        // Phones: day total, meals, then the week. Wide screens: meals on the left, the day
        // total and the week on the right.
        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem] lg:grid-rows-[auto_1fr] lg:items-start">
          <div className="lg:col-start-2 lg:row-start-1">
            <DiaryDaySummary day={data} />
          </div>

          <section
            aria-labelledby="meals-heading"
            className="space-y-4 lg:col-start-1 lg:row-span-2 lg:row-start-1"
          >
            <h2 id="meals-heading" className="sr-only">
              Meals
            </h2>
            {data.entry_count === 0 && (
              <Card>
                <EmptyState
                  icon={NotebookPen}
                  title={date === today ? 'Nothing logged today yet' : 'Nothing logged on this day'}
                  description={
                    plan.data
                      ? `Add foods meal by meal, or log your saved plan (${formatNumber(plan.data.totals.kcal, 0)} kcal) in one go and adjust it.`
                      : 'Add foods meal by meal. Grams are converted to nutrients from published food tables.'
                  }
                  action={
                    plan.data ? (
                      <Button
                        icon={ClipboardList}
                        loading={wholePlan.isPending}
                        onClick={() => wholePlan.mutate()}
                      >
                        Log your saved plan
                      </Button>
                    ) : noPlan ? (
                      <Link to="/diet" className={buttonVariants({ variant: 'secondary' })}>
                        Make a diet plan
                      </Link>
                    ) : undefined
                  }
                />
              </Card>
            )}
            {data.meals.map((meal) => (
              <DiaryMealCard
                key={`${date}-${meal.meal_type}`}
                date={date}
                meal={meal}
                planKcal={planKcal.get(meal.meal_type) ?? null}
                warnAllergens={profile.data?.allergies}
                onEdit={setEditing}
              />
            ))}
          </section>

          <div className="lg:col-start-2 lg:row-start-2">
            <WeekChart date={date} today={today} onSelect={setDate} />
          </div>
        </div>
      )}

      <EditEntryDialog
        entry={editing}
        meals={data?.meals.map((meal) => meal.meal_type) ?? []}
        onClose={() => setEditing(null)}
      />
    </>
  )
}
