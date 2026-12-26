import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { addDays, todayLocal } from '@/lib/dates'
import { weekStart } from '@/lib/workouts'
import { LIBRARY, samplePlan, sessionOf } from '@/test/fixtures/workouts'
import { errorBody, type RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'
import type { WorkoutPlan, WorkoutSession } from '@/types/api'

type Routes = Parameters<typeof signedInAs>[1]

function routes(
  plan: WorkoutPlan | null,
  sessions: WorkoutSession[] = [],
  extra: Routes = {},
): Routes {
  return {
    'GET /api/v1/profile': { status: 200, body: TEST_PROFILE },
    'GET /api/v1/workouts': plan
      ? { status: 200, body: plan }
      : { status: 404, body: errorBody('not_found', 'You have no workout plan yet.') },
    'GET /api/v1/workouts/sessions': {
      status: 200,
      body: { items: sessions, total: sessions.length },
    },
    'GET /api/v1/workouts/exercises': (request) => {
      const params = new URLSearchParams(request.search)
      const muscle = params.get('muscle')
      const equipment = params.getAll('equipment')
      const items = LIBRARY.filter(
        (e) =>
          (!muscle || e.primary_muscle === muscle) &&
          (equipment.length === 0 || e.needs.every((piece) => equipment.includes(piece))),
      )
      return { status: 200, body: { items, total: items.length } }
    },
    ...extra,
  }
}

/** A list's own rows, not the numbered steps inside them. */
const rowsOf = (list: HTMLElement) => Array.from(list.children) as HTMLElement[]

const dayCard = (title: RegExp) =>
  within(
    screen.getByRole('heading', { level: 3, name: title }).closest('.rounded-card') as HTMLElement,
  )

describe('the workout planner', () => {
  it('makes a first plan from the days, time and equipment chosen', async () => {
    let sent: RecordedRequest | undefined
    signedInAs(
      TEST_USER,
      routes(null, [], {
        'POST /api/v1/workouts/generate': (request) => {
          sent = request
          return { status: 201, body: samplePlan() }
        },
      }),
    )
    const { user } = renderApp('/workouts')

    expect(
      await screen.findByRole('heading', { name: 'Make your workout plan' }),
    ).toBeInTheDocument()
    const form = within(screen.getByRole('form', { name: 'Workout plan settings' }))
    expect(form.getByText(/Weight gain/)).toBeInTheDocument()
    // The profile trains 3 days a week; Push/Pull/Legs needs 3, 5 or 6 days.
    const days = form.getByRole('combobox', { name: /Training days a week/ })
    expect(days).toHaveValue('3')
    await user.selectOptions(days, '4')
    expect(form.getByRole('option', { name: 'Push/Pull/Legs' })).toBeDisabled()
    expect(form.getByRole('option', { name: 'Upper/Lower' })).toBeEnabled()
    await user.selectOptions(form.getByRole('combobox', { name: /Split/ }), 'upper_lower')
    await user.selectOptions(form.getByRole('combobox', { name: /Time per session/ }), '60')
    await user.click(form.getByRole('button', { name: 'Home with dumbbells' }))
    expect(form.getByRole('checkbox', { name: 'Dumbbells' })).toBeChecked()
    await user.click(form.getByRole('checkbox', { name: 'Bench' }))
    await user.click(form.getByRole('button', { name: 'Make my plan' }))

    expect(await screen.findByText('Your workout plan is ready')).toBeInTheDocument()
    expect(sent?.body).toEqual({
      split: 'upper_lower',
      days_per_week: 4,
      session_duration_min: 60,
      equipment: ['dumbbell', 'bench'],
    })
    expect(
      await screen.findByRole('heading', { name: /Beginner full body A/, level: 3 }),
    ).toBeInTheDocument()
  })

  it('shows each day with sets, reps, rest and how to do each exercise', async () => {
    signedInAs(TEST_USER, routes(samplePlan({ notes: ['No biceps exercise fits.'] })))
    const { user } = renderApp('/workouts')

    const day = await screen.findByRole('list', { name: /Beginner full body A.* exercises/ })
    const rows = rowsOf(day)
    expect(rows[0]).toHaveTextContent('Bodyweight squat')
    expect(rows[0]).toHaveTextContent('3 × 8–12')
    expect(rows[0]).toHaveTextContent('90 s rest')
    expect(rows[2]).toHaveTextContent('Reps are for each side.')
    expect(rows[3]).toHaveTextContent('2 × 20–30 s')
    await user.click(within(rows[1]).getByText('Incline push-up'))
    expect(within(rows[1]).getByText('Place your hands on a sturdy raised surface.')).toBeVisible()

    expect(screen.getByText(/suggested for Monday/)).toBeInTheDocument()
    expect(screen.getByText('No biceps exercise fits.')).toBeInTheDocument()
    expect(screen.getByText(/not medical or rehabilitation advice/)).toBeInTheDocument()
    expect(screen.getByRole('progressbar', { name: 'This week' })).toHaveAttribute(
      'aria-valuetext',
      '0 of 3 workouts done',
    )
  })

  it('marks a day as done today and undoes it', async () => {
    const today = todayLocal()
    let sessions: WorkoutSession[] = []
    const plan = samplePlan()
    const done = sessionOf(71, today, plan.days[0].title)
    let sent: RecordedRequest | undefined
    const { requests } = signedInAs(
      TEST_USER,
      routes(plan, [], {
        'GET /api/v1/workouts/sessions': () => ({
          status: 200,
          body: { items: sessions, total: sessions.length },
        }),
        'POST /api/v1/workouts/complete': (request) => {
          sent = request
          sessions = [done]
          return { status: 201, body: done }
        },
        [`DELETE /api/v1/workouts/sessions/${done.id}`]: () => {
          sessions = []
          return { status: 204 }
        },
      }),
    )
    const { user } = renderApp('/workouts')

    await user.click(
      await screen.findByRole('button', { name: /Mark Beginner full body A.* as done today/ }),
    )
    expect(sent?.body).toEqual({ plan_day_id: 71, session_date: today })
    expect(await dayCard(/Beginner full body A/).findByText('Done today')).toBeInTheDocument()
    expect(screen.getByRole('progressbar', { name: 'This week' })).toHaveAttribute(
      'aria-valuetext',
      '1 of 3 workouts done',
    )
    const call = requests.find((r) => r.path === '/api/v1/workouts/sessions')
    expect(call?.search).toBe(`?start=${weekStart(today)}&end=${today}`)

    await user.click(screen.getByRole('button', { name: /Undo Beginner full body A/ }))
    expect(await screen.findByText('Marked as not done')).toBeInTheDocument()
    await waitFor(() =>
      expect(
        screen.getByRole('button', { name: /Mark Beginner full body A.* as done today/ }),
      ).toBeInTheDocument(),
    )
  })

  it('shows earlier workouts this week', async () => {
    const today = todayLocal()
    const monday = weekStart(today)
    if (monday === today) return // nothing earlier in the week on a Monday
    const yesterday = addDays(today, -1)
    signedInAs(TEST_USER, routes(samplePlan(), [sessionOf(72, yesterday, 'B')]))
    renderApp('/workouts')
    await screen.findByRole('heading', { level: 3, name: /Beginner full body B/ })
    expect(
      await dayCard(/Beginner full body B/).findByText(/Done (yesterday|on \w+day)/),
    ).toBeInTheDocument()
  })

  it('asks before replacing the plan', async () => {
    let generated = 0
    signedInAs(
      TEST_USER,
      routes(samplePlan(), [], {
        'POST /api/v1/workouts/generate': () => {
          generated += 1
          return { status: 201, body: samplePlan({ name: 'Full body, 2 days a week' }) }
        },
      }),
    )
    const { user } = renderApp('/workouts')

    await user.click(await screen.findByRole('button', { name: 'Change plan' }))
    const settings = within(await screen.findByRole('form', { name: 'Workout plan settings' }))
    expect(settings.getByRole('checkbox', { name: 'Dumbbells' })).toBeChecked()
    await user.click(settings.getByRole('button', { name: 'Make a new plan' }))
    const confirm = await screen.findByRole('dialog', { name: 'Replace your workout plan?' })
    expect(generated).toBe(0)
    await user.click(within(confirm).getByRole('button', { name: 'Replace it' }))
    expect(await screen.findByText('Full body, 2 days a week')).toBeInTheDocument()
    expect(generated).toBe(1)
  })

  it('shows a split that does not suit the days as an error', async () => {
    signedInAs(
      TEST_USER,
      routes(null, [], {
        'POST /api/v1/workouts/generate': {
          status: 422,
          body: errorBody('validation_error', 'Upper/Lower works with 2 to 6 days a week.'),
        },
      }),
    )
    const { user } = renderApp('/workouts')
    await user.click(await screen.findByRole('button', { name: 'Make my plan' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Upper/Lower works with 2 to 6')
  })
})

describe('the exercise library', () => {
  it('filters by muscle and equipment', async () => {
    signedInAs(TEST_USER, routes(null))
    const { user } = renderApp('/workouts/exercises')

    const list = await screen.findByRole('list', { name: 'Exercises' })
    await waitFor(() => expect(rowsOf(list)).toHaveLength(5))
    await user.selectOptions(screen.getByRole('combobox', { name: 'Muscle' }), 'chest')
    await waitFor(() => expect(rowsOf(list)).toHaveLength(2))
    await user.selectOptions(screen.getByRole('combobox', { name: /Equipment/ }), '')
    expect(await within(list).findByText('Incline push-up')).toBeInTheDocument()
    await waitFor(() => expect(within(list).queryByText('Dumbbell bench press')).toBeNull())
    expect(screen.getByText('1 exercise')).toBeInTheDocument()

    await user.click(within(list).getByText('Incline push-up'))
    expect(within(list).getByText('The higher the surface, the easier the push-up.')).toBeVisible()
    expect(within(list).getByText('No equipment')).toBeInTheDocument()
  })
})
