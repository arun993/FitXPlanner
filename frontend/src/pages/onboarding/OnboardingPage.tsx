import { ClipboardList, LogOut } from 'lucide-react'
import { Navigate } from 'react-router'

import { Logo } from '@/components/layout/Logo'
import { ThemeToggle } from '@/components/theme/ThemeToggle'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { useAuth, useCurrentUser } from '@/hooks/useAuth'
import { useDocumentTitle } from '@/hooks/useDocumentTitle'
import { firstName } from '@/lib/format'

const STEPS = [
  { title: 'Body', text: 'Age, gender, height, current and target weight, optional body fat' },
  { title: 'Lifestyle', text: 'Activity level, daily routine, workouts per week, experience' },
  {
    title: 'Goal and diet',
    text: 'Fitness goal, diet type, daily food budget in ₹, meals per day',
  },
  { title: 'Foods', text: 'Allergies, foods you dislike and Indian foods you prefer' },
]

/** Where signed-in users without a profile land (the onboarding gate). */
export default function OnboardingPage() {
  useDocumentTitle('Set up your profile')
  const user = useCurrentUser()
  const { signOut } = useAuth()

  if (user.has_profile) return <Navigate to="/dashboard" replace />

  return (
    <div className="min-h-svh px-4 py-6 sm:px-6">
      <div className="mx-auto max-w-2xl">
        <header className="flex items-center justify-between">
          <Logo />
          <div className="flex items-center gap-1">
            <ThemeToggle />
            <Button variant="ghost" size="sm" icon={LogOut} onClick={signOut}>
              Sign out
            </Button>
          </div>
        </header>

        <main className="mt-10 sm:mt-14">
          <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
            Welcome, {firstName(user.full_name)}
          </h1>
          <p className="mt-2 text-muted">
            FitPlanner uses a few details about you to calculate your targets and plan affordable
            meals.
          </p>

          <Card className="mt-8">
            <EmptyState
              icon={ClipboardList}
              title="Guided set-up"
              description="The set-up form is built in Phase 3. It will ask for:"
            >
              <ol className="space-y-3 text-left">
                {STEPS.map((step, index) => (
                  <li key={step.title} className="flex gap-3">
                    <span className="grid size-7 shrink-0 place-items-center rounded-full bg-surface-muted text-xs font-semibold">
                      {index + 1}
                    </span>
                    <div>
                      <p className="text-sm font-semibold">{step.title}</p>
                      <p className="text-sm text-muted">{step.text}</p>
                    </div>
                  </li>
                ))}
              </ol>
              <Badge tone="info" className="mt-6">
                Arrives in Phase 3
              </Badge>
            </EmptyState>
          </Card>
        </main>
      </div>
    </div>
  )
}
