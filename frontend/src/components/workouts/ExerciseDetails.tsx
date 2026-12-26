import { Badge } from '@/components/ui/Badge'
import { DIFFICULTY_LABELS, EQUIPMENT_LABELS, MUSCLE_LABELS } from '@/lib/workouts'
import type { Exercise } from '@/types/api'

/** What an exercise trains and needs, and how to do it. */
export function ExerciseDetails({ exercise }: { exercise: Exercise }) {
  const needs = exercise.needs.length
    ? exercise.needs.map((piece) => EQUIPMENT_LABELS[piece]).join(', ')
    : 'No equipment'
  return (
    <div className="space-y-3 text-sm">
      <div className="flex flex-wrap gap-1.5">
        <Badge tone="info">{MUSCLE_LABELS[exercise.primary_muscle]}</Badge>
        <Badge>{needs}</Badge>
        <Badge>{DIFFICULTY_LABELS[exercise.difficulty]}</Badge>
      </div>
      {exercise.secondary_muscles && (
        <p className="text-muted">Also works the {exercise.secondary_muscles}.</p>
      )}
      <ol className="list-decimal space-y-1 pl-5">
        {exercise.steps.map((step) => (
          <li key={step}>{step}</li>
        ))}
      </ol>
      {exercise.tips && <p className="text-muted">{exercise.tips}</p>}
    </div>
  )
}
