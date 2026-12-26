import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { addDays, todayLocal } from '@/lib/dates'
import type { RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'
import type { PeriodSummary, ProgressRecord, ProgressSummary } from '@/types/api'

type Routes = Parameters<typeof signedInAs>[1]

// The sample profile: 52 kg now, aiming for 56 kg (weight gain).
function recordOf(id: number, date: string, weight: number, extra: Partial<ProgressRecord> = {}) {
  return {
    id,
    recorded_on: date,
    weight_kg: weight,
    waist_cm: null,
    chest_cm: null,
    arm_cm: null,
    hip_cm: null,
    body_fat_pct: null,
    notes: null,
    created_at: '2026-12-25T08:00:00Z',
    updated_at: '2026-12-25T08:00:00Z',
    ...extra,
  } satisfies ProgressRecord
}

const period = (start: string, end: string, extra: Partial<PeriodSummary> = {}) =>
  ({
    start,
    end,
    check_ins: 0,
    average_weight_kg: null,
    weight_change_kg: null,
    logged_days: 0,
    average_kcal: null,
    average_protein_g: null,
    ...extra,
  }) satisfies PeriodSummary

function summaryOf(records: ProgressRecord[]): ProgressSummary {
  const first = records[0]
  const last = records.at(-1)
  return {
    goal:
      first && last
        ? {
            direction: 'gain',
            start_date: first.recorded_on,
            start_weight_kg: first.weight_kg,
            current_date: last.recorded_on,
            current_weight_kg: last.weight_kg,
            target_weight_kg: 56,
            change_kg: last.weight_kg - first.weight_kg,
            remaining_kg: 56 - last.weight_kg,
            completion_pct:
              Math.round(((last.weight_kg - first.weight_kg) / (56 - first.weight_kg)) * 1000) / 10,
            reached: false,
          }
        : null,
    target_kcal: 2000,
    weeks: [
      period('2026-12-21', '2026-12-25', {
        check_ins: 1,
        average_weight_kg: 53,
        weight_change_kg: -0.5,
        logged_days: 4,
        average_kcal: 1900,
      }),
      period('2026-12-14', '2026-12-20'),
    ],
    months: [period('2026-12-01', '2026-12-25', { check_ins: 3, average_weight_kg: 52.8 })],
  }
}

function routes(
  initial: ProgressRecord[],
  extra: Routes = {},
): Routes & { records: () => ProgressRecord[] } {
  let records = initial
  const table: Routes = {
    'GET /api/v1/profile': { status: 200, body: TEST_PROFILE },
    'GET /api/v1/progress/history': () => ({
      status: 200,
      body: { items: records, total: records.length },
    }),
    'GET /api/v1/progress/summary': () => ({ status: 200, body: summaryOf(records) }),
    'POST /api/v1/progress': (request) => {
      const body = request.body as ProgressRecord
      const saved = { ...recordOf(99, body.recorded_on, body.weight_kg), ...body, id: 99 }
      records = [...records, saved].sort((a, b) => a.recorded_on.localeCompare(b.recorded_on))
      return { status: 201, body: { ...saved, profile_updated: true } }
    },
    ...extra,
  }
  return Object.assign(table, { records: () => records })
}

async function openProgress(routeTable: Routes) {
  const session = signedInAs(TEST_USER, routeTable)
  const view = renderApp('/progress')
  await screen.findByRole('heading', { name: 'New check-in' })
  await screen.findByRole('button', { name: 'Save check-in' })
  return { ...view, ...session }
}

describe('the progress tracker', () => {
  it('starts with an empty goal and a check-in from the profile weight', async () => {
    const table = routes([])
    const { user, requests } = await openProgress(table)

    expect(await screen.findByRole('heading', { name: 'No check-ins yet' })).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: /Weight/ })).toHaveValue('52')
    expect(screen.getByLabelText(/Date/)).toHaveValue(todayLocal())

    await user.type(screen.getByRole('textbox', { name: 'Waist' }), '70')
    await user.type(screen.getByRole('textbox', { name: /Notes/ }), ' after the holidays ')
    await user.click(screen.getByRole('button', { name: 'Save check-in' }))

    expect(await screen.findByText(/Your profile weight is now 52 kg/)).toBeInTheDocument()
    const post = requests.find((r: RecordedRequest) => r.method === 'POST')
    expect(post?.body).toEqual({
      recorded_on: todayLocal(),
      weight_kg: 52,
      waist_cm: 70,
      chest_cm: null,
      arm_cm: null,
      hip_cm: null,
      body_fat_pct: null,
      notes: 'after the holidays',
    })
    expect(await screen.findByRole('list', { name: 'Check-ins' })).toBeInTheDocument()
  })

  it('checks the form before saving', async () => {
    const { user, requests } = await openProgress(routes([]))

    const weight = screen.getByRole('textbox', { name: /Weight/ })
    await user.clear(weight)
    await user.type(weight, '400')
    await user.type(screen.getByRole('textbox', { name: 'Arm' }), '5')
    const date = screen.getByLabelText(/Date/)
    await user.clear(date)
    await user.type(date, addDays(todayLocal(), 2))
    await user.click(screen.getByRole('button', { name: 'Save check-in' }))

    expect(await screen.findByText('Enter 25 to 300 kg')).toBeInTheDocument()
    expect(screen.getByText('Enter 10 to 100 cm, or leave it empty')).toBeInTheDocument()
    expect(screen.getByText('The date cannot be in the future')).toBeInTheDocument()
    expect(requests.some((r) => r.method === 'POST')).toBe(false)
  })

  it('shows an API conflict on the form', async () => {
    const { user } = await openProgress(
      routes([], {
        'POST /api/v1/progress': {
          status: 409,
          body: {
            error: {
              code: 'conflict',
              message: 'You already have a check-in on this date. Change that one instead.',
              details: null,
            },
          },
        },
      }),
    )
    await user.click(screen.getByRole('button', { name: 'Save check-in' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('You already have a check-in')
  })

  it('shows goal completion, summaries, comparison and history', async () => {
    const records = [
      recordOf(1, '2026-11-01', 52, { waist_cm: 68 }),
      recordOf(2, '2026-12-01', 52.8),
      recordOf(3, '2026-12-22', 53, { waist_cm: 69.5, notes: 'Felt strong' }),
    ]
    const { user } = await openProgress(routes(records))

    expect(await screen.findByText('25%')).toBeInTheDocument()
    expect(screen.getByText(/\+1 kg since your first check-in/)).toBeInTheDocument()
    expect(screen.getByText(/3 kg to gain to reach 56 kg/)).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: /Weight/ })).toHaveValue('53')
    expect(screen.getByText(/Weight went from 52 kg on 1 Nov 2026 to 53 kg/)).toBeInTheDocument()

    const compare = within(screen.getByRole('table', { name: /Measurements on/ }))
    expect(compare.getByRole('row', { name: /Waist 68 cm 69.5 cm \+1.5 cm/ })).toBeInTheDocument()
    await user.selectOptions(screen.getByRole('combobox', { name: 'From' }), '2')
    expect(compare.getByRole('row', { name: /Weight 52.8 kg 53 kg \+0.2 kg/ })).toBeInTheDocument()

    const weekly = within(screen.getByRole('table', { name: /Weekly summaries/ }))
    expect(weekly.getByText('1,900 kcal a day')).toBeInTheDocument()
    expect(weekly.getByText('4 days logged · 95% of target')).toBeInTheDocument()
    expect(weekly.getByText('−0.5 kg')).toBeInTheDocument()
    await user.click(screen.getByRole('tab', { name: 'Monthly' }))
    expect(screen.getByRole('table', { name: /Monthly summaries/ })).toHaveTextContent(
      'December 2026',
    )

    const history = within(screen.getByRole('list', { name: 'Check-ins' }))
    const items = history.getAllByRole('listitem')
    expect(items[0]).toHaveTextContent('53 kg · +0.2 kg')
    expect(items[0]).toHaveTextContent('Waist 69.5 cm')
    expect(items[0]).toHaveTextContent('Felt strong')
  })

  it('changes and deletes check-ins', async () => {
    const records = [recordOf(1, '2026-11-01', 52), recordOf(2, '2026-12-01', 52.8)]
    const calls: { method: string; body: unknown }[] = []
    const { user } = await openProgress(
      routes(records, {
        'PUT /api/v1/progress/1': (request) => {
          calls.push({ method: 'PUT', body: request.body })
          return {
            status: 200,
            body: { ...records[0], weight_kg: 51.5, profile_updated: false },
          }
        },
        'DELETE /api/v1/progress/2': () => {
          calls.push({ method: 'DELETE', body: null })
          return { status: 204 }
        },
      }),
    )

    const history = within(await screen.findByRole('list', { name: 'Check-ins' }))
    await user.click(history.getByRole('button', { name: /Change the check-in of .*1 November/ }))
    const dialog = within(await screen.findByRole('dialog'))
    const weight = dialog.getByRole('textbox', { name: /Weight/ })
    await user.clear(weight)
    await user.type(weight, '51.5')
    await user.click(dialog.getByRole('button', { name: 'Save changes' }))
    expect(await screen.findByText(/Check-in updated/)).toBeInTheDocument()
    expect(calls[0]).toEqual({
      method: 'PUT',
      body: expect.objectContaining({ recorded_on: '2026-11-01', weight_kg: 51.5 }),
    })

    await user.click(history.getByRole('button', { name: /Delete the check-in of .*1 December/ }))
    const confirm = within(await screen.findByRole('dialog'))
    expect(
      confirm.getByText(/your profile goes back to the weight of the one before it/),
    ).toBeInTheDocument()
    await user.click(confirm.getByRole('button', { name: 'Delete' }))
    await waitFor(() => expect(calls.at(-1)?.method).toBe('DELETE'))
  })
})
