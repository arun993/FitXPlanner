import { describe, expect, it } from 'vitest'

import { costError, groupByCategory, quantityError } from '@/lib/grocery'
import type { GroceryItem } from '@/types/api'

const item = (id: number, category: GroceryItem['category']): GroceryItem => ({
  id,
  name: `Item ${id}`,
  food_id: null,
  category,
  quantity: 1,
  unit: 'piece',
  units: ['piece'],
  estimated_cost_inr: null,
  is_purchased: false,
  is_custom: category === null,
})

describe('grocery helpers', () => {
  it('checks quantities and costs', () => {
    expect(quantityError('')).toBe('Enter a quantity')
    expect(quantityError('0')).toBe('Enter a number above 0')
    expect(quantityError('200000')).toBe('At most 1,00,000')
    expect(quantityError('2.5')).toBeNull()
    expect(costError('')).toBeNull()
    expect(costError('-1')).toMatch(/Enter ₹0/)
  })

  it('groups items by category, with uncategorised items last', () => {
    const dairy = { slug: 'dairy', name: 'Milk and dairy' }
    const cereals = { slug: 'cereals-millets', name: 'Cereals and millets' }
    const groups = groupByCategory([
      item(1, cereals),
      item(2, null),
      item(3, dairy),
      item(4, cereals),
    ])
    expect(groups.map((g) => [g.name, g.items.map((i) => i.id)])).toEqual([
      ['Cereals and millets', [1, 4]],
      ['Milk and dairy', [3]],
      ['Other', [2]],
    ])
  })
})
