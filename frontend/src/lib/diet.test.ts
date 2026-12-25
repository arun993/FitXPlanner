import { describe, expect, it } from 'vitest'

import { planToEditable, portionNote, quantityError, toUpdate } from '@/lib/diet'
import { ATTA, samplePlan, TOOR_DAL } from '@/test/fixtures/diet'
import { CURD, GHEE, RICE } from '@/test/fixtures/foods'

describe('diet plan helpers', () => {
  it('says how the grams are meant', () => {
    expect(portionNote(ATTA, 90)).toBe('flour for 3 rotis')
    expect(portionNote(ATTA, 30)).toBe('flour for 1 roti')
    expect(portionNote(ATTA, 45)).toBe('flour')
    expect(portionNote(TOOR_DAL, 168)).toBe('1 × cup · cooked weight')
    expect(portionNote(TOOR_DAL, 150)).toBe('cooked weight')
    expect(portionNote(RICE, 60)).toBe('dry weight')
    expect(portionNote(GHEE, 12.8)).toBe('1 × tbsp')
    expect(portionNote(CURD, 150)).toBeNull()
  })

  it('checks grams like the API', () => {
    expect(quantityError('')).toBe('Enter the grams')
    expect(quantityError('0.5')).toBe('Enter 1 to 2,000 g')
    expect(quantityError('2001')).toBe('Enter 1 to 2,000 g')
    expect(quantityError('abc')).toBe('Enter 1 to 2,000 g')
    expect(quantityError('150.25')).toBeNull()
  })

  it('sends every meal with its foods and grams, rounded to 0.1 g', () => {
    const plan = samplePlan()
    const meals = planToEditable(plan)
    meals[0].items[0].quantity = '212.34'

    const body = toUpdate(plan, meals, { status: 'saved', is_active: true })

    expect(body.meals.map((meal) => meal.meal_type)).toEqual(['breakfast', 'lunch', 'dinner'])
    expect(body.meals[0].items[0].quantity_g).toBe(212.3)
    expect(body).toMatchObject({ name: plan.name, status: 'saved', is_active: true })
  })
})
