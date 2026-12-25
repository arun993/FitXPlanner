import { zodResolver } from '@hookform/resolvers/zod'
import { useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, ArrowRight, Check } from 'lucide-react'
import { useRef, useState } from 'react'
import { FormProvider, useForm } from 'react-hook-form'
import { Navigate } from 'react-router'

import { SignOutButton } from '@/components/auth/SignOutButton'
import { Logo } from '@/components/layout/Logo'
import { PROFILE_SECTION_COMPONENTS } from '@/components/profile/ProfileSections'
import { ThemeToggle } from '@/components/theme/ThemeToggle'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Card, CardContent } from '@/components/ui/Card'
import { useCurrentUser } from '@/hooks/useAuth'
import { useDocumentTitle } from '@/hooks/useDocumentTitle'
import { useToast } from '@/hooks/useToast'
import { cn } from '@/lib/cn'
import { firstName } from '@/lib/format'
import { applyApiErrors } from '@/lib/form-errors'
import {
  EMPTY_PROFILE_FORM,
  formToUpdate,
  profileFormField,
  PROFILE_FIELDS,
  PROFILE_FORM_VALIDATION,
  PROFILE_STEPS,
  profileFormSchema,
  stepOfField,
  type ProfileFormInput,
  type ProfileFormOutput,
} from '@/lib/profile-form'
import { BODY_ANALYSIS_QUERY_KEY, CURRENT_USER_QUERY_KEY, PROFILE_QUERY_KEY } from '@/lib/queryKeys'
import { saveProfile } from '@/services/profile'

function StepIndicator({ current }: { current: number }) {
  return (
    <ol className="grid grid-cols-4 gap-2" aria-label="Set-up steps">
      {PROFILE_STEPS.map((step, index) => {
        const done = index < current
        const active = index === current
        return (
          <li key={step.id} aria-current={active ? 'step' : undefined} className="min-w-0">
            <span
              className={cn(
                'block h-1.5 rounded-full transition-colors',
                done || active ? 'bg-brand-600 dark:bg-brand-500' : 'bg-surface-muted',
              )}
            />
            <span
              className={cn(
                'mt-2 flex items-center gap-1 truncate text-xs font-medium',
                active ? 'text-foreground' : 'text-muted',
              )}
            >
              {done && <Check className="size-3.5 shrink-0" aria-hidden />}
              <span className="truncate">{step.title}</span>
              {done && <span className="sr-only"> (done)</span>}
            </span>
          </li>
        )
      })}
    </ol>
  )
}

/** The onboarding gate: four short steps, then the app opens. */
export default function OnboardingPage() {
  useDocumentTitle('Set up your profile')
  const user = useCurrentUser()
  const queryClient = useQueryClient()
  const toast = useToast()
  const [step, setStep] = useState(0)
  const [formError, setFormError] = useState<string | null>(null)
  const headingRef = useRef<HTMLHeadingElement>(null)
  const form = useForm<ProfileFormInput, unknown, ProfileFormOutput>({
    resolver: zodResolver(profileFormSchema),
    defaultValues: EMPTY_PROFILE_FORM,
    ...PROFILE_FORM_VALIDATION,
  })

  if (user.has_profile) return <Navigate to="/dashboard" replace />

  const current = PROFILE_STEPS[step]
  const Section = PROFILE_SECTION_COMPONENTS[current.id as keyof typeof PROFILE_SECTION_COMPONENTS]
  const isLast = step === PROFILE_STEPS.length - 1

  const goTo = (index: number) => {
    setStep(index)
    setFormError(null)
    requestAnimationFrame(() => headingRef.current?.focus())
  }

  const next = async () => {
    if (await form.trigger(current.fields, { shouldFocus: true })) goTo(step + 1)
  }

  const finish = form.handleSubmit(async (values) => {
    setFormError(null)
    try {
      const profile = await saveProfile(formToUpdate(values))
      queryClient.setQueryData(PROFILE_QUERY_KEY, profile)
      void queryClient.invalidateQueries({ queryKey: BODY_ANALYSIS_QUERY_KEY })
      // has_profile turns true, the onboarding gate opens and this page redirects.
      await queryClient.invalidateQueries({ queryKey: CURRENT_USER_QUERY_KEY })
      toast.success('Profile saved', { description: 'Welcome to FitPlanner.' })
    } catch (error) {
      setFormError(applyApiErrors(error, form.setError, PROFILE_FIELDS, profileFormField))
      const firstError = PROFILE_FIELDS.find((field) => form.getFieldState(field).error)
      if (firstError) goTo(stepOfField(firstError))
    }
  })

  return (
    <div className="min-h-svh px-4 py-6 sm:px-6">
      <div className="mx-auto max-w-2xl">
        <header className="flex items-center justify-between">
          <Logo />
          <div className="flex items-center gap-1">
            <ThemeToggle />
            <SignOutButton variant="ghost" size="sm" />
          </div>
        </header>

        <main className="mt-10">
          <p className="text-sm font-medium text-brand-700 dark:text-brand-400">
            Welcome, {firstName(user.full_name)}
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight sm:text-3xl">
            Set up your profile
          </h1>
          <p className="mt-2 text-muted">
            FitPlanner uses these details to calculate your targets and plan meals within your
            budget. You can change them later in My Profile.
          </p>

          <div className="mt-8">
            <StepIndicator current={step} />
          </div>

          <FormProvider {...form}>
            <form
              noValidate
              onSubmit={(event) => {
                event.preventDefault()
                if (isLast) void finish(event)
                else void next()
              }}
            >
              <Card className="mt-6">
                <CardContent className="space-y-6">
                  <div>
                    <h2
                      ref={headingRef}
                      tabIndex={-1}
                      className="text-lg font-semibold tracking-tight focus:outline-none"
                    >
                      <span className="text-muted">
                        Step {step + 1} of {PROFILE_STEPS.length}:{' '}
                      </span>
                      {current.title}
                    </h2>
                    <p className="mt-1 text-sm text-muted">{current.description}</p>
                  </div>
                  {formError && <Alert tone="danger">{formError}</Alert>}
                  <Section />
                </CardContent>
              </Card>

              <div className="mt-6 flex items-center justify-between gap-3">
                <Button
                  variant="ghost"
                  icon={ArrowLeft}
                  onClick={() => goTo(step - 1)}
                  className={cn(step === 0 && 'invisible')}
                >
                  Back
                </Button>
                {isLast ? (
                  <Button type="submit" icon={Check} loading={form.formState.isSubmitting}>
                    Finish set-up
                  </Button>
                ) : (
                  <Button type="submit">
                    Continue
                    <ArrowRight className="size-4" aria-hidden />
                  </Button>
                )}
              </div>
            </form>
          </FormProvider>

          <p className="mt-8 text-center text-xs text-muted">
            FitPlanner gives educational guidance, not medical advice.
          </p>
        </main>
      </div>
    </div>
  )
}
