import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { ArrowLeft, ChevronDown, Search, SearchX } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router'

import { ExerciseDetails } from '@/components/workouts/ExerciseDetails'
import { Alert } from '@/components/ui/Alert'
import { Card, CardContent } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { Input } from '@/components/ui/Input'
import { PageHeader } from '@/components/ui/PageHeader'
import { Select } from '@/components/ui/Select'
import { Skeleton } from '@/components/ui/Skeleton'
import { useDebouncedValue } from '@/hooks/useDebouncedValue'
import { WORKOUTS_QUERY_KEY } from '@/lib/queryKeys'
import { DIFFICULTY_LABELS, EQUIPMENT_OPTIONS, MUSCLE_LABELS } from '@/lib/workouts'
import { listExercises } from '@/services/workouts'
import type { Equipment, ExerciseFilters, ExperienceLevel, MuscleGroup } from '@/types/api'

const ANY = ''

export default function ExerciseLibraryPage() {
  const [text, setText] = useState('')
  const [muscle, setMuscle] = useState<MuscleGroup | typeof ANY>(ANY)
  const [equipment, setEquipment] = useState<Equipment | 'all' | typeof ANY>('all')
  const [difficulty, setDifficulty] = useState<ExperienceLevel | typeof ANY>(ANY)
  const q = useDebouncedValue(text.trim(), 250)
  const filters: ExerciseFilters = {
    q: q || undefined,
    muscle: muscle || undefined,
    difficulty: difficulty || undefined,
    // "No equipment" lists bodyweight exercises; a piece lists what it alone allows.
    equipment: equipment === 'all' ? undefined : equipment ? [equipment] : ['bodyweight'],
  }
  const exercises = useQuery({
    queryKey: [...WORKOUTS_QUERY_KEY, 'exercises', filters],
    queryFn: ({ signal }) => listExercises(filters, signal),
    placeholderData: keepPreviousData,
    staleTime: 5 * 60_000,
  })
  const items = exercises.data?.items ?? []

  return (
    <>
      <Link
        to="/workouts"
        className="mb-4 inline-flex items-center gap-1.5 text-sm font-medium text-muted hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden />
        Workout Planner
      </Link>
      <PageHeader
        title="Exercise library"
        description="Every exercise the planner uses, with the muscles it trains, what it needs and how to do it."
      />
      <Card className="mb-6">
        <CardContent className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Input
            label="Search"
            icon={Search}
            placeholder="e.g. squat, row or plank"
            value={text}
            onChange={(event) => setText(event.target.value)}
          />
          <Select
            label="Muscle"
            value={muscle}
            placeholder="Any muscle"
            options={Object.entries(MUSCLE_LABELS).map(([value, label]) => ({ value, label }))}
            onChange={(event) => setMuscle(event.target.value as MuscleGroup | typeof ANY)}
          />
          <Select
            label="Equipment"
            value={equipment}
            options={[
              { value: 'all', label: 'Any equipment' },
              { value: ANY, label: 'No equipment' },
              ...EQUIPMENT_OPTIONS.map((option) => ({
                value: option.value,
                label: `With ${option.label.toLowerCase()}`,
              })),
            ]}
            hint="What you can do with it, plus bodyweight exercises."
            onChange={(event) => setEquipment(event.target.value as Equipment | 'all')}
          />
          <Select
            label="Level"
            value={difficulty}
            placeholder="Any level"
            options={Object.entries(DIFFICULTY_LABELS).map(([value, label]) => ({ value, label }))}
            onChange={(event) => setDifficulty(event.target.value as ExperienceLevel | typeof ANY)}
          />
        </CardContent>
      </Card>

      {exercises.isPending && <Skeleton className="h-64 w-full" />}
      {exercises.isError && <Alert tone="danger">{exercises.error.message}</Alert>}
      {exercises.data && (
        <p className="mb-3 text-sm text-muted" aria-live="polite">
          {items.length} exercise{items.length === 1 ? '' : 's'}
        </p>
      )}
      {exercises.data && items.length === 0 && (
        <Card>
          <EmptyState
            icon={SearchX}
            title="No exercises match"
            description="Try another muscle or equipment."
          />
        </Card>
      )}
      <ul className="grid gap-3 lg:grid-cols-2" aria-label="Exercises">
        {items.map((exercise) => (
          <li key={exercise.id}>
            <Card>
              <details className="group">
                <summary className="flex cursor-pointer list-none items-center gap-3 p-4 [&::-webkit-details-marker]:hidden">
                  <span className="min-w-0 flex-1">
                    <span className="font-medium">{exercise.name}</span>
                    <span className="block text-xs text-muted">
                      {MUSCLE_LABELS[exercise.primary_muscle]} ·{' '}
                      {DIFFICULTY_LABELS[exercise.difficulty]}
                    </span>
                  </span>
                  <ChevronDown
                    className="size-4 shrink-0 text-muted transition-transform group-open:rotate-180"
                    aria-hidden
                  />
                </summary>
                <div className="border-t border-border p-4">
                  <ExerciseDetails exercise={exercise} />
                </div>
              </details>
            </Card>
          </li>
        ))}
      </ul>
    </>
  )
}
