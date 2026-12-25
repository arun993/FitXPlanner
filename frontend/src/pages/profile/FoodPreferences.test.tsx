import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { CURD, GHEE, RICE, searchRoute } from '@/test/fixtures/foods'
import type { RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'

describe('food likes and dislikes on My Profile', () => {
  it('picks foods for each list, never the same food twice, and saves their ids', async () => {
    let saved: RecordedRequest | undefined
    signedInAs(TEST_USER, {
      'GET /api/v1/profile': {
        status: 200,
        body: { ...TEST_PROFILE, disliked_foods: [{ id: GHEE.id, name: GHEE.name }] },
      },
      'GET /api/v1/foods': searchRoute([RICE, CURD, GHEE]),
      'PUT /api/v1/profile': (request) => {
        saved = request
        return { status: 200, body: TEST_PROFILE }
      },
    })
    const { user } = renderApp('/profile')
    const liked = await screen.findByRole('combobox', { name: 'Foods you like' })
    expect(
      within(screen.getByRole('list', { name: 'Foods you dislike' })).getByText('Ghee'),
    ).toBeInTheDocument()

    await user.type(liked, 'curd')
    await user.click(await screen.findByRole('option', { name: /Curd/ }))
    expect(
      within(screen.getByRole('list', { name: 'Foods you like' })).getByText(CURD.name),
    ).toBeInTheDocument()

    // A food already in either list is not offered again.
    await user.type(screen.getByRole('combobox', { name: 'Foods you dislike' }), 'ghee')
    expect(await screen.findByText('No foods match “ghee”.')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Remove Ghee' }))
    await user.click(screen.getByRole('button', { name: 'Save changes' }))

    expect(await screen.findByText('Profile saved')).toBeInTheDocument()
    expect(saved?.body).toMatchObject({ preferred_food_ids: [CURD.id], disliked_food_ids: [] })
  })
})
