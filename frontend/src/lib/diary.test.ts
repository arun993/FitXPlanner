import { describe, expect, it } from 'vitest'

import { amountError, amountGrams, defaultAmount, nutrientsFor, remainingText } from '@/lib/diary'
import { COOKED_RICE, RICE } from '@/test/fixtures/foods'

describe('diary amounts', () => {
  it('starts with one serving, or 100 g for foods measured in grams', () => {
    expect(defaultAmount(COOKED_RICE)).toEqual({ value: '1', unit: 'serving' })
    expect(defaultAmount(RICE)).toEqual({ value: '100', unit: 'g' })
  })

  it('turns servings into grams, to 0.1 g', () => {
    expect(amountGrams(COOKED_RICE, { value: '1.5', unit: 'serving' })).toBe(237)
    expect(amountGrams(COOKED_RICE, { value: '0.333', unit: 'serving' })).toBe(52.6)
    expect(amountGrams(RICE, { value: '80', unit: 'g' })).toBe(80)
    expect(amountGrams(RICE, { value: 'abc', unit: 'g' })).toBeNull()
  })

  it('keeps to the limits the API stores', () => {
    expect(amountError(RICE, { value: '', unit: 'g' })).toBe('Enter an amount')
    expect(amountError(RICE, { value: '-2', unit: 'g' })).toBe('Enter a number above 0')
    expect(amountError(RICE, { value: '0.5', unit: 'g' })).toBe('At least 1 g')
    expect(amountError(COOKED_RICE, { value: '40', unit: 'serving' })).toBe('At most 5,000 g')
    expect(amountError(RICE, { value: '5000', unit: 'g' })).toBeNull()
  })

  it('works out nutrients per 100 g times the grams', () => {
    expect(nutrientsFor(RICE, 50).kcal).toBeCloseTo(178.2)
    expect(nutrientsFor(RICE, 50).protein_g).toBeCloseTo(3.97)
  })

  it('says what is left of the target, or how far over', () => {
    expect(remainingText(1534.4)).toBe('1,534 kcal left')
    expect(remainingText(-120.6)).toBe('121 kcal over')
  })
})
