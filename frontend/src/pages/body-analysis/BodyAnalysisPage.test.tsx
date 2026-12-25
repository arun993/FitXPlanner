import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { calorieTargetHint, goalOutlook } from '@/lib/body-analysis'
import { errorBody } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { MINOR_ANALYSIS, SAMPLE_ANALYSIS } from '@/test/fixtures/body-analysis'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'
import type { BodyAnalysis } from '@/types/api'

const routes = (analysis: BodyAnalysis = SAMPLE_ANALYSIS) => ({
  'GET /api/v1/calculator/body-analysis': { status: 200, body: analysis },
  'GET /api/v1/profile': { status: 200, body: TEST_PROFILE },
})

const main = () => within(screen.getByRole('main'))

/** The dashboard, once the signed-in shell (not the loading screen) is on screen. */
async function openDashboard(analysis?: BodyAnalysis | null) {
  signedInAs(
    TEST_USER,
    analysis === null
      ? {
          'GET /api/v1/calculator/body-analysis': {
            status: 500,
            body: errorBody('internal_error', 'Something went wrong. Please try again.'),
          },
          'GET /api/v1/profile': { status: 200, body: TEST_PROFILE },
        }
      : routes(analysis),
  )
  const view = renderApp('/dashboard')
  await screen.findByRole('heading', { level: 1, name: /Asha$/ })
  return view
}

async function openAnalysis(analysis?: BodyAnalysis) {
  signedInAs(TEST_USER, routes(analysis))
  const view = renderApp('/dashboard/body-analysis')
  await screen.findByRole('heading', { level: 1, name: 'Body analysis' })
  await main().findByText('How each number is calculated')
  return view
}

describe('dashboard targets', () => {
  it('shows the calorie and protein targets from the analysis', async () => {
    await openDashboard()

    expect(await main().findByText('1,980')).toBeInTheDocument()
    expect(
      main().getByText('Maintenance 1,724 kcal, +256 kcal for weight gain'),
    ).toBeInTheDocument()
    expect(main().getByText('83')).toBeInTheDocument()
    expect(main().getByText('1.6 g per kg of body weight')).toBeInTheDocument()
    expect(
      main().getByText('About 18 weeks to reach 56 kg, gaining about 0.23 kg a week.'),
    ).toBeInTheDocument()
  })

  it('links to the step-by-step analysis', async () => {
    const { user, router } = await openDashboard()

    await user.click(await main().findByRole('link', { name: /How they are calculated/ }))

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Body analysis' }),
    ).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/dashboard/body-analysis')
    const sidebar = within(screen.getByRole('complementary', { name: 'Sidebar' }))
    expect(sidebar.getByRole('link', { name: 'Dashboard' })).toHaveAttribute('aria-current', 'page')
  })

  it('puts important safety notes on the dashboard', async () => {
    await openDashboard(MINOR_ANALYSIS)

    expect(await main().findByText(/You are under 18 and still growing/)).toBeInTheDocument()
    expect(
      main().getByText('Maintenance 2,183 kcal; kept at maintenance (see note)'),
    ).toBeInTheDocument()
    // Caveats that are not safety-critical stay on the analysis page.
    expect(main().queryByText(/BMI cannot tell muscle from fat/)).not.toBeInTheDocument()
  })

  it('keeps the rest of the dashboard working when targets cannot be loaded', async () => {
    await openDashboard(null)

    expect(await main().findAllByText('Could not calculate your targets')).toHaveLength(2)
    expect(main().getByText('₹150')).toBeInTheDocument()
  })
})

describe('body analysis page', () => {
  it('shows every step with its formula, value and explanation', async () => {
    await openAnalysis()

    for (const step of SAMPLE_ANALYSIS.steps) {
      expect(main().getByRole('heading', { level: 3, name: step.label })).toBeInTheDocument()
      expect(main().getByText(step.formula)).toBeInTheDocument()
      expect(main().getByText(step.explanation)).toBeInTheDocument()
    }
    expect(main().getByText('10 × 52.0 + 6.25 × 160.0 − 5 × 21 − 161 = 1,254')).toBeInTheDocument()
  })

  it('shows BMI with both ranges, the healthy weight range and its limits', async () => {
    await openAnalysis()

    expect(main().getByText('47.4 to 63.7 kg')).toBeInTheDocument()
    expect(main().getByText('WHO range').nextElementSibling).toHaveTextContent('Normal')
    expect(main().getByText('Asian-Indian range').nextElementSibling).toHaveTextContent('Normal')
    expect(main().getByText(/BMI cannot tell muscle from fat/)).toBeInTheDocument()
  })

  it('shows the macro split and the sources', async () => {
    await openAnalysis()

    const macros = within(main().getByLabelText('Macro targets'))
    expect(macros.getByText('Carbohydrates').nextElementSibling).toHaveTextContent('288 g')
    expect(macros.getByText(/58% · 1,152 kcal/)).toBeInTheDocument()
    expect(macros.getByText('Fibre').nextElementSibling).toHaveTextContent('28 g')
    expect(main().getByText('Sources')).toBeInTheDocument()
    expect(main().getByText(/Mifflin MD, St Jeor ST/)).toBeInTheDocument()
  })

  it('leads with important notes and does not classify BMI under 18', async () => {
    await openAnalysis(MINOR_ANALYSIS)

    const firstAlert = main().getAllByRole('listitem')[0]
    expect(firstAlert).toHaveTextContent('Important')
    expect(firstAlert).toHaveTextContent(/under 18/)
    expect(main().getAllByText('Not used under 18')).toHaveLength(2)
    expect(
      main().getByText(
        'Your calories are kept at maintenance, so no timeline to your target is estimated.',
      ),
    ).toBeInTheDocument()
  })

  it('offers a retry when the analysis fails', async () => {
    signedInAs(TEST_USER, {
      'GET /api/v1/calculator/body-analysis': {
        status: 500,
        body: errorBody('internal_error', 'Oops'),
      },
    })
    renderApp('/dashboard/body-analysis')

    expect(await screen.findByText('Your body analysis could not be loaded')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument()
  })
})

describe('wording helpers', () => {
  it('gives the weekly rate to two decimals', () => {
    const loss = { ...SAMPLE_ANALYSIS, expected_weekly_change_kg: -0.45, weeks_to_target: 14 }
    expect(goalOutlook(loss, 76)).toBe(
      'About 14 weeks to reach 76 kg, losing about 0.45 kg a week.',
    )
  })

  it('describes deficits, maintenance and safety mode', () => {
    const loss = { ...SAMPLE_ANALYSIS, tdee_kcal: 2788, calorie_adjustment_kcal: -498 }
    expect(calorieTargetHint(loss, 'weight_loss')).toBe(
      'Maintenance 2,788 kcal, −498 kcal for weight loss',
    )
    expect(calorieTargetHint({ ...loss, calorie_adjustment_kcal: -4 })).toBe(
      'Maintenance 2,788 kcal',
    )
  })

  it('explains when the target weight is not reachable with these calories', () => {
    const wrongWay = { ...SAMPLE_ANALYSIS, weeks_to_target: null }
    expect(goalOutlook(wrongWay)).toMatch(/does not move you towards your target weight/)
    expect(goalOutlook({ ...SAMPLE_ANALYSIS, weeks_to_target: 0 })).toBe(
      'You are at your target weight.',
    )
    expect(goalOutlook({ ...wrongWay, calorie_adjustment_kcal: 0 })).toBe(
      'At maintenance calories your weight should stay about the same.',
    )
  })
})
