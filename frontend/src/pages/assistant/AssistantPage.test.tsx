import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { todayLocal } from '@/lib/dates'
import { errorBody, type RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_USER } from '@/test/utils'
import type { AssistantMessage, AssistantReply, AssistantStatus } from '@/types/api'

type Routes = Parameters<typeof signedInAs>[1]

const STATUS: AssistantStatus = {
  configured: true,
  model: 'gpt-4o-mini',
  limits: { hourly_limit: 20, hourly_remaining: 20, daily_limit: 100, daily_remaining: 100 },
  max_message_chars: 2000,
  disclaimer:
    'The assistant gives educational fitness and nutrition guidance, not medical diagnosis or treatment.',
}

const message = (id: number, role: 'user' | 'assistant', content: string): AssistantMessage => ({
  id,
  role,
  content,
  created_at: '2026-12-26T08:00:00Z',
})

function answer(question: string, reply: string): AssistantReply {
  return {
    message: message(11, 'user', question),
    reply: message(12, 'assistant', reply),
    foods: [
      {
        id: 600,
        name: 'Soya chunks (defatted soy flour)',
        serving: '1/3 cup (30 g)',
        per_serving: { kcal: 98.4, protein_g: 15.4, carbs_g: 10.2, fat_g: 0.4, fibre_g: 4 },
        cost_per_serving_inr: 5.4,
        fits_you: true,
      },
    ],
    used: ['your profile and targets', "today's food diary", '8 foods from the database'],
    limits: { ...STATUS.limits, hourly_remaining: 19, daily_remaining: 99 },
  }
}

function routes(extra: Routes = {}, history: AssistantMessage[] = []): Routes {
  return {
    'GET /api/v1/assistant/status': { status: 200, body: STATUS },
    'GET /api/v1/assistant/history': { status: 200, body: { items: history } },
    ...extra,
  }
}

describe('the AI assistant', () => {
  it('explains that it is not set up without a key', async () => {
    signedInAs(
      TEST_USER,
      routes({
        'GET /api/v1/assistant/status': {
          status: 200,
          body: { ...STATUS, configured: false, model: null },
        },
      }),
    )
    renderApp('/assistant')
    expect(
      await screen.findByRole('heading', { name: 'The assistant is not set up yet' }),
    ).toBeInTheDocument()
    expect(screen.getByText(/AI_API_KEY/)).toBeInTheDocument()
    expect(screen.queryByRole('form', { name: 'Ask the assistant' })).toBeNull()
  })

  it('asks a question with the local date and shows the reply with database values', async () => {
    let sent: RecordedRequest | undefined
    signedInAs(
      TEST_USER,
      routes({
        'POST /api/v1/assistant/chat': (request) => {
          sent = request
          return {
            status: 200,
            body: answer(
              'Suggest an alternative to paneer.',
              'Try these:\n\n- **Soya chunks**, 30 g\n- Moong dal',
            ),
          }
        },
      }),
    )
    const { user } = renderApp('/assistant')

    await user.click(
      await screen.findByRole('button', { name: /Suggest an alternative to paneer/ }),
    )
    expect(sent?.body).toEqual({
      message: 'Suggest an alternative to paneer.',
      today: todayLocal(),
    })

    const conversation = within(await screen.findByRole('list', { name: 'Conversation' }))
    expect(await conversation.findByText('Soya chunks', { selector: 'strong' })).toBeInTheDocument()
    expect(conversation.getByText('Moong dal')).toBeInTheDocument()
    const facts = within(conversation.getByRole('list', { name: 'Foods from the database' }))
    expect(
      facts.getByText(/1\/3 cup \(30 g\): 98 kcal, protein 15.4 g, about ₹5/),
    ).toBeInTheDocument()
    expect(conversation.getByText(/Answered using your profile and targets/)).toBeInTheDocument()
    expect(screen.getByText('19 questions left this hour, 99 today.')).toBeInTheDocument()
  })

  it('sends with Enter, keeps Shift+Enter for new lines, and checks the length', async () => {
    let sent: RecordedRequest | undefined
    signedInAs(
      TEST_USER,
      routes({
        'POST /api/v1/assistant/chat': (request) => {
          sent = request
          return { status: 200, body: answer('Line one\nLine two', 'Okay.') }
        },
      }),
    )
    const { user } = renderApp('/assistant')
    const box = await screen.findByRole('textbox', { name: 'Your question' })

    await user.type(box, 'Line one{Shift>}{Enter}{/Shift}Line two')
    expect(sent).toBeUndefined()
    await user.keyboard('{Enter}')
    await waitFor(() => expect(sent?.body).toMatchObject({ message: 'Line one\nLine two' }))
    await waitFor(() => expect(box).toHaveValue(''))

    await user.click(box)
    await user.paste('y'.repeat(2001))
    expect(screen.getByText('2,001 / 2,000')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Send' })).toBeDisabled()
  })

  it('keeps the question and shows the reason when the assistant fails', async () => {
    let status = STATUS
    signedInAs(
      TEST_USER,
      routes({
        'GET /api/v1/assistant/status': () => ({ status: 200, body: status }),
        'POST /api/v1/assistant/chat': () => {
          status = { ...STATUS, limits: { ...STATUS.limits, hourly_remaining: 0 } }
          return {
            status: 429,
            body: errorBody('rate_limited', 'You have asked 20 questions in the last hour.'),
          }
        },
      }),
    )
    const { user } = renderApp('/assistant')
    const box = await screen.findByRole('textbox', { name: 'Your question' })
    await user.type(box, 'How much protein?{Enter}')

    expect(await screen.findByRole('alert')).toHaveTextContent('20 questions in the last hour')
    expect(box).toHaveValue('How much protein?')
    expect(await screen.findByText('No questions left this hour.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Send' })).toBeDisabled()
  })

  it('shows the conversation so far and deletes it', async () => {
    const { requests } = signedInAs(
      TEST_USER,
      routes({ 'DELETE /api/v1/assistant/history': { status: 204 } }, [
        message(1, 'user', 'How much protein do I need?'),
        message(2, 'assistant', 'About 83 g a day, from your targets.'),
      ]),
    )
    const { user } = renderApp('/assistant')

    const conversation = within(await screen.findByRole('list', { name: 'Conversation' }))
    expect(conversation.getByText('About 83 g a day, from your targets.')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Delete conversation' }))
    const dialog = within(await screen.findByRole('dialog'))
    await user.click(dialog.getByRole('button', { name: 'Delete' }))

    expect(await screen.findByText('Conversation deleted')).toBeInTheDocument()
    expect(
      await screen.findByRole('heading', { name: 'What would you like to know?' }),
    ).toBeInTheDocument()
    expect(requests.some((r) => r.method === 'DELETE')).toBe(true)
  })
})
