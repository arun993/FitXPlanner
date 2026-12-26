import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { addDays, todayLocal } from '@/lib/dates'
import { weekStart } from '@/lib/workouts'
import { samplePlan, summaryOf } from '@/test/fixtures/diet'
import { CATEGORIES } from '@/test/fixtures/foods'
import { errorBody, type RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'
import type { GroceryItem, GroceryList } from '@/types/api'

type Routes = Parameters<typeof signedInAs>[1]

const THIS_WEEK = weekStart(todayLocal())
const CEREALS = { slug: 'cereals-millets', name: 'Cereals and millets' }
const DAIRY = { slug: 'dairy', name: 'Milk and dairy' }

function item(id: number, name: string, changes: Partial<GroceryItem> = {}): GroceryItem {
  return {
    id,
    name,
    food_id: id + 500,
    category: CEREALS,
    quantity: 1,
    unit: 'kg',
    units: ['g', 'kg'],
    estimated_cost_inr: 48,
    is_purchased: false,
    is_custom: false,
    ...changes,
  }
}

function listOf(items: GroceryItem[], changes: Partial<GroceryList> = {}): GroceryList {
  const priced = items.filter((i) => i.estimated_cost_inr !== null)
  const total = priced.reduce((sum, i) => sum + (i.estimated_cost_inr ?? 0), 0)
  const bought = priced
    .filter((i) => i.is_purchased)
    .reduce((s, i) => s + (i.estimated_cost_inr ?? 0), 0)
  return {
    id: 3,
    name: 'Week of 21 December 2026',
    week_start: THIS_WEEK,
    week_end: addDays(THIS_WEEK, 6),
    days: 7,
    diet_plan_id: 7,
    diet_plan_name: 'Vegetarian plan, 1,980 kcal a day',
    weekly_budget_inr: 1050,
    totals: {
      is_estimate: true,
      estimated_total_inr: total,
      purchased_inr: bought,
      to_buy_inr: total - bought,
      remaining_budget_inr: 1050 - total,
      unpriced_items: items.length - priced.length,
    },
    cost_basis: 'FitPlanner estimates',
    items,
    created_at: '2026-12-21T08:00:00Z',
    updated_at: '2026-12-21T08:00:00Z',
    ...changes,
  }
}

const ATTA = item(1, 'Wheat flour, atta', { quantity: 3.2, estimated_cost_inr: 153.6 })
const RICE = item(2, 'Rice, raw, milled', { quantity: 3.7, estimated_cost_inr: 207.2 })
const MILK = item(3, 'Milk, whole, Cow', {
  category: DAIRY,
  quantity: 2,
  unit: 'l',
  units: ['ml', 'l'],
  estimated_cost_inr: 128,
})

function routes(list: GroceryList | null, extra: Routes = {}): Routes {
  const plan = samplePlan({ status: 'saved', is_active: true })
  return {
    'GET /api/v1/profile': { status: 200, body: TEST_PROFILE },
    'GET /api/v1/food-categories': { status: 200, body: CATEGORIES },
    'GET /api/v1/foods/categories': { status: 200, body: CATEGORIES },
    'GET /api/v1/diet/history': {
      status: 200,
      body: { items: [summaryOf(plan)], total: 1, limit: 50, offset: 0 },
    },
    'GET /api/v1/grocery': (request) => {
      const week = new URLSearchParams(request.search).get('week_start')
      return list && week === list.week_start
        ? { status: 200, body: list }
        : { status: 404, body: errorBody('not_found', 'You have no grocery list yet.') }
    },
    ...extra,
  }
}

async function openGrocery(routeTable: Routes) {
  const session = signedInAs(TEST_USER, routeTable)
  const view = renderApp('/grocery')
  await screen.findByRole('heading', { level: 1, name: 'Grocery Planner' })
  return { ...view, ...session }
}

describe('the grocery planner', () => {
  it('makes this week’s list from the plan you follow', async () => {
    let sent: RecordedRequest | undefined
    const made = listOf([ATTA, RICE, MILK])
    const { user } = await openGrocery(
      routes(null, {
        'POST /api/v1/grocery/generate': (request) => {
          sent = request
          return { status: 201, body: made }
        },
      }),
    )

    expect(
      await screen.findByRole('heading', { name: 'No list for this week yet' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: 'Diet plan' })).toHaveDisplayValue(
      /the plan you follow/,
    )
    await user.click(screen.getByRole('button', { name: 'Make the grocery list' }))

    expect(await screen.findByText('Your grocery list is ready')).toBeInTheDocument()
    expect(sent?.body).toEqual({ week_start: THIS_WEEK, diet_plan_id: 7 })
    const cereals = within(screen.getByRole('list', { name: 'Cereals and millets' }))
    expect(cereals.getByText('Wheat flour, atta')).toBeInTheDocument()
    expect(screen.getByRole('list', { name: 'Milk and dairy' })).toHaveTextContent('₹128')
    expect(screen.getByRole('combobox', { name: 'Unit of Milk, whole, Cow' })).toHaveValue('l')
    // ₹488.80 of ₹1,050: ₹561 left.
    expect(screen.getByRole('progressbar', { name: 'Estimated total' })).toHaveAttribute(
      'aria-valuetext',
      '₹489 of ₹1,050',
    )
    expect(screen.getByText('Left in budget').nextSibling).toHaveTextContent('₹561')
  })

  it('points to the Diet Planner without a saved plan', async () => {
    await openGrocery({
      ...routes(null),
      'GET /api/v1/diet/history': {
        status: 200,
        body: { items: [], total: 0, limit: 50, offset: 0 },
      },
    })
    expect(
      await screen.findByRole('heading', { name: 'Save a diet plan first' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Go to the Diet Planner' })).toHaveAttribute(
      'href',
      '/diet',
    )
  })

  it('marks items bought, changes quantities and removes items', async () => {
    let current = listOf([ATTA, RICE, MILK])
    const puts: unknown[] = []
    const { user } = await openGrocery(
      routes(current, {
        'GET /api/v1/grocery': () => ({ status: 200, body: current }),
        [`PUT /api/v1/grocery/items/${ATTA.id}`]: (request) => {
          puts.push(request.body)
          const body = request.body as GroceryItem
          current = listOf([
            { ...ATTA, ...body, estimated_cost_inr: body.quantity * 48 },
            RICE,
            MILK,
          ])
          return { status: 200, body: current }
        },
        [`DELETE /api/v1/grocery/items/${RICE.id}`]: () => {
          current = listOf(current.items.filter((i) => i.id !== RICE.id))
          return { status: 204 }
        },
      }),
    )

    await user.click(await screen.findByRole('checkbox', { name: 'Bought Wheat flour, atta' }))
    await waitFor(() =>
      expect(screen.getByRole('checkbox', { name: 'Bought Wheat flour, atta' })).toBeChecked(),
    )
    expect(puts[0]).toEqual({ quantity: 3.2, unit: 'kg', is_purchased: true })
    expect(screen.getByText('Bought').nextSibling).toHaveTextContent('₹154')

    const quantity = screen.getByRole('textbox', { name: 'Quantity of Wheat flour, atta' })
    await user.clear(quantity)
    await user.type(quantity, '5{Enter}')
    await waitFor(() => expect(puts[1]).toEqual({ quantity: 5, unit: 'kg', is_purchased: true }))
    const cereals = within(screen.getByRole('list', { name: 'Cereals and millets' }))
    expect(await cereals.findByText('₹240')).toBeInTheDocument()
    expect(screen.getByText('Bought').nextSibling).toHaveTextContent('₹240')

    await user.click(screen.getByRole('checkbox', { name: 'Hide what I have bought' }))
    expect(screen.queryByText('Wheat flour, atta')).toBeNull()

    await user.click(screen.getByRole('button', { name: 'Remove Rice, raw, milled' }))
    expect(await screen.findByText('Removed Rice, raw, milled')).toBeInTheDocument()
    await waitFor(() => expect(screen.queryByText('Rice, raw, milled')).toBeNull())
  })

  it('adds your own item with a cost', async () => {
    let added: RecordedRequest | undefined
    const tea = item(9, 'Tea', {
      food_id: null,
      category: null,
      is_custom: true,
      quantity: 250,
      unit: 'g',
      units: ['g', 'kg', 'ml', 'l', 'piece', 'pack'],
      estimated_cost_inr: 120,
    })
    const { user } = await openGrocery(
      routes(listOf([ATTA]), {
        'POST /api/v1/grocery/items': (request) => {
          added = request
          return { status: 201, body: listOf([ATTA, tea]) }
        },
      }),
    )

    const form = within(await screen.findByRole('form', { name: 'Add your own item' }))
    await user.click(form.getByRole('button', { name: 'Add to the list' }))
    expect(form.getByText('Enter what to buy')).toBeInTheDocument()
    await user.type(form.getByRole('textbox', { name: 'Item' }), 'Tea')
    await user.clear(form.getByRole('textbox', { name: 'Quantity' }))
    await user.type(form.getByRole('textbox', { name: 'Quantity' }), '250')
    await user.selectOptions(form.getByRole('combobox', { name: 'Unit' }), 'g')
    await user.type(form.getByRole('textbox', { name: /Your cost estimate/ }), '120')
    await user.click(form.getByRole('button', { name: 'Add to the list' }))

    expect(await screen.findByText('Added Tea')).toBeInTheDocument()
    expect(added?.body).toEqual({
      list_id: 3,
      name: 'Tea',
      quantity: 250,
      unit: 'g',
      category_slug: null,
      estimated_cost_inr: 120,
    })
    const other = within(screen.getByRole('list', { name: 'Other' }))
    expect(other.getByText('Added by you')).toBeInTheDocument()
    expect(form.getByRole('textbox', { name: 'Item' })).toHaveValue('')
  })

  it('moves between weeks', async () => {
    const { user, requests } = await openGrocery(routes(listOf([ATTA])))
    expect(await screen.findByText(/^This week ·/)).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Next week' }))
    expect(await screen.findByText(/^Next week ·/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Next week' })).toBeDisabled()
    expect(
      await screen.findByRole('heading', { name: 'No list for next week yet' }),
    ).toBeInTheDocument()
    expect(requests.some((r) => r.search === `?week_start=${addDays(THIS_WEEK, 7)}`)).toBe(true)

    await user.click(screen.getByRole('button', { name: 'This week' }))
    expect(await screen.findByText('Wheat flour, atta')).toBeInTheDocument()
  })
})
