import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { COOKED_RICE, CURD, detailOf, RICE, searchRoute } from '@/test/fixtures/foods'
import type { RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'
import type { UserPrice } from '@/types/api'

const PANEER = { ...CURD, id: 300, name: 'Paneer' }

function paneerPrice(price: number): UserPrice {
  return {
    food: PANEER,
    price_inr: price,
    price_quantity_g: 1000,
    per_100g_inr: price / 10,
    default: { price_inr: 440, price_quantity_g: 1000, price_unit_label: '1 kg', per_100g_inr: 44 },
    updated_at: '2026-12-25T09:00:00Z',
  }
}

const BASE = {
  'GET /api/v1/profile': { status: 200, body: TEST_PROFILE },
  'GET /api/v1/foods': searchRoute([RICE, PANEER, COOKED_RICE]),
}

async function openPrices(extra: Parameters<typeof signedInAs>[1]) {
  const session = signedInAs(TEST_USER, { ...BASE, ...extra })
  const view = renderApp('/calculator/prices')
  await screen.findByRole('heading', { level: 1, name: 'Your prices' })
  return { ...view, ...session }
}

describe('your prices', () => {
  it('starts from the estimate and saves your price', async () => {
    let saved: RecordedRequest | undefined
    let prices: UserPrice[] = []
    const { user } = await openPrices({
      'GET /api/v1/prices': () => ({ status: 200, body: prices }),
      'GET /api/v1/foods/300': {
        status: 200,
        body: detailOf(PANEER, {
          cost: {
            is_estimate: true,
            basis: 'FitPlanner estimate',
            per_100g_inr: 44,
            per_serving_inr: 44,
            price_inr: 440,
            price_quantity_g: 1000,
            price_unit_label: '1 kg',
            is_your_price: false,
          },
        }),
      },
      'PUT /api/v1/prices/300': (request) => {
        saved = request
        prices = [paneerPrice(300)]
        return { status: 200, body: prices[0] }
      },
    })
    expect(await screen.findByText('None yet')).toBeInTheDocument()

    await user.type(screen.getByRole('combobox', { name: 'Food' }), 'paneer')
    await user.click(await screen.findByRole('option', { name: /Paneer/ }))
    const price = await screen.findByRole('textbox', { name: 'Price' })
    await waitFor(() => expect(price).toHaveValue('440'))
    expect(screen.getByRole('textbox', { name: 'Buys' })).toHaveValue('1000')
    await user.clear(price)
    await user.type(price, '300')
    await user.click(screen.getByRole('button', { name: 'Save price' }))

    expect(await screen.findByText('Price saved for Paneer')).toBeInTheDocument()
    expect(saved?.body).toEqual({ price_inr: 300, price_quantity_g: 1000 })
    const list = within(await screen.findByRole('list', { name: 'Prices you set' }))
    expect(list.getByText(/₹300 for 1,000 g/)).toBeInTheDocument()
    expect(list.getByText('FitPlanner estimate: ₹440 for 1 kg')).toBeInTheDocument()
  })

  it('goes back to the estimate', async () => {
    let prices = [paneerPrice(300)]
    const { user, requests } = await openPrices({
      'GET /api/v1/prices': () => ({ status: 200, body: prices }),
      'DELETE /api/v1/prices/300': () => {
        prices = []
        return { status: 204 }
      },
    })

    await user.click(
      await screen.findByRole('button', { name: "Use FitPlanner's estimate for Paneer" }),
    )

    expect(await screen.findByText("Paneer uses FitPlanner's estimate again")).toBeInTheDocument()
    expect(requests.some((r) => r.method === 'DELETE')).toBe(true)
    expect(await screen.findByText('None yet')).toBeInTheDocument()
  })

  it('explains that a dish is priced by its ingredients', async () => {
    const { user } = await openPrices({ 'GET /api/v1/prices': { status: 200, body: [] } })

    await user.type(screen.getByRole('combobox', { name: 'Food' }), 'cooked')
    await user.click(await screen.findByRole('option', { name: /Rice, white, cooked/ }))

    expect(await screen.findByText(/its cost comes from its ingredients/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Save price' })).not.toBeInTheDocument()
  })
})
