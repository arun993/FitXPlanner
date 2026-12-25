import { screen, within } from '@testing-library/react'
import type { UserEvent } from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'

import { errorBody, type RecordedRequest } from '@/test/mock-api'
import { signedInAs } from '@/test/session'
import { renderApp, TEST_PROFILE, TEST_USER } from '@/test/utils'

const NEW_USER = { ...TEST_USER, has_profile: false }

const stepHeading = () => screen.getByRole('heading', { level: 2 })
const continueButton = () => screen.getByRole('button', { name: 'Continue' })

async function fillBody(user: UserEvent) {
  await user.type(screen.getByLabelText('Age'), '24')
  await user.click(screen.getByRole('radio', { name: 'Male' }))
  await user.type(screen.getByLabelText('Height'), '175')
  await user.type(screen.getByLabelText('Current weight'), '82')
  await user.click(continueButton())
}

async function fillLifestyle(user: UserEvent) {
  await user.click(screen.getByRole('radio', { name: 'Moderately active' }))
  await user.selectOptions(screen.getByLabelText('On a normal day you are'), 'standing_or_walking')
  await user.type(screen.getByLabelText('Workouts per week'), '4')
  await user.selectOptions(screen.getByLabelText('Training experience'), 'intermediate')
  await user.click(continueButton())
}

async function fillGoal(user: UserEvent, target = '76') {
  await user.click(screen.getByRole('radio', { name: 'Weight loss' }))
  await user.type(screen.getByLabelText('Target weight'), target)
  await user.type(screen.getByLabelText('Daily food budget'), '200')
  await user.click(screen.getByRole('radio', { name: 'Eggetarian' }))
  await user.click(screen.getByRole('radio', { name: '4 meals' }))
  await user.click(continueButton())
}

describe('onboarding', () => {
  it('checks each step before moving on', async () => {
    signedInAs(NEW_USER)
    const { user } = renderApp('/onboarding')
    expect(await screen.findByText(/Step 1 of 4/)).toBeInTheDocument()

    await user.click(continueButton())

    expect(await screen.findByText('Enter your age')).toBeInTheDocument()
    expect(screen.getByText('Choose an option')).toBeInTheDocument()
    expect(stepHeading()).toHaveTextContent('Body')

    await user.type(screen.getByLabelText('Age'), '9')
    await user.click(continueButton())
    expect(await screen.findByText('Age must be a whole number from 13 to 100')).toBeInTheDocument()
  })

  it('rejects a target weight that does not match the goal', async () => {
    signedInAs(NEW_USER)
    const { user } = renderApp('/onboarding')
    await screen.findByText(/Step 1 of 4/)

    await fillBody(user)
    await fillLifestyle(user)
    await fillGoal(user, '90')

    expect(
      await screen.findByText('For weight loss, the target must be below your current weight'),
    ).toBeInTheDocument()
    expect(stepHeading()).toHaveTextContent('Goal and diet')
  })

  it('saves the profile and opens the dashboard', async () => {
    let saved: RecordedRequest | undefined
    const { tokens } = signedInAs(NEW_USER, {
      'PUT /api/v1/profile': (request) => {
        saved = request
        tokens.set('session-token', TEST_USER) // the account now has a profile
        return { status: 200, body: { ...TEST_PROFILE, ...(request.body as object) } }
      },
    })
    const { user, router } = renderApp('/onboarding')
    await screen.findByText(/Step 1 of 4/)

    await fillBody(user)
    expect(stepHeading()).toHaveTextContent('Lifestyle')
    await user.click(screen.getByRole('button', { name: 'Back' }))
    expect(screen.getByLabelText('Age')).toHaveValue('24') // answers are kept
    await user.click(continueButton())
    await fillLifestyle(user)
    await fillGoal(user)
    await user.click(screen.getByRole('checkbox', { name: 'Peanuts' }))
    await user.click(screen.getByRole('button', { name: 'Finish set-up' }))

    expect(await screen.findByRole('heading', { level: 1, name: /Asha$/ })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/dashboard')
    expect(saved?.body).toEqual({
      age: 24,
      gender: 'male',
      height_cm: 175,
      current_weight_kg: 82,
      body_fat_pct: null,
      activity_level: 'moderately_active',
      daily_activity: 'standing_or_walking',
      workout_days_per_week: 4,
      workout_experience: 'intermediate',
      fitness_goal: 'weight_loss',
      target_weight_kg: 76,
      diet_preference: 'eggetarian',
      daily_budget_inr: 200,
      meals_per_day: 4,
      allergies: ['peanut'],
      is_pregnant_or_breastfeeding: false,
      has_medical_condition: false,
      preferred_food_ids: [],
      disliked_food_ids: [],
    })
    expect(await screen.findByText('Profile saved')).toBeInTheDocument()
  })

  it('warns that targets stay at maintenance for medical conditions', async () => {
    signedInAs(NEW_USER)
    const { user } = renderApp('/onboarding')
    await screen.findByText(/Step 1 of 4/)
    await fillBody(user)
    await fillLifestyle(user)
    await fillGoal(user)

    expect(screen.queryByRole('checkbox', { name: /pregnant/ })).not.toBeInTheDocument() // male
    await user.click(screen.getByRole('checkbox', { name: /medical condition/ }))

    expect(screen.getByText(/keep your calories at maintenance/)).toBeInTheDocument()
  })

  it('takes the user back to the step of a field the API rejected', async () => {
    signedInAs(NEW_USER, {
      'PUT /api/v1/profile': {
        status: 422,
        body: errorBody('validation_error', 'Request validation failed', [
          { field: 'body.height_cm', message: 'Input should be less than or equal to 250' },
        ]),
      },
    })
    const { user } = renderApp('/onboarding')
    await screen.findByText(/Step 1 of 4/)
    await fillBody(user)
    await fillLifestyle(user)
    await fillGoal(user)
    await user.click(screen.getByRole('button', { name: 'Finish set-up' }))

    expect(await screen.findByText('Input should be less than or equal to 250')).toBeInTheDocument()
    expect(stepHeading()).toHaveTextContent('Body')
  })

  it('lists the four steps and marks the current one', async () => {
    signedInAs(NEW_USER)
    renderApp('/onboarding')

    const steps = within(await screen.findByRole('list', { name: 'Set-up steps' }))
    expect(steps.getAllByRole('listitem').map((item) => item.textContent)).toEqual([
      'Body',
      'Lifestyle',
      'Goal and diet',
      'Health and foods',
    ])
    expect(steps.getAllByRole('listitem')[0]).toHaveAttribute('aria-current', 'step')
  })
})
