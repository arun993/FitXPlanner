import { describe, expect, it } from 'vitest'

import { amountError, newItem, toQuantity } from '@/lib/calculator'
import {
  dietAllows,
  energyMatchesMacros,
  energySplit,
  servingLabel,
  sourceLabel,
} from '@/lib/foods'
import { COOKED_RICE, RICE } from '@/test/fixtures/foods'

describe('food helpers', () => {
  it('labels servings', () => {
    expect(servingLabel({ serving_unit: 'g', serving_size_g: 100 })).toBe('100 g')
    expect(servingLabel({ serving_unit: 'cup', serving_size_g: 158 })).toBe('1 cup (158 g)')
    expect(servingLabel({ serving_unit: '1/2 cup', serving_size_g: 126 })).toBe('1/2 cup (126 g)')
  })

  it('names the source table and the row', () => {
    expect(sourceLabel('IFCT 2017 (ICMR-NIN)', 'A015')).toBe('IFCT 2017 (ICMR-NIN), food code A015')
    expect(sourceLabel('USDA SR28', 'NDB 01116')).toBe('USDA SR28, NDB 01116')
    expect(sourceLabel('Your entry', null)).toBe('Your entry')
  })

  it('splits energy by 4, 4 and 9 kcal per gram', () => {
    expect(energySplit({ protein_g: 25, carbs_g: 25, fat_g: 0 })).toEqual({
      protein: 50,
      carbs: 50,
      fat: 0,
    })
    expect(energySplit({ protein_g: 0, carbs_g: 0, fat_g: 0 })).toBeNull()
  })

  it('checks label calories like the API (20 % or 25 kcal)', () => {
    expect(energyMatchesMacros(370, 80, 8, 1.5, 0)).toBe(true)
    expect(energyMatchesMacros(200, 30, 40, 15, 0)).toBe(false)
    expect(energyMatchesMacros(40, 1, 3, 0, 0)).toBe(true)
  })

  it('ranks diets from vegan to non-vegetarian', () => {
    expect(dietAllows('vegetarian', 'vegan')).toBe(true)
    expect(dietAllows('vegetarian', 'eggetarian')).toBe(false)
    expect(dietAllows('non_vegetarian', 'eggetarian')).toBe(true)
  })

  it('starts rows at one serving or 100 g and checks the amount', () => {
    const rice = newItem(RICE)
    const cooked = newItem(COOKED_RICE)
    expect(toQuantity(rice)).toEqual({ food_id: RICE.id, quantity_g: 100 })
    expect(toQuantity(cooked)).toEqual({ food_id: COOKED_RICE.id, servings: 1 })
    expect(amountError({ ...rice, amount: '' })).toBe('Enter an amount')
    expect(amountError({ ...rice, amount: '-2' })).toBe('Enter a number above 0')
    expect(amountError({ ...cooked, amount: '51' })).toBe('At most 50 servings')
    expect(amountError({ ...rice, amount: '250.5' })).toBeNull()
  })
})
