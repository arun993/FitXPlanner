import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { mealOf, samplePlan, TOOR_DAL } from '@/test/fixtures/diet'
import { COOKED_RICE, CURD, RICE, searchRoute } from '@/test/fixtures/foods'
import type { RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'
import type {
  DietPlan,
  FoodAlternatives,
  FoodSummary,
  FoodValuePage,
  MealOptions,
} from '@/types/api'

const MOONG: FoodSummary = { ...TOOR_DAL, id: 519, name: 'Moong dal, boiled' }

function valuePage(metric: 'protein' | 'kcal'): FoodValuePage {
  return {
    metric,
    note: 'Using your prices where you set them; other prices are FitPlanner estimates.',
    items: [
      {
        food: { ...RICE, id: 600, name: metric === 'protein' ? 'Soya chunks' : 'Bajra' },
        cost_per_100g_inr: 18,
        per_rupee: metric === 'protein' ? 2.86 : 87,
        is_your_price: false,
      },
    ],
  }
}

function routes(plan: DietPlan, extra: Parameters<typeof signedInAs>[1] = {}) {
  return {
    'GET /api/v1/profile': { status: 200, body: TEST_PROFILE },
    'GET /api/v1/diet/current': { status: 200, body: plan },
    'GET /api/v1/foods': searchRoute([RICE, CURD]),
    'GET /api/v1/foods/value': (request: RecordedRequest) => ({
      status: 200,
      body: valuePage(new URLSearchParams(request.search).get('metric') as 'protein' | 'kcal'),
    }),
    ...extra,
  }
}

async function openPlanner(routeTable: Parameters<typeof signedInAs>[1]) {
  const session = signedInAs(TEST_USER, routeTable)
  const view = renderApp('/diet')
  await screen.findByRole('list', { name: 'Dinner foods' })
  return { ...view, ...session }
}

const meal = (name: string) => within(screen.getByRole('list', { name: `${name} foods` }))

describe('replacing a food', () => {
  it('compares substitutes side by side and swaps the chosen one', async () => {
    const plan = samplePlan({ status: 'saved', is_active: true })
    const dal = plan.meals[2].items[1] // 150 g toor dal at dinner
    const alternatives: FoodAlternatives = {
      item_id: dal.id,
      match_by: 'protein',
      current: { ...dal, change: { kcal: 0, protein_g: 0, cost_inr: 0 } },
      alternatives: [
        {
          food: MOONG,
          quantity_g: 150,
          nutrients: { ...dal.nutrients, kcal: 148 },
          cost_inr: 5.3,
          change: { kcal: -23.9, protein_g: -0.4, cost_inr: -3.0 },
        },
      ],
    }
    const swapped = samplePlan({
      status: 'saved',
      is_active: true,
      updated_at: '2026-12-25T10:00:00Z',
      meals: [
        ...plan.meals.slice(0, 2),
        mealOf('dinner', 'Rice and moong dal', 450, [
          [COOKED_RICE, 200],
          [MOONG, 150],
        ]),
      ],
    })
    let replaced: RecordedRequest | undefined
    const { user } = await openPlanner(
      routes(plan, {
        [`GET /api/v1/diet/7/items/${dal.id}/alternatives`]: { status: 200, body: alternatives },
        [`POST /api/v1/diet/7/items/${dal.id}/replace`]: (request) => {
          replaced = request
          return { status: 200, body: swapped }
        },
      }),
    )

    await user.click(meal('Dinner').getByRole('button', { name: 'Replace Toor dal, boiled' }))

    const dialog = within(await screen.findByRole('dialog'))
    expect(
      await dialog.findByText(/Each option gives about the same protein as 150 g of toor dal/),
    ).toBeInTheDocument()
    const table = within(dialog.getByRole('table'))
    expect(table.getByText('now')).toBeInTheDocument()
    expect(table.getByText('₹3 cheaper')).toBeInTheDocument()
    expect(table.getByText('−24 kcal')).toBeInTheDocument()
    await user.click(table.getByRole('button', { name: 'Use Moong dal, boiled' }))

    expect(
      await screen.findByText('Toor dal, boiled replaced with Moong dal, boiled'),
    ).toBeInTheDocument()
    expect(replaced?.body).toEqual({ food_id: MOONG.id })
    expect(await meal('Dinner').findByText('Moong dal, boiled')).toBeInTheDocument()
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  })

  it('waits until edits are saved or discarded', async () => {
    const { user } = await openPlanner(routes(samplePlan()))

    const rice = meal('Dinner').getByLabelText('Rice, white, cooked')
    await user.clear(rice)
    await user.type(rice, '250')

    expect(
      meal('Dinner').getByRole('button', { name: 'Replace Rice, white, cooked' }),
    ).toBeDisabled()
    expect(
      screen.getByText('Save or discard your changes to compare other foods and meals.'),
    ).toBeInTheDocument()
    const dinner = screen.getByRole('heading', { name: 'Dinner' }).closest('.rounded-card')
    expect(
      within(dinner as HTMLElement).getByRole('button', { name: 'Other meals' }),
    ).toBeDisabled()
  })
})

describe('replacing a meal', () => {
  it('shows the meal now and the options, then uses the chosen one', async () => {
    const plan = samplePlan()
    const options: MealOptions = {
      meal_type: 'lunch',
      target_kcal: 600,
      current: {
        template_key: 'roti-toor',
        name: plan.meals[1].name,
        items: plan.meals[1].items,
        totals: plan.meals[1].totals,
        cost_inr: plan.meals[1].cost_inr,
        change: { kcal: 0, protein_g: 0, cost_inr: 0 },
      },
      options: [
        {
          template_key: 'curd-rice',
          name: 'Curd rice and salad',
          items: [
            { food: COOKED_RICE, quantity_g: 300, nutrients: plan.meals[0].totals, cost_inr: 6 },
          ],
          totals: { ...plan.meals[0].totals, kcal: 590 },
          cost_inr: 14,
          change: { kcal: 28.3, protein_g: -6, cost_inr: -4.6 },
        },
      ],
    }
    let replaced: RecordedRequest | undefined
    const { user } = await openPlanner(
      routes(plan, {
        'GET /api/v1/diet/7/meals/lunch/options': { status: 200, body: options },
        'POST /api/v1/diet/7/replace-meal': (request) => {
          replaced = request
          return { status: 200, body: { ...plan, updated_at: '2026-12-25T11:00:00Z' } }
        },
      }),
    )
    const lunch = screen.getByRole('heading', { name: 'Lunch' }).closest('.rounded-card')

    await user.click(within(lunch as HTMLElement).getByRole('button', { name: 'Other meals' }))

    const dialog = within(await screen.findByRole('dialog'))
    expect(
      await dialog.findByRole('region', { name: `Now: ${plan.meals[1].name}` }),
    ).toBeInTheDocument()
    const option = within(dialog.getByRole('region', { name: 'Curd rice and salad' }))
    expect(option.getByText('₹5 cheaper')).toBeInTheDocument()
    expect(option.getByText(/\+28 kcal · −6 g protein/)).toBeInTheDocument()
    await user.click(option.getByRole('button', { name: 'Use this meal' }))

    expect(await screen.findByText('Lunch: Curd rice and salad')).toBeInTheDocument()
    expect(replaced?.body).toEqual({ meal_type: 'lunch', template_key: 'curd-rice' })
  })
})

describe('best value for money', () => {
  it('ranks protein per ₹10 and switches to energy', async () => {
    const { user, requests } = await openPlanner(routes(samplePlan()))

    const protein = await screen.findByRole('list', { name: 'Most g protein per rupee' })
    expect(within(protein).getByText('Soya chunks')).toBeInTheDocument()
    expect(within(protein).getByText('28.6 g protein')).toBeInTheDocument()

    await user.click(screen.getByRole('tab', { name: 'Energy' }))

    const energy = await screen.findByRole('list', { name: 'Most kcal per rupee' })
    expect(within(energy).getByText('870 kcal')).toBeInTheDocument()
    expect(requests.some((r) => r.search.includes('metric=kcal'))).toBe(true)
    expect(screen.getByRole('link', { name: 'Set the prices you pay' })).toHaveAttribute(
      'href',
      '/calculator/prices',
    )
  })
})
