import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { COOKED_RICE, CURD, GHEE, RICE, calculatorRoute, searchRoute } from '@/test/fixtures/foods'
import type { RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'
import type { FoodSummary, Profile } from '@/types/api'

const PROTEIN_BAR: FoodSummary = {
  ...RICE,
  id: 900,
  name: 'Protein bar',
  kind: 'custom',
  category: { id: 15, slug: 'packaged', name: 'Packaged foods' },
  is_own: true,
  is_common: false,
  source: 'Your entry',
}

const FOODS = [RICE, CURD, COOKED_RICE, GHEE]
// ₹ per 100 g
const PRICES = { [RICE.id]: 5.5, [COOKED_RICE.id]: 1.93 }

function routes(foods = FOODS, profile: Profile = TEST_PROFILE) {
  return {
    'GET /api/v1/profile': { status: 200, body: profile },
    'GET /api/v1/foods': searchRoute(foods),
    'POST /api/v1/calculator/food': calculatorRoute(foods, PRICES),
  }
}

async function openCalculator(routeTable: Parameters<typeof signedInAs>[1] = routes()) {
  const session = signedInAs(TEST_USER, routeTable)
  const view = renderApp('/calculator')
  await screen.findByRole('heading', { level: 1, name: 'Calorie Calculator' })
  return { ...view, ...session }
}

const searchBox = () => screen.getByRole('combobox', { name: 'Add a food' })
const totals = () => within(screen.getByLabelText('Total nutrients'))
const calculations = (requests: RecordedRequest[]) =>
  requests.filter((request) => request.path === '/api/v1/calculator/food')

describe('calorie calculator', () => {
  it('adds a searched food and totals its nutrients with the source and an estimated cost', async () => {
    const { user, requests } = await openCalculator()

    await user.type(searchBox(), 'rice')
    await user.click(await screen.findByRole('option', { name: /Rice, raw, milled/ }))

    expect(screen.getByLabelText('Amount of Rice, raw, milled')).toHaveValue('100')
    expect(
      await screen.findByText('IFCT 2017 (ICMR-NIN), food code A015 · Raw'),
    ).toBeInTheDocument()
    expect(await screen.findByText('356')).toBeInTheDocument() // kcal total
    expect(totals().getByText('7.9 g')).toBeInTheDocument() // protein
    expect(screen.getByText('Estimated cost: ₹6')).toBeInTheDocument()
    expect(screen.getByText(/not a market price/)).toBeInTheDocument()
    expect(calculations(requests).at(-1)?.body).toEqual({
      items: [{ food_id: RICE.id, quantity_g: 100 }],
    })
  })

  it('counts servings for foods with a household measure and recalculates on change', async () => {
    const { user, requests } = await openCalculator()

    await user.type(searchBox(), 'cooked')
    await user.click(await screen.findByRole('option', { name: /Rice, white, cooked/ }))
    expect(screen.getByRole('combobox', { name: 'Unit for Rice, white, cooked' })).toHaveValue(
      'serving',
    )
    expect(await screen.findByText('197')).toBeInTheDocument() // 124.9 kcal × 1.58

    const amount = screen.getByLabelText('Amount of Rice, white, cooked')
    await user.clear(amount)
    await user.type(amount, '2')

    expect(await screen.findByText('395')).toBeInTheDocument()
    expect(calculations(requests).at(-1)?.body).toEqual({
      items: [{ food_id: COOKED_RICE.id, servings: 2 }],
    })
  })

  it('checks each amount before calculating', async () => {
    const { user, requests } = await openCalculator()
    await user.type(searchBox(), 'rice')
    await user.click(await screen.findByRole('option', { name: /Rice, raw, milled/ }))
    await screen.findByText('356')

    const amount = screen.getByLabelText('Amount of Rice, raw, milled')
    await user.clear(amount)
    await user.type(amount, '9000')

    expect(screen.getByText('At most 5000 g')).toBeInTheDocument()
    expect(amount).toHaveAttribute('aria-invalid', 'true')
    await new Promise((resolve) => setTimeout(resolve, 400))
    expect(
      calculations(requests).every((request) =>
        (request.body as { items: { quantity_g?: number }[] }).items.every(
          (item) => (item.quantity_g ?? 0) <= 5000,
        ),
      ),
    ).toBe(true)
  })

  it('moves through results with the arrow keys and picks one with Enter', async () => {
    const { user } = await openCalculator()

    await user.type(searchBox(), 'rice')
    // Until the search settles, the list still shows the everyday foods.
    await waitFor(() => expect(screen.getAllByRole('option')).toHaveLength(2))
    await user.keyboard('{ArrowDown}{Enter}')

    expect(await screen.findByLabelText('Amount of Rice, white, cooked')).toBeInTheDocument()
    expect(searchBox()).toHaveValue('')
    expect(screen.queryByRole('listbox')).not.toBeInTheDocument()
  })

  it('warns about your allergens and foods outside your diet', async () => {
    const vegan: Profile = { ...TEST_PROFILE, diet_preference: 'vegan', allergies: ['milk'] }
    const { user } = await openCalculator(routes(FOODS, vegan))

    await user.type(searchBox(), 'curd')
    const option = await screen.findByRole('option', { name: /Curd/ })
    expect(within(option).getByText('milk')).toBeInTheDocument()
    await user.click(option)

    expect(await screen.findByText('Contains milk (your allergy)')).toBeInTheDocument()
    expect(screen.getByText('Vegetarian: not in your diet')).toBeInTheDocument()
  })

  it('offers to add a food the database does not have', async () => {
    const { user } = await openCalculator()

    await user.type(searchBox(), 'quinoa puffs')

    expect(await screen.findByText('No foods match “quinoa puffs”.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Add it as your own food' })).toHaveAttribute(
      'href',
      '/calculator/foods/new',
    )
  })

  it('keeps the chosen foods when you leave and come back', async () => {
    const first = await openCalculator()
    await first.user.type(searchBox(), 'curd')
    await first.user.click(await screen.findByRole('option', { name: /Curd/ }))
    await screen.findByLabelText('Amount of Curd (plain yogurt, whole milk)')
    first.unmount()

    renderApp('/calculator')

    expect(
      await screen.findByLabelText('Amount of Curd (plain yogurt, whole milk)'),
    ).toBeInTheDocument()
  })

  it('lists your own foods and deletes one after confirmation', async () => {
    let foods = [...FOODS, PROTEIN_BAR]
    const { user, requests } = await openCalculator({
      ...routes(),
      'GET /api/v1/foods': (request) => searchRoute(foods)(request),
      'DELETE /api/v1/foods/custom/900': () => {
        foods = FOODS
        return { status: 204 }
      },
    })

    const own = within(
      (await screen.findByRole('heading', { name: 'Your foods and recipes' })).closest(
        '.rounded-card',
      ) as HTMLElement,
    )
    await user.click(await own.findByRole('button', { name: 'Delete Protein bar' }))
    const dialog = within(screen.getByRole('dialog'))
    await user.click(dialog.getByRole('button', { name: 'Delete' }))

    expect(await screen.findByText('Protein bar deleted')).toBeInTheDocument()
    expect(requests.some((request) => request.method === 'DELETE')).toBe(true)
    await waitFor(() => expect(own.getByText('Nothing here yet')).toBeInTheDocument())
  })
})
