import { Check, ChevronDown, Clock, RotateCcw } from 'lucide-react'

import { ExerciseDetails } from '@/components/workouts/ExerciseDetails'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { MUSCLE_LABELS, relativeDay, restText, setsAndReps, weekdayName } from '@/lib/workouts'
import type { LocalDate, WorkoutDay, WorkoutSession } from '@/types/api'

/** "Done yesterday", "Done on Monday" */
function doneOn(date: LocalDate, today: LocalDate): string {
  const when = relativeDay(date, today)
  return when === 'Yesterday' ? 'Done yesterday' : `Done on ${when}`
}

interface WorkoutDayCardProps {
  day: WorkoutDay
  today: LocalDate
  /** This week's completed workouts of this day. */
  done: WorkoutSession[]
  busy: boolean
  onComplete: () => void
  onUndo: (session: WorkoutSession) => void
}

/** One training day: its exercises with sets, reps and rest, and marking it as done. */
export function WorkoutDayCard({
  day,
  today,
  done,
  busy,
  onComplete,
  onUndo,
}: WorkoutDayCardProps) {
  const doneToday = done.find((session) => session.session_date === today)

  return (
    <Card>
      <CardHeader
        as="h3"
        title={day.title}
        description={
          <span className="inline-flex flex-wrap items-center gap-x-3 gap-y-1">
            <span>
              Day {day.day_number} · suggested for {weekdayName(day.suggested_weekday)}
            </span>
            <span className="inline-flex items-center gap-1">
              <Clock className="size-3.5" aria-hidden />
              about {day.estimated_minutes} min
            </span>
          </span>
        }
      />
      <CardContent className="space-y-4 pt-3">
        <ol className="divide-y divide-border" aria-label={`${day.title} exercises`}>
          {day.exercises.map((item) => (
            <li key={item.id}>
              <details className="group py-2.5">
                <summary className="flex cursor-pointer list-none items-start gap-3 rounded-lg [&::-webkit-details-marker]:hidden">
                  <span className="min-w-0 flex-1">
                    <span className="font-medium">{item.exercise.name}</span>
                    <span className="block text-xs text-muted">
                      {MUSCLE_LABELS[item.exercise.primary_muscle]}
                      {item.notes ? ` · ${item.notes}` : ''}
                    </span>
                  </span>
                  <span className="shrink-0 text-right text-sm tabular-nums">
                    <span className="font-medium">{setsAndReps(item)}</span>
                    <span className="block text-xs text-muted">
                      {restText(item.rest_seconds)} rest
                    </span>
                  </span>
                  <ChevronDown
                    className="mt-0.5 size-4 shrink-0 text-muted transition-transform group-open:rotate-180"
                    aria-hidden
                  />
                </summary>
                <div className="mt-3 rounded-xl bg-surface-muted p-4">
                  <ExerciseDetails exercise={item.exercise} />
                </div>
              </details>
            </li>
          ))}
        </ol>
        <div className="flex flex-wrap items-center gap-2 border-t border-border pt-4">
          {doneToday ? (
            <>
              <Badge tone="brand" icon={Check}>
                Done today
              </Badge>
              <Button
                variant="ghost"
                size="sm"
                icon={RotateCcw}
                loading={busy}
                aria-label={`Undo ${day.title} today`}
                onClick={() => onUndo(doneToday)}
              >
                Undo
              </Button>
            </>
          ) : (
            <Button
              size="sm"
              variant="secondary"
              icon={Check}
              loading={busy}
              aria-label={`Mark ${day.title} as done today`}
              onClick={onComplete}
            >
              Mark as done today
            </Button>
          )}
          {done
            .filter((session) => session.session_date !== today)
            .map((session) => (
              <Badge key={session.id} icon={Check}>
                {doneOn(session.session_date, today)}
              </Badge>
            ))}
        </div>
      </CardContent>
    </Card>
  )
}
