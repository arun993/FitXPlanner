import { screen, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { CATEGORIES, RICE, calculatorRoute, detailOf, searchRoute } from '@/test/fixtures/foods'
import { errorBody, type RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'
import type { FoodDetail } from '@/types/api'

const BAR: FoodDetail = detailOf({
  ...RICE,
  id: 900,
  name: 'Protein bar',
  kind: 'custom',
  category: { id: 15, slug: 'packaged', name: 'Packaged foods' },
  diet_class: 'vegetarian',
  preparation: 'packaged',
  meal_role: 'other',
  serving_unit: 'bar',
  serving_size_g: 60,
  per_100g: {
    kcal: 415,
    protein_g: 30,
    carbs_g: 40,
    fat_g: 15,
    fibre_g: 0,
    sugar_g: null,
    sodium_mg: null,
    calcium_mg: null,
    iron_mg: null,
  },
  allergens: ['peanut'],
  source: 'Your entry',
  is_common: false,
  is_own: true,
})

const routes = {
  'GET /api/v1/profile': { status: 200, body: TEST_PROFILE },
  'GET /api/v1/foods/categories': { status: 200, body: CATEGORIES },
  'GET /api/v1/foods': searchRoute([RICE]),
}

async function openForm(path = '/calculator/foods/new', extra = {}) {
  const session = signedInAs(TEST_USER, { ...routes, ...extra })
  const view = renderApp(path)
  await screen.findByRole('textbox', { name: 'Name' })
  return { ...view, ...session }
}

const box = (name: string) => screen.getByRole('textbox', { name })

describe('custom food form', () => {
  it('checks the calories against the macronutrients, whatever the order of typing', async () => {
    const { user } = await openForm()

    await user.type(box('Energy'), '200')
    await user.type(box('Protein'), '30')
    await user.type(box('Carbohydrate'), '40')
    await user.type(box('Fat'), '15')

    // 4 × 30 + 4 × 40 + 9 × 15 = 415 kcal
    expect(await screen.findByText(/= 415 kcal\. Check the label\./)).toBeInTheDocument()

    await user.clear(box('Energy'))
    await user.type(box('Energy'), '410')
    await waitFor(() => expect(screen.queryByText(/Check the label/)).not.toBeInTheDocument())
    expect(screen.getByText('From the macronutrients: 415 kcal')).toBeInTheDocument()
  })

  it('saves the food and adds it to the calculator', async () => {
    let saved: RecordedRequest | undefined
    const { user, router, requests } = await openForm('/calculator/foods/new', {
      'POST /api/v1/foods/custom': (request: RecordedRequest) => {
        saved = request
        return { status: 201, body: BAR }
      },
      'POST /api/v1/calculator/food': calculatorRoute([BAR]),
    })

    await user.type(box('Name'), 'Protein bar')
    await user.clear(box('Serving unit'))
    await user.type(box('Serving unit'), 'bar')
    await user.clear(box('One serving weighs'))
    await user.type(box('One serving weighs'), '60')
    await user.type(box('Energy'), '415')
    await user.type(box('Protein'), '30')
    await user.type(box('Carbohydrate'), '40')
    await user.type(box('Fat'), '15')
    await user.click(screen.getByRole('checkbox', { name: 'Peanuts' }))
    await user.type(box('Price'), '100')
    await user.type(box('Buys'), '60')
    await user.click(screen.getByRole('button', { name: 'Add food' }))

    expect(await screen.findByText('Protein bar added')).toBeInTheDocument()
    expect(saved?.body).toEqual({
      name: 'Protein bar',
      category_slug: 'packaged',
      diet_class: 'vegetarian',
      preparation: 'packaged',
      meal_role: 'other',
      serving_unit: 'bar',
      serving_size_g: 60,
      per_100g: {
        protein_g: 30,
        carbs_g: 40,
        fat_g: 15,
        fibre_g: 0,
        sugar_g: null,
        sodium_mg: null,
        calcium_mg: null,
        iron_mg: null,
        kcal: 415,
      },
      allergens: ['peanut'],
      price_inr: 100,
      price_quantity_g: 60,
      price_unit_label: null,
      source_ref: null,
      notes: null,
    })
    await waitFor(() => expect(router.state.location.pathname).toBe('/calculator'))
    expect(await screen.findByLabelText('Amount of Protein bar')).toHaveValue('1')
    await waitFor(() =>
      expect(requests.some((request) => request.path === '/api/v1/calculator/food')).toBe(true),
    )
  })

  it('asks for both the price and the quantity it buys', async () => {
    const { user } = await openForm()

    await user.type(box('Price'), '100')
    await user.click(screen.getByRole('button', { name: 'Add food' }))

    expect(
      await screen.findByText('Enter both the price and the quantity it buys, or neither'),
    ).toBeInTheDocument()
  })

  it('shows a name the API rejects next to the name box', async () => {
    const message = 'You already have a food or recipe with this name.'
    const { user } = await openForm('/calculator/foods/new', {
      'POST /api/v1/foods/custom': {
        status: 409,
        body: errorBody('conflict', message, [{ field: 'body.name', message }]),
      },
    })

    await user.type(box('Name'), 'Protein bar')
    await user.type(box('Energy'), '415')
    await user.type(box('Protein'), '30')
    await user.type(box('Carbohydrate'), '40')
    await user.type(box('Fat'), '15')
    await user.click(screen.getByRole('button', { name: 'Add food' }))

    expect(await screen.findByText(message)).toBeInTheDocument()
    expect(box('Name')).toHaveAttribute('aria-invalid', 'true')
  })

  it('edits your own food', async () => {
    let saved: RecordedRequest | undefined
    const { user } = await openForm('/calculator/foods/900/edit', {
      'GET /api/v1/foods/900': { status: 200, body: BAR },
      'PUT /api/v1/foods/custom/900': (request: RecordedRequest) => {
        saved = request
        return { status: 200, body: BAR }
      },
    })

    expect(box('Name')).toHaveValue('Protein bar')
    expect(screen.getByRole('checkbox', { name: 'Peanuts' })).toBeChecked()
    await user.clear(box('Fat'))
    await user.type(box('Fat'), '10')
    await user.clear(box('Energy'))
    await user.type(box('Energy'), '370')
    await user.click(screen.getByRole('button', { name: 'Save changes' }))

    expect(await screen.findByText('Protein bar saved')).toBeInTheDocument()
    expect(saved?.body).toMatchObject({ per_100g: { fat_g: 10, kcal: 370 } })
  })

  it('does not offer to edit a food from the database', async () => {
    signedInAs(TEST_USER, {
      ...routes,
      'GET /api/v1/foods/15': { status: 200, body: detailOf(RICE) },
    })
    renderApp('/calculator/foods/15/edit')

    expect(await screen.findByText('This food cannot be edited')).toBeInTheDocument()
    expect(screen.queryByRole('textbox', { name: 'Name' })).not.toBeInTheDocument()
  })
})
