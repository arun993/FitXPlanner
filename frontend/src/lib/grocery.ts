import { formatNumber } from '@/lib/format'
import type { GroceryItem, GroceryUnit } from '@/types/api'

export const UNIT_LABELS: Record<GroceryUnit, string> = {
  g: 'g',
  kg: 'kg',
  ml: 'ml',
  l: 'litres',
  piece: 'pieces',
  pack: 'packs',
}

export const ALL_UNITS: GroceryUnit[] = ['g', 'kg', 'ml', 'l', 'piece', 'pack']

// Same limits as the API (backend/app/schemas/grocery.py).
export const MAX_QUANTITY = 100_000
export const MAX_COST = 1_000_000

export function quantityError(value: string): string | null {
  const raw = value.trim()
  const number = Number(raw)
  if (!raw) return 'Enter a quantity'
  if (!Number.isFinite(number) || number <= 0) return 'Enter a number above 0'
  if (number > MAX_QUANTITY) return `At most ${formatNumber(MAX_QUANTITY)}`
  return null
}

export function costError(value: string): string | null {
  const raw = value.trim()
  if (!raw) return null
  const number = Number(raw)
  return Number.isFinite(number) && number >= 0 && number <= MAX_COST
    ? null
    : 'Enter ₹0 to ₹10,00,000, or leave it empty'
}

export interface CategoryGroup {
  key: string
  name: string
  items: GroceryItem[]
}

/** Items by category, in the order the API sends them; items you added without a category
 * come last, under "Other". */
export function groupByCategory(items: readonly GroceryItem[]): CategoryGroup[] {
  const groups = new Map<string, CategoryGroup>()
  for (const item of items) {
    const key = item.category?.slug ?? 'other'
    const group = groups.get(key) ?? { key, name: item.category?.name ?? 'Other', items: [] }
    group.items.push(item)
    groups.set(key, group)
  }
  const other = groups.get('other')
  groups.delete('other')
  return [...groups.values(), ...(other ? [other] : [])]
}
