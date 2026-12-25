import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { ATTA, PRICES, samplePlan } from '@/test/fixtures/diet'
import { COOKED_RICE, CURD, GHEE, RICE, detailOf, searchRoute } from '@/test/fixtures/foods'
import { errorBody, type RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'
import type { DietPlan, DietPlanUpdate } from '@/types/api'

const WARNING = {
  code: 'protein_short',
  severity: 'caution' as const,
  message: 'Protein is 12 g below your 60 g target.',
}

const NO_PLAN = { status: 404, body: errorBody('not_found', 'You have no diet plan yet.') }

function routes(current: DietPlan | null, extra: Parameters<typeof signedInAs>[1] = {}) {
  return {
    'GET /api/v1/profile': { status: 200, body: TEST_PROFILE },
    'GET /api/v1/diet/current': current ? { status: 200, body: current } : NO_PLAN,
    'GET /api/v1/foods': searchRoute([RICE, CURD, GHEE, ATTA]),
    ...extra,
  }
}

async function openPlanner(routeTable: Parameters<typeof signedInAs>[1]) {
  const session = signedInAs(TEST_USER, routeTable)
  const view = renderApp('/diet')
  await screen.findByRole('heading', { level: 1, name: 'Diet Planner' })
  return { ...view, ...session }
}

const calories = () => screen.getByRole('progressbar', { name: 'Calories' })
const cost = () => screen.getByRole('progressbar', { name: 'Estimated cost' })
const mealFoods = (meal: string) => within(screen.getByRole('list', { name: `${meal} foods` }))
const findMeal = async (meal: string) =>
  within(await screen.findByRole('list', { name: `${meal} foods` }))

describe('diet planner', () => {
  it('offers to generate a plan, then shows it meal by meal', async () => {
    const plan = samplePlan()
    const { user, requests } = await openPlanner(
      routes(null, { 'POST /api/v1/diet/generate': { status: 201, body: plan } }),
    )

    await user.click(await screen.findByRole('button', { name: 'Generate my plan' }))

    expect(await screen.findByText('Your new plan is ready')).toBeInTheDocument()
    expect(screen.getByText('Not saved yet')).toBeInTheDocument()
    for (const meal of ['Breakfast', 'Lunch', 'Dinner']) {
      expect(screen.getByRole('heading', { name: meal })).toBeInTheDocument()
    }
    expect(mealFoods('Lunch').getByText('flour for 3 rotis')).toBeInTheDocument()
    expect(calories()).toHaveAttribute('aria-valuetext', '1,325 of 1,500 kcal')
    expect(cost()).toHaveAttribute('aria-valuetext', '₹47 of ₹150 a day')
    expect(requests.find((r) => r.path === '/api/v1/diet/generate')?.method).toBe('POST')
  })

  it('updates the totals while grams are edited, and can discard the edits', async () => {
    const { user } = await openPlanner(routes(samplePlan({ warnings: [WARNING] })))
    await screen.findByText(WARNING.message)

    const dal = await (await findMeal('Dinner')).findByLabelText('Toor dal, boiled')
    await user.clear(dal)
    await user.type(dal, '250')

    // 100 g more toor dal is 114.6 kcal more.
    expect(calories()).toHaveAttribute('aria-valuetext', '1,439 of 1,500 kcal')
    expect(screen.getByText('You have unsaved changes.')).toBeInTheDocument()
    expect(screen.getByText('Including your unsaved changes.')).toBeInTheDocument()
    expect(screen.queryByText(WARNING.message)).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Discard' }))
    expect(calories()).toHaveAttribute('aria-valuetext', '1,325 of 1,500 kcal')
    expect(dal).toHaveValue('150')
  })

  it('checks the grams before saving', async () => {
    const { user } = await openPlanner(routes(samplePlan()))
    const curd = await (
      await findMeal('Breakfast')
    ).findByLabelText('Curd (plain yogurt, whole milk)')

    await user.clear(curd)
    await user.type(curd, '2500')

    expect(screen.getByText('Enter 1 to 2,000 g')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Save plan' })).toBeDisabled()
  })

  it('saves the plan as the current plan with the edited grams', async () => {
    let saved: RecordedRequest | undefined
    const plan = samplePlan()
    const { user } = await openPlanner(
      routes(plan, {
        'PUT /api/v1/diet/7': (request) => {
          saved = request
          return { status: 200, body: { ...plan, status: 'saved', is_active: true } }
        },
      }),
    )
    const rice = await (await findMeal('Breakfast')).findByLabelText('Rice, white, cooked')
    await user.clear(rice)
    await user.type(rice, '225')

    await user.click(screen.getByRole('button', { name: 'Save plan' }))

    expect(await screen.findByText('Saved as your current plan')).toBeInTheDocument()
    const body = saved?.body as DietPlanUpdate
    expect(body).toMatchObject({ name: plan.name, status: 'saved', is_active: true })
    expect(body.meals[0]).toEqual({
      meal_type: 'breakfast',
      items: [
        { food_id: COOKED_RICE.id, quantity_g: 225 },
        { food_id: CURD.id, quantity_g: 150 },
      ],
    })
  })

  it('adds a food to a meal with its estimated cost, and keeps at least one food', async () => {
    let saved: RecordedRequest | undefined
    const plan = samplePlan({ status: 'saved', is_active: true })
    const { user } = await openPlanner(
      routes(plan, {
        'GET /api/v1/foods/470': {
          status: 200,
          body: detailOf(GHEE, {
            cost: {
              is_estimate: true,
              basis: 'Test prices',
              per_100g_inr: PRICES[GHEE.id],
              per_serving_inr: 8.32,
              price_inr: 650,
              price_quantity_g: 1000,
              price_unit_label: '1 kg',
              is_your_price: false,
            },
          }),
        },
        'PUT /api/v1/diet/7': (request) => {
          saved = request
          return { status: 200, body: plan }
        },
      }),
    )
    await screen.findByText('Current plan')
    const dinner = screen.getByRole('heading', { name: 'Dinner' }).closest('.rounded-card')
    await user.click(within(dinner as HTMLElement).getByRole('button', { name: 'Add a food' }))
    await user.type(screen.getByRole('combobox', { name: 'Add a food to dinner' }), 'ghee')
    await user.click(await screen.findByRole('option', { name: /Ghee/ }))

    // One tablespoon (12.8 g) of ghee at ₹65 per 100 g.
    const ghee = await mealFoods('Dinner').findByLabelText('Ghee')
    expect(ghee).toHaveValue('12.8')
    const gheeRow = within(ghee.closest('li') as HTMLElement)
    expect(await gheeRow.findByText('Estimated ₹8')).toBeInTheDocument()
    expect(gheeRow.getByText('1 × tbsp')).toBeInTheDocument()

    const breakfastRemove = mealFoods('Breakfast').getByRole('button', {
      name: 'Remove Curd (plain yogurt, whole milk)',
    })
    await user.click(breakfastRemove)
    expect(
      mealFoods('Breakfast').getByRole('button', { name: 'Remove Rice, white, cooked' }),
    ).toBeDisabled()

    await user.click(screen.getByRole('button', { name: 'Save changes' }))
    await screen.findByText('Plan saved')
    const body = saved?.body as DietPlanUpdate
    expect(body.meals[0].items).toHaveLength(1)
    expect(body.meals[2].items.at(-1)).toEqual({ food_id: GHEE.id, quantity_g: 12.8 })
    expect(body).toMatchObject({ status: 'saved', is_active: true })
  })

  it('asks before replacing an unsaved plan with a new one', async () => {
    const replacement = samplePlan({ id: 8, name: 'Second plan' })
    const { user, requests } = await openPlanner(
      routes(samplePlan(), { 'POST /api/v1/diet/generate': { status: 201, body: replacement } }),
    )

    await user.click(await screen.findByRole('button', { name: 'Generate a new plan' }))
    const dialog = within(await screen.findByRole('dialog'))
    expect(dialog.getByText('The new plan replaces this unsaved one.')).toBeInTheDocument()
    expect(requests.some((r) => r.path === '/api/v1/diet/generate')).toBe(false)
    await user.click(dialog.getByRole('button', { name: 'Generate' }))

    expect(await screen.findByRole('heading', { name: 'Second plan' })).toBeInTheDocument()
  })

  it('explains when no plan can be made', async () => {
    const message =
      'FitPlanner could not build a breakfast from foods that fit your diet, allergies and dislikes.'
    const { user } = await openPlanner(
      routes(null, {
        'POST /api/v1/diet/generate': { status: 422, body: errorBody('validation_error', message) },
      }),
    )

    await user.click(await screen.findByRole('button', { name: 'Generate my plan' }))

    expect(await screen.findByText(message)).toBeInTheDocument()
    expect(screen.getByText('No plan could be made')).toBeInTheDocument()
  })

  it('renames a plan', async () => {
    let saved: RecordedRequest | undefined
    const plan = samplePlan({ status: 'saved', is_active: true })
    const { user } = await openPlanner(
      routes(plan, {
        'PUT /api/v1/diet/7': (request) => {
          saved = request
          return { status: 200, body: { ...plan, name: 'Weekday plan' } }
        },
      }),
    )

    await user.click(await screen.findByRole('button', { name: 'Rename' }))
    const name = within(screen.getByRole('dialog')).getByLabelText('Plan name')
    await user.clear(name)
    await user.type(name, 'Weekday plan')
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Rename' }))

    expect(await screen.findByText('Plan renamed')).toBeInTheDocument()
    expect(saved?.body).toMatchObject({ name: 'Weekday plan', status: 'saved', is_active: true })
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  })
})
