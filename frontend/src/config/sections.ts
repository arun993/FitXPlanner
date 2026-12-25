import {
  Bot,
  Calculator,
  CircleUserRound,
  Dumbbell,
  LayoutDashboard,
  NotebookPen,
  Salad,
  Settings,
  ShoppingBasket,
  TrendingUp,
  type LucideIcon,
} from 'lucide-react'

export type SectionId =
  | 'dashboard'
  | 'profile'
  | 'diet'
  | 'calculator'
  | 'diary'
  | 'workouts'
  | 'progress'
  | 'grocery'
  | 'assistant'
  | 'settings'

export interface Section {
  id: SectionId
  path: `/${string}`
  label: string
  icon: LucideIcon
  /** One sentence shown under the page title. */
  summary: string
  /** Roadmap phase that builds the section's main feature (docs/ROADMAP.md). */
  phase: number
  /** What the section will do, shown until that phase is built. */
  plannedFeatures: string[]
}

/** The ten sidebar sections, in the order of the project brief. Settings sits at the bottom. */
export const SECTIONS: readonly Section[] = [
  {
    id: 'dashboard',
    path: '/dashboard',
    label: 'Dashboard',
    icon: LayoutDashboard,
    summary: 'Your day at a glance: targets, meals, intake and progress.',
    phase: 4,
    plannedFeatures: [
      'Calorie, protein, carbohydrate and fat targets from your body analysis',
      "Today's planned meals and their estimated cost",
      'Intake so far compared with your targets',
      'Weight trend towards your goal',
    ],
  },
  {
    id: 'profile',
    path: '/profile',
    label: 'My Profile',
    icon: CircleUserRound,
    summary: 'Body measurements, goal, diet type, budget and food preferences.',
    phase: 3,
    plannedFeatures: [
      'Age, height, current and target weight, optional body-fat percentage',
      'Activity level, workout frequency and experience',
      'Goal, diet type (vegetarian, eggetarian, non-vegetarian, vegan) and daily budget in ₹',
      'Meals per day, allergies, disliked foods and preferred Indian foods',
    ],
  },
  {
    id: 'diet',
    path: '/diet',
    label: 'Diet Planner',
    icon: Salad,
    summary: 'A daily Indian meal plan that fits your calories, protein and ₹ budget.',
    phase: 6,
    plannedFeatures: [
      'Breakfast, mid-morning snack, lunch, evening snack and dinner with grams per food',
      'Calories, protein, carbohydrates, fat and estimated cost for every item',
      'Regenerate the plan, replace a meal or a single food, adjust quantities',
      'Cheaper same-role swaps when a plan is over budget (Phase 7)',
    ],
  },
  {
    id: 'calculator',
    path: '/calculator',
    label: 'Calorie Calculator',
    icon: Calculator,
    summary: 'Search a food, enter grams and see its nutrition.',
    phase: 5,
    plannedFeatures: [
      'Search raw and cooked Indian foods, fruit, vegetables, dairy, grains, pulses, nuts, eggs and meat',
      'Calories, protein, carbohydrates, fat and fibre for any quantity',
      'Values from published composition tables (IFCT 2017, USDA FoodData Central), with the source shown',
      'Your own custom foods and recipes',
    ],
  },
  {
    id: 'diary',
    path: '/diary',
    label: 'Food Diary',
    icon: NotebookPen,
    summary: 'Log what you eat and compare it with your targets.',
    phase: 8,
    plannedFeatures: [
      'Add foods to breakfast, lunch, evening snacks and dinner',
      'Calories consumed, remaining and macros against your targets',
      'Progress bars and nutrition charts',
      'Edit or delete entries and browse past days',
    ],
  },
  {
    id: 'workouts',
    path: '/workouts',
    label: 'Workout Planner',
    icon: Dumbbell,
    summary: 'Training plans for your goal, experience, equipment and schedule.',
    phase: 9,
    plannedFeatures: [
      'Push/Pull/Legs, Upper/Lower, Full body and beginner routines',
      'Sets, repetitions, rest and instructions for every exercise',
      'Mark workouts as completed',
      'An exercise library by muscle group and equipment',
    ],
  },
  {
    id: 'progress',
    path: '/progress',
    label: 'Progress Tracker',
    icon: TrendingUp,
    summary: 'Weight and measurements over time.',
    phase: 8,
    plannedFeatures: [
      'Record weight, waist, chest, arm and hip measurements and body fat',
      'Weight chart and measurement history',
      'Goal completion percentage',
      'Weekly and monthly summaries',
    ],
  },
  {
    id: 'grocery',
    path: '/grocery',
    label: 'Grocery Planner',
    icon: ShoppingBasket,
    summary: 'A weekly shopping list from your diet plan, with estimated costs.',
    phase: 9,
    plannedFeatures: [
      'Quantities for the week, grouped by category',
      'Estimated total against your weekly food budget',
      'Mark items as purchased, edit quantities, add or remove items',
    ],
  },
  {
    id: 'assistant',
    path: '/assistant',
    label: 'AI Fitness Assistant',
    icon: Bot,
    summary: 'Ask fitness and nutrition questions, answered with your own data.',
    phase: 10,
    plannedFeatures: [
      'Answers that use your profile, targets and the food database',
      'Ideas such as a high-protein breakfast within ₹100',
      'Educational guidance only, never medical diagnosis or treatment',
    ],
  },
  {
    id: 'settings',
    path: '/settings',
    label: 'Settings',
    icon: Settings,
    summary: 'Appearance and account settings.',
    phase: 2,
    plannedFeatures: [],
  },
]

export function getSection(id: SectionId): Section {
  const section = SECTIONS.find((item) => item.id === id)
  if (!section) throw new Error(`Unknown section: ${id}`)
  return section
}
