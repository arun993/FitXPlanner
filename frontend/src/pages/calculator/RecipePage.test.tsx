import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import {
  CATEGORIES,
  GHEE,
  RICE,
  calculatorRoute,
  detailOf,
  searchRoute,
} from '@/test/fixtures/foods'
import { errorBody, type RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'

const FOODS = [RICE, GHEE]

function routes(extra = {}) {
  return {
    'GET /api/v1/profile': { status: 200, body: TEST_PROFILE },
    'GET /api/v1/foods/categories': { status: 200, body: CATEGORIES },
    'GET /api/v1/foods': searchRoute(FOODS),
    'POST /api/v1/calculator/food': calculatorRoute(FOODS, { [RICE.id]: 5.5, [GHEE.id]: 65 }),
    ...extra,
  }
}

async function openRecipe(extra = {}, path = '/calculator/recipes/new') {
  const session = signedInAs(TEST_USER, routes(extra))
  const view = renderApp(path)
  await screen.findByRole('textbox', { name: 'Name' })
  return { ...view, ...session }
}

const box = (name: string) => screen.getByRole('textbox', { name })
const ingredientSearch = () => screen.getByRole('combobox', { name: 'Add an ingredient' })

describe('recipe builder', () => {
  it('previews the nutrition from the ingredients and the cooked weight, then saves', async () => {
    let saved: RecordedRequest | undefined
    const { user } = await openRecipe({
      'POST /api/v1/foods/recipes': (request: RecordedRequest) => {
        saved = request
        return { status: 201, body: detailOf({ ...RICE, id: 950, name: 'Ghee rice' }) }
      },
    })

    await user.type(box('Name'), 'Ghee rice')
    await user.type(ingredientSearch(), 'rice')
    await user.click(await screen.findByRole('option', { name: /Rice, raw, milled/ }))
    await user.type(ingredientSearch(), 'ghee')
    await user.click(await screen.findByRole('option', { name: /Ghee/ }))
    const ghee = screen.getByLabelText('Ghee')
    await user.clear(ghee)
    await user.type(ghee, '10')
    await user.type(box('Cooked weight'), '300')
    await user.clear(box('Servings'))
    await user.type(box('Servings'), '2')

    expect(screen.getByText('Ingredients weigh 110 g in total.')).toBeInTheDocument()
    // (356.4 + 88.43) kcal: 222 per serving of 150 g, 148 per 100 g.
    const preview = within(await screen.findByRole('table', { name: 'Nutrition of the recipe' }))
    expect(await preview.findByText('222 kcal')).toBeInTheDocument()
    expect(preview.getByText('148 kcal')).toBeInTheDocument()
    expect(
      screen.getByText(/One serving weighs 150 g\. Estimated cost ₹6 per serving\./),
    ).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Create recipe' }))

    expect(await screen.findByText('Ghee rice created')).toBeInTheDocument()
    expect(saved?.body).toEqual({
      name: 'Ghee rice',
      category_slug: 'cooked-dishes',
      meal_role: 'mixed_dish',
      ingredients: [
        { food_id: RICE.id, quantity_g: 100 },
        { food_id: GHEE.id, quantity_g: 10 },
      ],
      total_yield_g: 300,
      servings: 2,
      instructions: null,
    })
  })

  it('needs at least one ingredient', async () => {
    const { user } = await openRecipe()

    await user.type(box('Name'), 'Empty dish')
    await user.type(box('Cooked weight'), '300')
    await user.click(screen.getByRole('button', { name: 'Create recipe' }))

    expect(await screen.findByText('Add at least one ingredient')).toBeInTheDocument()
  })

  it('rejects a cooked weight over ten times the ingredients', async () => {
    const { user } = await openRecipe()

    await user.type(box('Name'), 'Rice soup')
    await user.type(ingredientSearch(), 'rice')
    await user.click(await screen.findByRole('option', { name: /Rice, raw, milled/ }))
    await user.type(box('Cooked weight'), '1500')
    await user.click(screen.getByRole('button', { name: 'Create recipe' }))

    expect(
      await screen.findByText(/At most 10 times the ingredients' weight \(100 g\)/),
    ).toBeInTheDocument()
  })

  it('shows an ingredient the API rejects on its row', async () => {
    const { user } = await openRecipe({
      'POST /api/v1/foods/recipes': {
        status: 422,
        body: errorBody('validation_error', 'Check the ingredients.', [
          { field: 'body.ingredients.0.food_id', message: 'Food not found' },
        ]),
      },
    })

    await user.type(box('Name'), 'Plain rice')
    await user.type(ingredientSearch(), 'rice')
    await user.click(await screen.findByRole('option', { name: /Rice, raw, milled/ }))
    await user.type(box('Cooked weight'), '285')
    await user.click(screen.getByRole('button', { name: 'Create recipe' }))

    expect(await screen.findByText('Food not found')).toBeInTheDocument()
  })

  it('loads your recipe for editing', async () => {
    const recipe = detailOf(
      { ...RICE, id: 950, name: 'Ghee rice', kind: 'recipe', is_own: true },
      {
        recipe: {
          total_yield_g: 300,
          servings: 2,
          instructions: 'Boil, then stir in the ghee.',
          ingredients: [
            { food_id: RICE.id, name: RICE.name, quantity_g: 100 },
            { food_id: GHEE.id, name: GHEE.name, quantity_g: 10 },
          ],
        },
      },
    )
    await openRecipe(
      { 'GET /api/v1/foods/950': { status: 200, body: recipe } },
      '/calculator/recipes/950/edit',
    )

    expect(box('Name')).toHaveValue('Ghee rice')
    expect(screen.getByLabelText('Ghee')).toHaveValue('10')
    expect(box('Cooked weight')).toHaveValue('300')
    expect(box('How to make it')).toHaveValue('Boil, then stir in the ghee.')
  })

  it("treats someone else's recipe as not found", async () => {
    signedInAs(
      TEST_USER,
      routes({
        'GET /api/v1/foods/951': {
          status: 404,
          body: errorBody('not_found', 'Food not found.'),
        },
      }),
    )
    renderApp('/calculator/recipes/951/edit')

    expect(await screen.findByText('This recipe cannot be edited')).toBeInTheDocument()
  })
})
