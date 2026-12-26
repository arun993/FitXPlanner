import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { BookOpen, Dumbbell, RefreshCw, TriangleAlert } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router'

import { WorkoutDayCard } from '@/components/workouts/WorkoutDayCard'
import { WorkoutForm } from '@/components/workouts/WorkoutForm'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { buttonVariants } from '@/components/ui/button-variants'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { Modal } from '@/components/ui/Modal'
import { PageHeader } from '@/components/ui/PageHeader'
import { ProgressBar } from '@/components/ui/ProgressBar'
import { Skeleton } from '@/components/ui/Skeleton'
import { useToast } from '@/hooks/useToast'
import { todayLocal } from '@/lib/dates'
import { PROFILE_QUERY_KEY, WORKOUT_PLAN_QUERY_KEY, WORKOUTS_QUERY_KEY } from '@/lib/queryKeys'
import { EQUIPMENT_LABELS, generatorDefaults, weekStart } from '@/lib/workouts'
import { ApiError } from '@/services/api'
import { getProfile } from '@/services/profile'
import {
  completeWorkout,
  deleteWorkoutSession,
  generateWorkoutPlan,
  getWorkoutPlan,
  getWorkoutSessions,
} from '@/services/workouts'
import type { GenerateWorkoutRequest, WorkoutPlan, WorkoutSession } from '@/types/api'

function PlanSummary({ plan, done }: { plan: WorkoutPlan; done: number }) {
  const [general, ...cautions] = plan.cautions
  const equipment = plan.equipment.length
    ? plan.equipment.map((piece) => EQUIPMENT_LABELS[piece]).join(', ')
    : 'no equipment'
  return (
    <Card>
      <CardHeader
        title={plan.name}
        description={`${plan.session_duration_min} minutes a session, with ${equipment.toLowerCase()}.`}
      />
      <CardContent className="space-y-4">
        <ProgressBar
          label="This week"
          value={done}
          max={plan.days_per_week}
          valueLabel={`${done} of ${plan.days_per_week} workouts done`}
        />
        {plan.profile_changed && (
          <Alert tone="warning">
            Your goal or experience has changed since this plan was made. Make a new plan to follow
            it.
          </Alert>
        )}
        {cautions.map((caution) => (
          <Alert key={caution} tone="warning">
            {caution}
          </Alert>
        ))}
        {plan.notes.length > 0 && (
          <ul className="space-y-1.5 text-sm text-muted" aria-label="About this plan">
            {plan.notes.map((note) => (
              <li key={note} className="flex gap-2">
                <TriangleAlert className="mt-0.5 size-4 shrink-0" aria-hidden />
                {note}
              </li>
            ))}
          </ul>
        )}
        <p className="text-xs text-muted">{general}</p>
      </CardContent>
    </Card>
  )
}

function HowItWorks() {
  return (
    <Card>
      <CardHeader title="How to use your plan" />
      <CardContent className="pt-3">
        <ul className="list-disc space-y-1.5 pl-5 text-sm text-muted">
          <li>Open an exercise to see how to do it.</li>
          <li>
            Choose a weight that leaves one or two good reps in reserve at the end of each set.
          </li>
          <li>
            When every set reaches the top of the rep range with good form, add a little weight or a
            few reps the next week.
          </li>
          <li>Rest for the time shown between sets, and have a rest day between hard days.</li>
        </ul>
      </CardContent>
    </Card>
  )
}

export default function WorkoutPlannerPage() {
  const today = todayLocal()
  const monday = weekStart(today)
  const queryClient = useQueryClient()
  const toast = useToast()
  const [editing, setEditing] = useState(false)
  const [confirming, setConfirming] = useState<GenerateWorkoutRequest | null>(null)

  const plan = useQuery({
    queryKey: WORKOUT_PLAN_QUERY_KEY,
    queryFn: ({ signal }) => getWorkoutPlan(signal),
  })
  const profile = useQuery({
    queryKey: PROFILE_QUERY_KEY,
    queryFn: ({ signal }) => getProfile(signal),
  })
  const sessionsKey = [...WORKOUTS_QUERY_KEY, 'sessions', monday, today]
  const sessions = useQuery({
    queryKey: sessionsKey,
    queryFn: ({ signal }) => getWorkoutSessions(monday, today, signal),
  })
  const none = plan.error instanceof ApiError && plan.error.status === 404

  const generate = useMutation({
    mutationFn: generateWorkoutPlan,
    onSuccess: async (made) => {
      queryClient.setQueryData(WORKOUT_PLAN_QUERY_KEY, made)
      await queryClient.invalidateQueries({ queryKey: WORKOUTS_QUERY_KEY })
      setEditing(false)
      setConfirming(null)
      toast.success('Your workout plan is ready', { description: made.name })
    },
  })
  const refreshSessions = () => queryClient.invalidateQueries({ queryKey: sessionsKey })
  const complete = useMutation({
    mutationFn: (dayId: number) => completeWorkout(dayId, today),
    onSuccess: async (session) => {
      await refreshSessions()
      toast.success(`${session.title.split(':')[0]} done. Well done!`)
    },
    onError: (error) => toast.error(error.message),
  })
  const undo = useMutation({
    mutationFn: (session: WorkoutSession) => deleteWorkoutSession(session.id),
    onSuccess: async () => {
      await refreshSessions()
      toast.info('Marked as not done')
    },
    onError: (error) => toast.error(error.message),
  })

  function submit(request: GenerateWorkoutRequest) {
    if (plan.data) setConfirming(request)
    else generate.mutate(request)
  }

  const data = plan.data
  const thisWeek = sessions.data?.items ?? []
  const doneThisWeek = data
    ? thisWeek.filter((session) => data.days.some((day) => day.id === session.plan_day_id)).length
    : 0
  const libraryLink = (
    <Link to="/workouts/exercises" className={buttonVariants({ variant: 'secondary' })}>
      <BookOpen className="size-4" aria-hidden />
      Exercise library
    </Link>
  )
  const form = profile.data && (
    <WorkoutForm
      profile={profile.data}
      defaults={generatorDefaults(data, profile.data.workout_days_per_week)}
      submitLabel={data ? 'Make a new plan' : 'Make my plan'}
      busy={generate.isPending}
      error={generate.isError ? generate.error.message : null}
      onSubmit={submit}
      onCancel={data ? () => setEditing(false) : undefined}
    />
  )

  return (
    <>
      <PageHeader
        title="Workout Planner"
        description="A weekly training plan for your goal, experience, equipment and schedule."
        actions={
          <>
            {libraryLink}
            {data && (
              <Button variant="outline" icon={RefreshCw} onClick={() => setEditing(true)}>
                Change plan
              </Button>
            )}
          </>
        }
      />

      {(plan.isPending || profile.isPending) && <Skeleton className="h-64 w-full" />}
      {plan.isError && !none && <Alert tone="danger">{plan.error.message}</Alert>}

      {none && (
        <Card>
          <EmptyState
            icon={Dumbbell}
            title="Make your workout plan"
            description="Choose how often you can train, for how long, and what equipment you have. The plan uses your goal and experience from My Profile."
          />
          <CardContent className="pt-0">{form}</CardContent>
        </Card>
      )}

      {data && (
        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem] lg:items-start">
          <div className="space-y-6 lg:col-start-2 lg:row-start-1">
            <PlanSummary plan={data} done={doneThisWeek} />
            <HowItWorks />
          </div>
          <section
            aria-labelledby="days-heading"
            className="space-y-4 lg:col-start-1 lg:row-start-1"
          >
            <h2 id="days-heading" className="sr-only">
              Training days
            </h2>
            {data.days.map((day) => (
              <WorkoutDayCard
                key={day.id}
                day={day}
                today={today}
                done={thisWeek.filter((session) => session.plan_day_id === day.id)}
                busy={
                  (complete.isPending && complete.variables === day.id) ||
                  (undo.isPending && undo.variables?.plan_day_id === day.id)
                }
                onComplete={() => complete.mutate(day.id)}
                onUndo={(session) => undo.mutate(session)}
              />
            ))}
          </section>
        </div>
      )}

      <Modal
        open={editing}
        onClose={() => setEditing(false)}
        title="Change your workout plan"
        description="A new plan replaces this one. Workouts you have done are kept."
        size="lg"
      >
        {form}
      </Modal>

      <Modal
        open={confirming !== null}
        onClose={() => setConfirming(null)}
        title="Replace your workout plan?"
        description="Your current plan is replaced by the new one. Workouts you have marked as done are kept."
        size="sm"
        footer={
          <>
            <Button variant="ghost" onClick={() => setConfirming(null)}>
              Keep my plan
            </Button>
            <Button
              loading={generate.isPending}
              onClick={() => confirming && generate.mutate(confirming)}
            >
              Replace it
            </Button>
          </>
        }
      >
        {generate.isError && <Alert tone="danger">{generate.error.message}</Alert>}
      </Modal>
    </>
  )
}
