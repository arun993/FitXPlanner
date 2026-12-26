import { zodResolver } from '@hookform/resolvers/zod'
import { Mail, UserRound } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useLocation } from 'react-router'
import { z } from '@/lib/zod'

import { GuestButton } from '@/components/auth/GuestButton'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { PasswordInput } from '@/components/ui/PasswordInput'
import { useAuth } from '@/hooks/useAuth'
import { useDocumentTitle } from '@/hooks/useDocumentTitle'
import { applyApiErrors } from '@/lib/form-errors'
import { emailSchema, fullNameSchema, newPasswordSchema } from '@/lib/validation'
import { registerAccount } from '@/services/auth'

const registerSchema = z
  .object({
    full_name: fullNameSchema,
    email: emailSchema,
    password: newPasswordSchema,
    confirm_password: z.string().min(1, 'Enter your password again'),
  })
  .refine((values) => values.password === values.confirm_password, {
    path: ['confirm_password'],
    error: 'Passwords do not match',
  })

type RegisterValues = z.infer<typeof registerSchema>

export default function RegisterPage() {
  useDocumentTitle('Create your account')
  const { signIn } = useAuth()
  const location = useLocation()
  const [formError, setFormError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: { full_name: '', email: '', password: '', confirm_password: '' },
  })

  // New accounts have no profile yet, so the onboarding gate takes over after sign-in.
  const onSubmit = handleSubmit(async ({ full_name, email, password }) => {
    setFormError(null)
    try {
      const { access_token } = await registerAccount({ full_name, email, password })
      await signIn(access_token)
    } catch (error) {
      setFormError(applyApiErrors(error, setError, ['full_name', 'email', 'password']))
    }
  })

  return (
    <>
      <h1 className="text-2xl font-semibold tracking-tight">Create your account</h1>
      <p className="mt-1.5 text-sm text-muted">
        Next, you will tell FitPlanner about your body, goal, diet and budget.
      </p>

      {formError && (
        <Alert tone="danger" className="mt-6">
          {formError}
        </Alert>
      )}

      <form noValidate onSubmit={onSubmit} className="mt-6 space-y-4">
        <Input
          label="Full name"
          autoComplete="name"
          icon={UserRound}
          error={errors.full_name?.message}
          {...register('full_name')}
        />
        <Input
          label="Email"
          type="email"
          autoComplete="email"
          inputMode="email"
          icon={Mail}
          error={errors.email?.message}
          {...register('email')}
        />
        <PasswordInput
          label="Password"
          autoComplete="new-password"
          hint="At least 8 characters. A short phrase is easy to remember and hard to guess."
          error={errors.password?.message}
          {...register('password')}
        />
        <PasswordInput
          label="Confirm password"
          autoComplete="new-password"
          error={errors.confirm_password?.message}
          {...register('confirm_password')}
        />
        <Button type="submit" size="lg" fullWidth loading={isSubmitting}>
          Create account
        </Button>
        <p className="text-center text-xs text-muted">
          FitPlanner gives educational guidance, not medical advice.
        </p>
      </form>

      <GuestButton />
      <p className="mt-6 text-center text-sm text-muted">
        Already have an account?{' '}
        <Link
          to={{ pathname: '/login', search: location.search }}
          className="font-semibold text-brand-700 hover:underline dark:text-brand-400"
        >
          Sign in
        </Link>
      </p>
    </>
  )
}
