import { zodResolver } from '@hookform/resolvers/zod'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Mail, RefreshCw, Save, UserRound } from 'lucide-react'
import { useState } from 'react'
import { FormProvider, useForm } from 'react-hook-form'

import {
  BodySection,
  GoalSection,
  HealthSection,
  LifestyleSection,
} from '@/components/profile/ProfileSections'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { PageHeader } from '@/components/ui/PageHeader'
import { Skeleton } from '@/components/ui/Skeleton'
import { getSection } from '@/config/sections'
import { useCurrentUser } from '@/hooks/useAuth'
import { useToast } from '@/hooks/useToast'
import { formatDate } from '@/lib/format'
import { applyApiErrors } from '@/lib/form-errors'
import {
  formToUpdate,
  PROFILE_FIELDS,
  PROFILE_FORM_VALIDATION,
  PROFILE_STEPS,
  profileFormField,
  profileFormSchema,
  profileToForm,
  type ProfileFormInput,
  type ProfileFormOutput,
} from '@/lib/profile-form'
import { BODY_ANALYSIS_QUERY_KEY, PROFILE_QUERY_KEY } from '@/lib/queryKeys'
import { getProfile, saveProfile } from '@/services/profile'
import type { Profile } from '@/types/api'

const SECTION = getSection('profile')

const SECTIONS = [
  { step: PROFILE_STEPS[0], Component: BodySection },
  { step: PROFILE_STEPS[1], Component: LifestyleSection },
  { step: PROFILE_STEPS[2], Component: GoalSection },
  { step: PROFILE_STEPS[3], Component: HealthSection },
]

function AccountCard() {
  const user = useCurrentUser()
  return (
    <Card>
      <CardHeader title="Account" />
      <CardContent>
        <dl className="space-y-4 text-sm">
          <div className="flex gap-3">
            <UserRound className="mt-0.5 size-4 shrink-0 text-muted" aria-hidden />
            <div className="min-w-0">
              <dt className="text-muted">Name</dt>
              <dd className="truncate font-medium">{user.full_name}</dd>
            </div>
          </div>
          <div className="flex gap-3">
            <Mail className="mt-0.5 size-4 shrink-0 text-muted" aria-hidden />
            <div className="min-w-0">
              <dt className="text-muted">Email</dt>
              <dd className="truncate font-medium">{user.email ?? 'Guest account (no email)'}</dd>
            </div>
          </div>
        </dl>
        {user.is_guest && user.guest_expires_at && (
          <p className="mt-4 text-xs text-muted">
            This guest account is deleted on {formatDate(user.guest_expires_at)} unless you create
            an account.
          </p>
        )}
      </CardContent>
    </Card>
  )
}

function ProfileEditor({ profile }: { profile: Profile }) {
  const queryClient = useQueryClient()
  const toast = useToast()
  const [formError, setFormError] = useState<string | null>(null)
  const form = useForm<ProfileFormInput, unknown, ProfileFormOutput>({
    resolver: zodResolver(profileFormSchema),
    defaultValues: profileToForm(profile),
    ...PROFILE_FORM_VALIDATION,
  })
  const { isDirty, isSubmitting } = form.formState

  const onSubmit = form.handleSubmit(async (values) => {
    setFormError(null)
    try {
      const saved = await saveProfile(formToUpdate(values))
      queryClient.setQueryData(PROFILE_QUERY_KEY, saved)
      void queryClient.invalidateQueries({ queryKey: BODY_ANALYSIS_QUERY_KEY }) // targets change too
      form.reset(profileToForm(saved))
      toast.success('Profile saved')
    } catch (error) {
      setFormError(applyApiErrors(error, form.setError, PROFILE_FIELDS, profileFormField))
    }
  })

  return (
    <FormProvider {...form}>
      <form noValidate onSubmit={onSubmit} className="space-y-6">
        {formError && <Alert tone="danger">{formError}</Alert>}
        {SECTIONS.map(({ step, Component }) => (
          <Card key={step.id}>
            <CardHeader title={step.title} description={step.description} />
            <CardContent>
              <Component />
            </CardContent>
          </Card>
        ))}
        <div className="sticky bottom-0 -mx-4 flex items-center justify-end gap-3 border-t border-border bg-background/90 px-4 py-3 backdrop-blur-md sm:mx-0 sm:rounded-xl sm:border">
          <p className="mr-auto text-sm text-muted" aria-live="polite">
            {isDirty ? 'You have unsaved changes.' : 'All changes saved.'}
          </p>
          <Button
            variant="ghost"
            disabled={!isDirty || isSubmitting}
            onClick={() => form.reset(profileToForm(profile))}
          >
            Discard
          </Button>
          <Button type="submit" icon={Save} loading={isSubmitting} disabled={!isDirty}>
            Save changes
          </Button>
        </div>
      </form>
    </FormProvider>
  )
}

export default function ProfilePage() {
  const user = useCurrentUser()
  const profile = useQuery({
    queryKey: PROFILE_QUERY_KEY,
    queryFn: ({ signal }) => getProfile(signal),
  })

  return (
    <>
      <PageHeader title={SECTION.label} description={SECTION.summary} />
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_18rem]">
        <div className="min-w-0 space-y-6">
          {user.is_guest && (
            <Alert tone="info" title="This is a sample profile">
              Change anything you like; FitPlanner will use your own details from then on.
            </Alert>
          )}
          {profile.isPending && (
            <div className="space-y-6" aria-busy="true">
              <span className="sr-only">Loading your profile</span>
              {SECTIONS.map(({ step }) => (
                <Skeleton key={step.id} className="h-56 w-full rounded-card" />
              ))}
            </div>
          )}
          {profile.isError && (
            <Alert tone="danger" title="Your profile could not be loaded">
              <p>{profile.error.message}</p>
              <Button
                variant="outline"
                size="sm"
                icon={RefreshCw}
                className="mt-3"
                onClick={() => void profile.refetch()}
              >
                Try again
              </Button>
            </Alert>
          )}
          {profile.data && <ProfileEditor profile={profile.data} />}
        </div>
        <div className="lg:sticky lg:top-24 lg:self-start">
          <AccountCard />
        </div>
      </div>
    </>
  )
}
