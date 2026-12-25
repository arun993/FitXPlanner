import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { addDays, todayLocal } from '@/lib/dates'
import { dayOf, entryOf, weekOf } from '@/test/fixtures/diary'
import { samplePlan } from '@/test/fixtures/diet'
import { COOKED_RICE, CURD, searchRoute } from '@/test/fixtures/foods'
import { errorBody, type RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'
import type { DiaryDay, DiaryEntry } from '@/types/api'

type Routes = Parameters<typeof signedInAs>[1]

const dateOf = (request: RecordedRequest) => new URLSearchParams(request.search).get('date') ?? ''

function routes(days: (date: string) => DiaryDay, extra: Routes = {}): Routes {
  return {
    'GET /api/v1/profile': { status: 200, body: TEST_PROFILE },
    'GET /api/v1/diary': (request) => ({ status: 200, body: days(dateOf(request)) }),
    'GET /api/v1/diary/summary': (request) => ({
      status: 200,
      body: weekOf(new URLSearchParams(request.search).get('end') ?? todayLocal(), {
        [todayLocal()]: 1450,
      }),
    }),
    'GET /api/v1/diet/current': { status: 404, body: errorBody('not_found', 'No plan') },
    'GET /api/v1/foods': searchRoute([COOKED_RICE, CURD]),
    ...extra,
  }
}

async function openDiary(routeTable: Routes, path = '/diary') {
  const session = signedInAs(TEST_USER, routeTable)
  const view = renderApp(path)
  await screen.findByRole('heading', { level: 3, name: 'Lunch' })
  return { ...view, ...session }
}

const card = (meal: string) =>
  within(
    screen.getByRole('heading', { level: 3, name: meal }).closest('.rounded-card') as HTMLElement,
  )

function todayWith(entries: (date: string) => DiaryEntry[]) {
  return (date: string) => dayOf(date, date === todayLocal() ? entries(date) : [])
}

describe('the food diary', () => {
  it('shows each meal, the day against the targets and the last seven days', async () => {
    await openDiary(
      routes(
        todayWith((date) => [
          entryOf(COOKED_RICE, 300, 'lunch', date),
          entryOf(CURD, 150, 'lunch', date, {
            warnings: ['Contains milk, one of your allergies.'],
          }),
        ]),
      ),
    )

    expect(screen.getByText('Today')).toBeInTheDocument()
    expect(screen.getAllByRole('heading', { level: 3 }).map((h) => h.textContent)).toEqual([
      'Breakfast',
      'Lunch',
      'Evening snack',
      'Dinner',
    ])
    const lunch = card('Lunch')
    expect(lunch.getByText('Rice, white, cooked')).toBeInTheDocument()
    expect(lunch.getByText('300 g · cooked weight')).toBeInTheDocument()
    expect(lunch.getByText('Contains milk, one of your allergies.')).toBeInTheDocument()
    expect(card('Dinner').getByText('Nothing logged yet.')).toBeInTheDocument()

    // 300 g rice (375 kcal) and 150 g curd (92 kcal) of a 2,000 kcal target.
    expect(screen.getByRole('progressbar', { name: 'Calories' })).toHaveAttribute(
      'aria-valuetext',
      '466 of 2,000 kcal · 1,534 kcal left',
    )
    expect(await screen.findByText(/Average 1,450 kcal on 1 logged day/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /1,450 kcal/ })).toHaveAttribute(
      'aria-current',
      'date',
    )
    expect(screen.getByRole('button', { name: 'Next day' })).toBeDisabled()
  })

  it('adds a food in servings, sent as grams for the local date', async () => {
    let added: RecordedRequest | undefined
    const { user } = await openDiary(
      routes(
        todayWith(() => []),
        {
          'POST /api/v1/diary': (request) => {
            added = request
            return { status: 201, body: entryOf(COOKED_RICE, 316, 'lunch', todayLocal()) }
          },
        },
      ),
    )

    await user.click(card('Lunch').getByRole('button', { name: 'Add a food' }))
    await user.type(screen.getByRole('combobox', { name: 'Add a food to lunch' }), 'rice')
    await user.click(await screen.findByRole('option', { name: /Rice, white, cooked/ }))

    const form = within(screen.getByRole('form', { name: 'Add Rice, white, cooked to lunch' }))
    expect(form.getByRole('combobox', { name: 'Unit' })).toHaveValue('serving')
    const amount = form.getByRole('textbox', { name: 'Amount' })
    await user.clear(amount)
    await user.type(amount, '2')
    expect(form.getByText(/for 316 g/)).toBeInTheDocument()
    await user.click(form.getByRole('button', { name: 'Add to lunch' }))

    expect(await screen.findByText('Added Rice, white, cooked to lunch')).toBeInTheDocument()
    expect(added?.body).toEqual({
      entry_date: todayLocal(),
      meal_type: 'lunch',
      food_id: COOKED_RICE.id,
      quantity_g: 316,
    })
  })

  it('checks the amount before adding', async () => {
    const { user, requests } = await openDiary(routes(todayWith(() => [])))

    await user.click(card('Dinner').getByRole('button', { name: 'Add a food' }))
    await user.type(screen.getByRole('combobox', { name: 'Add a food to dinner' }), 'curd')
    await user.click(await screen.findByRole('option', { name: /Curd/ }))
    const amount = screen.getByRole('textbox', { name: 'Amount' })
    await user.clear(amount)
    await user.type(amount, '6000')
    await user.click(screen.getByRole('button', { name: 'Add to dinner' }))

    expect(screen.getByText('At most 5,000 g')).toBeInTheDocument()
    expect(requests.some((r) => r.method === 'POST')).toBe(false)
  })

  it('changes an entry and removes another', async () => {
    let entries: DiaryEntry[] = [
      entryOf(COOKED_RICE, 300, 'lunch', todayLocal()),
      entryOf(CURD, 150, 'lunch', todayLocal()),
    ]
    const [rice, curd] = entries
    let changed: RecordedRequest | undefined
    const { user } = await openDiary(
      routes(
        todayWith(() => entries),
        {
          [`PUT /api/v1/diary/${rice.id}`]: (request) => {
            changed = request
            const updated = entryOf(COOKED_RICE, 250, 'dinner', todayLocal(), { id: rice.id })
            entries = [updated, curd]
            return { status: 200, body: updated }
          },
          [`DELETE /api/v1/diary/${curd.id}`]: () => {
            entries = entries.filter((entry) => entry.id !== curd.id)
            return { status: 204 }
          },
        },
      ),
    )

    await user.click(card('Lunch').getByRole('button', { name: 'Change Rice, white, cooked' }))
    const dialog = within(await screen.findByRole('dialog'))
    await user.selectOptions(dialog.getByRole('combobox', { name: 'Meal' }), 'dinner')
    const amount = dialog.getByRole('textbox', { name: 'Amount' })
    await user.clear(amount)
    await user.type(amount, '250')
    await user.click(dialog.getByRole('button', { name: 'Save' }))

    expect(await screen.findByText('Rice, white, cooked updated')).toBeInTheDocument()
    expect(changed?.body).toEqual({ meal_type: 'dinner', quantity_g: 250 })
    expect(await card('Dinner').findByText('Rice, white, cooked')).toBeInTheDocument()

    await user.click(
      card('Lunch').getByRole('button', { name: 'Remove Curd (plain yogurt, whole milk)' }),
    )
    expect(await screen.findByText('Removed Curd (plain yogurt, whole milk)')).toBeInTheDocument()
    await waitFor(() => expect(card('Lunch').getByText('Nothing logged yet.')).toBeInTheDocument())
  })

  it('logs the saved plan in one go, or one of its meals', async () => {
    const plan = samplePlan({ status: 'saved', is_active: true })
    const copies: unknown[] = []
    const { user } = await openDiary(
      routes(
        todayWith(() => []),
        {
          'GET /api/v1/diet/current': { status: 200, body: plan },
          'POST /api/v1/diary/copy-plan': (request) => {
            copies.push(request.body)
            return { status: 201, body: { added: 7, day: dayOf(todayLocal(), []) } }
          },
        },
      ),
    )

    await user.click(await screen.findByRole('button', { name: 'Log your saved plan' }))
    expect(await screen.findByText('Added your saved plan (7 foods)')).toBeInTheDocument()

    // The plan has breakfast, lunch and dinner, so the evening snack offers nothing.
    expect(card('Evening snack').queryByRole('button', { name: /Add from your plan/ })).toBeNull()
    await user.click(card('Dinner').getByRole('button', { name: /Add from your plan/ }))
    await waitFor(() =>
      expect(copies).toEqual([
        { entry_date: todayLocal() },
        { entry_date: todayLocal(), meal_type: 'dinner' },
      ]),
    )
  })

  it('moves between days and keeps the day in the address', async () => {
    const yesterday = addDays(todayLocal(), -1)
    const { user, router, requests } = await openDiary(routes(todayWith(() => [])))

    await user.click(screen.getByRole('button', { name: 'Previous day' }))

    expect(await screen.findByText('Yesterday')).toBeInTheDocument()
    expect(router.state.location.search).toBe(`?date=${yesterday}`)
    await waitFor(() =>
      expect(requests.some((r) => r.path === '/api/v1/diary' && dateOf(r) === yesterday)).toBe(
        true,
      ),
    )
    expect(screen.getByRole('heading', { name: 'Nothing logged on this day' })).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Today' }))
    expect(await screen.findByText('Today')).toBeInTheDocument()
    expect(router.state.location.search).toBe('')
  })

  it('ignores a future date in the address', async () => {
    await openDiary(routes(todayWith(() => [])), `/diary?date=${addDays(todayLocal(), 3)}`)
    expect(screen.getByText('Today')).toBeInTheDocument()
  })
})
