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
}

/** The ten sidebar sections, in the order of the project brief. Settings sits at the bottom. */
export const SECTIONS: readonly Section[] = [
  {
    id: 'dashboard',
    path: '/dashboard',
    label: 'Dashboard',
    icon: LayoutDashboard,
    summary: 'Your day at a glance: targets, meals, intake and progress.',
  },
  {
    id: 'profile',
    path: '/profile',
    label: 'My Profile',
    icon: CircleUserRound,
    summary: 'Body measurements, goal, diet type, budget and food preferences.',
  },
  {
    id: 'diet',
    path: '/diet',
    label: 'Diet Planner',
    icon: Salad,
    summary: 'A daily Indian meal plan that fits your calories, protein and ₹ budget.',
  },
  {
    id: 'calculator',
    path: '/calculator',
    label: 'Calorie Calculator',
    icon: Calculator,
    summary: 'Search a food, enter grams and see its nutrition.',
  },
  {
    id: 'diary',
    path: '/diary',
    label: 'Food Diary',
    icon: NotebookPen,
    summary: 'Log what you eat and compare it with your targets.',
  },
  {
    id: 'workouts',
    path: '/workouts',
    label: 'Workout Planner',
    icon: Dumbbell,
    summary: 'Training plans for your goal, experience, equipment and schedule.',
  },
  {
    id: 'progress',
    path: '/progress',
    label: 'Progress Tracker',
    icon: TrendingUp,
    summary: 'Weight and measurements over time.',
  },
  {
    id: 'grocery',
    path: '/grocery',
    label: 'Grocery Planner',
    icon: ShoppingBasket,
    summary: 'A weekly shopping list from your diet plan, with estimated costs.',
  },
  {
    id: 'assistant',
    path: '/assistant',
    label: 'AI Fitness Assistant',
    icon: Bot,
    summary: 'Ask fitness and nutrition questions, answered with your own data.',
  },
  {
    id: 'settings',
    path: '/settings',
    label: 'Settings',
    icon: Settings,
    summary: 'Appearance and account settings.',
  },
]

export function getSection(id: SectionId): Section {
  const section = SECTIONS.find((item) => item.id === id)
  if (!section) throw new Error(`Unknown section: ${id}`)
  return section
}
