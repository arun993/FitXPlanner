import { addNutrients } from '@/lib/diet'
import { addDays } from '@/lib/dates'
import { nutrientsFor } from '@/lib/diary'
import type {
  DiaryDay,
  DiaryEntry,
  DiarySummary,
  DiaryTargets,
  FoodSummary,
  LocalDate,
  MealType,
} from '@/types/api'

// Shapes match backend/app/schemas/diary.py.

export const DIARY_TARGETS: DiaryTargets = {
  kcal: 2000,
  protein_g: 80,
  carbs_g: 270,
  fat_g: 60,
  fibre_g: 28,
}

let nextId = 900

export function entryOf(
  food: FoodSummary,
  grams: number,
  mealType: MealType,
  date: LocalDate,
  changes: Partial<DiaryEntry> = {},
): DiaryEntry {
  return {
    id: (nextId += 1),
    entry_date: date,
    meal_type: mealType,
    food,
    quantity_g: grams,
    nutrients: nutrientsFor(food, grams),
    warnings: [],
    created_at: '2026-12-25T08:00:00Z',
    updated_at: '2026-12-25T08:00:00Z',
    ...changes,
  }
}

const FOUR_MEALS: MealType[] = ['breakfast', 'lunch', 'evening_snack', 'dinner']

/** A day as GET /diary returns it: the four meals of the profile, with these entries. */
export function dayOf(
  date: LocalDate,
  entries: DiaryEntry[],
  targets: DiaryTargets | null = DIARY_TARGETS,
): DiaryDay {
  const totals = addNutrients(entries.map((entry) => entry.nutrients))
  return {
    date,
    targets,
    totals,
    remaining_kcal: targets ? targets.kcal - totals.kcal : null,
    meals: FOUR_MEALS.map((mealType) => {
      const rows = entries.filter((entry) => entry.meal_type === mealType)
      return {
        meal_type: mealType,
        totals: addNutrients(rows.map((entry) => entry.nutrients)),
        entries: rows,
      }
    }),
    entry_count: entries.length,
  }
}

/** GET /diary/summary for seven days ending at `end`, with kcal for some of them. */
export function weekOf(end: LocalDate, kcalByDate: Record<LocalDate, number> = {}): DiarySummary {
  const start = addDays(end, -6)
  const days = Array.from({ length: 7 }, (_, index) => {
    const date = addDays(start, index)
    const kcal = kcalByDate[date] ?? 0
    return {
      date,
      totals: { kcal, protein_g: 0, carbs_g: 0, fat_g: 0, fibre_g: 0 },
      entry_count: kcal ? 3 : 0,
    }
  })
  const logged = days.filter((day) => day.entry_count > 0)
  return {
    start,
    end,
    targets: DIARY_TARGETS,
    days,
    logged_days: logged.length,
    averages: logged.length
      ? {
          kcal: logged.reduce((sum, day) => sum + day.totals.kcal, 0) / logged.length,
          protein_g: 0,
          carbs_g: 0,
          fat_g: 0,
          fibre_g: 0,
        }
      : null,
  }
}
