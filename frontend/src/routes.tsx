import type { ComponentType } from 'react'
import { Navigate, type RouteObject } from 'react-router'

import { FullPageLoader } from '@/components/routing/FullPageStatus'
import { GuestOnly, RequireAuth, RequireProfile } from '@/components/routing/guards'
import { getSection, type SectionId } from '@/config/sections'
import AppLayout from '@/layouts/AppLayout'
import AuthLayout from '@/layouts/AuthLayout'
import NotFoundPage from '@/pages/NotFoundPage'
import RouteErrorPage from '@/pages/RouteErrorPage'
import SystemStatusPage from '@/pages/SystemStatusPage'

/**
 * Pages load on demand, so each page's code (and libraries only it uses, such as the form
 * libraries) downloads when the page is first opened. Layouts and guards stay in the main
 * bundle, so the shell appears at once.
 */
function lazyPage(load: () => Promise<{ default: ComponentType }>): Pick<RouteObject, 'lazy'> {
  return { lazy: async () => ({ Component: (await load()).default }) }
}

/** Sections whose pages are built in later phases; each shows its planned features for now. */
const PLANNED: SectionId[] = ['assistant']

const plannedRoutes: RouteObject[] = PLANNED.map((id) => {
  const section = getSection(id)
  return {
    path: section.path.slice(1),
    lazy: async () => {
      const { default: PlannedSectionPage } = await import('@/pages/PlannedSectionPage')
      return { element: <PlannedSectionPage section={section} /> }
    },
  }
})

/** Development-only routes; `import.meta.env.DEV` is false in production builds. */
const devRoutes: RouteObject[] = import.meta.env.DEV
  ? [{ path: '/dev/components', ...lazyPage(() => import('@/pages/dev/ComponentsPage')) }]
  : []

/**
 * Route tree. Guards are layout routes:
 *   GuestOnly       /login, /register (signed-in users are sent on)
 *   RequireAuth     everything private (anonymous users go to /login?next=…)
 *   RequireProfile  the app itself (users without a profile go to /onboarding)
 */
export const routes: RouteObject[] = [
  {
    errorElement: <RouteErrorPage />,
    hydrateFallbackElement: <FullPageLoader />,
    children: [
      { path: '/status', element: <SystemStatusPage /> },
      {
        element: <GuestOnly />,
        children: [
          {
            element: <AuthLayout />,
            children: [
              { path: '/login', ...lazyPage(() => import('@/pages/auth/LoginPage')) },
              { path: '/register', ...lazyPage(() => import('@/pages/auth/RegisterPage')) },
            ],
          },
        ],
      },
      {
        element: <RequireAuth />,
        children: [
          { path: '/onboarding', ...lazyPage(() => import('@/pages/onboarding/OnboardingPage')) },
          {
            element: <RequireProfile />,
            children: [
              {
                path: '/',
                element: <AppLayout />,
                children: [
                  { index: true, element: <Navigate to="/dashboard" replace /> },
                  {
                    path: 'dashboard',
                    ...lazyPage(() => import('@/pages/dashboard/DashboardPage')),
                  },
                  // Under /dashboard, so the Dashboard item stays highlighted in the sidebar.
                  {
                    path: 'dashboard/body-analysis',
                    ...lazyPage(() => import('@/pages/body-analysis/BodyAnalysisPage')),
                  },
                  { path: 'profile', ...lazyPage(() => import('@/pages/profile/ProfilePage')) },
                  { path: 'diet', ...lazyPage(() => import('@/pages/diet/DietPlannerPage')) },
                  // Under /diet, so the Diet Planner item stays highlighted.
                  {
                    path: 'diet/history',
                    ...lazyPage(() => import('@/pages/diet/DietHistoryPage')),
                  },
                  {
                    path: 'diet/plans/:planId',
                    ...lazyPage(() => import('@/pages/diet/DietPlanPage')),
                  },
                  {
                    path: 'calculator',
                    ...lazyPage(() => import('@/pages/calculator/CalculatorPage')),
                  },
                  // Under /calculator, so the Calorie Calculator item stays highlighted.
                  {
                    path: 'calculator/prices',
                    ...lazyPage(() => import('@/pages/calculator/PricesPage')),
                  },
                  ...['calculator/foods/new', 'calculator/foods/:foodId/edit'].map((path) => ({
                    path,
                    ...lazyPage(() => import('@/pages/calculator/CustomFoodPage')),
                  })),
                  ...['calculator/recipes/new', 'calculator/recipes/:foodId/edit'].map((path) => ({
                    path,
                    ...lazyPage(() => import('@/pages/calculator/RecipePage')),
                  })),
                  { path: 'diary', ...lazyPage(() => import('@/pages/diary/DiaryPage')) },
                  {
                    path: 'progress',
                    ...lazyPage(() => import('@/pages/progress/ProgressPage')),
                  },
                  {
                    path: 'workouts',
                    ...lazyPage(() => import('@/pages/workouts/WorkoutPlannerPage')),
                  },
                  // Under /workouts, so the Workout Planner item stays highlighted.
                  {
                    path: 'workouts/exercises',
                    ...lazyPage(() => import('@/pages/workouts/ExerciseLibraryPage')),
                  },
                  {
                    path: 'grocery',
                    ...lazyPage(() => import('@/pages/grocery/GroceryPlannerPage')),
                  },
                  ...plannedRoutes,
                  { path: 'settings', ...lazyPage(() => import('@/pages/settings/SettingsPage')) },
                ],
              },
            ],
          },
        ],
      },
      ...devRoutes,
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]
