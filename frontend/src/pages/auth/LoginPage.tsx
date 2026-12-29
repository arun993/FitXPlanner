import { zodResolver } from '@hookform/resolvers/zod'
import { Mail } from 'lucide-react'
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
import { emailSchema } from '@/lib/validation'
import { login } from '@/services/auth'

const loginSchema = z.object({
  email: emailSchema,
  password: z.string().min(1, 'Enter your password'),
})

type LoginValues = z.infer<typeof loginSchema>

export default function LoginPage() {
  useDocumentTitle('Sign in')
  const { signIn } = useAuth()
  const location = useLocation()
  const [formError, setFormError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', password: '' },
  })

  // On success the GuestOnly route sends the user on to ?next= or the dashboard.
  const onSubmit = handleSubmit(async (values) => {
    setFormError(null)
    try {
      const { access_token } = await login(values)
      await signIn(access_token)
    } catch (error) {
      setFormError(applyApiErrors(error, setError, ['email', 'password']))
    }
  })

  return (
    <>
      <h1 className="text-2xl font-semibold tracking-tight">Welcome back</h1>
      <p className="mt-1.5 text-sm text-muted">Sign in to see your plan, diary and progress.</p>

      {formError && (
        <Alert tone="danger" className="mt-6">
          {formError}
        </Alert>
      )}

      <form noValidate onSubmit={onSubmit} className="mt-6 space-y-4">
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
          autoComplete="current-password"
          error={errors.password?.message}
          {...register('password')}
        />
        <Button type="submit" size="lg" fullWidth loading={isSubmitting}>
          Sign in
        </Button>
      </form>

      <GuestButton />

      <p className="mt-6 text-center text-sm text-muted">
        New to FitPlanner?{' '}
        <Link
          to={{ pathname: '/register', search: location.search }}
          className="font-semibold text-brand-700 hover:underline dark:text-brand-400"
        >
          Create an account
        </Link>
      </p>
    </>
  )
}
