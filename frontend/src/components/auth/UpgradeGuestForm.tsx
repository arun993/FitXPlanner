import { zodResolver } from '@hookform/resolvers/zod'
import { Mail, UserRound } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { z } from '@/lib/zod'

import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { PasswordInput } from '@/components/ui/PasswordInput'
import { useAuth } from '@/hooks/useAuth'
import { useToast } from '@/hooks/useToast'
import { applyApiErrors } from '@/lib/form-errors'
import { emailSchema, fullNameSchema, newPasswordSchema } from '@/lib/validation'
import { upgradeGuest } from '@/services/auth'

const upgradeSchema = z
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

type UpgradeValues = z.infer<typeof upgradeSchema>

/** Turns the guest account into a normal one. Everything entered so far is kept. */
export function UpgradeGuestForm({ onDone }: { onDone?: () => void }) {
  const { signIn } = useAuth()
  const toast = useToast()
  const [formError, setFormError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<UpgradeValues>({
    resolver: zodResolver(upgradeSchema),
    defaultValues: { full_name: '', email: '', password: '', confirm_password: '' },
  })

  const onSubmit = handleSubmit(async ({ full_name, email, password }) => {
    setFormError(null)
    try {
      const { access_token } = await upgradeGuest({ full_name, email, password })
      await signIn(access_token)
      toast.success('Account created', {
        description: 'Your data is saved. Sign in with your email next time.',
      })
      onDone?.()
    } catch (error) {
      setFormError(applyApiErrors(error, setError, ['full_name', 'email', 'password']))
    }
  })

  return (
    <form noValidate onSubmit={onSubmit} className="space-y-4">
      {formError && <Alert tone="danger">{formError}</Alert>}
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
        hint="At least 8 characters."
        error={errors.password?.message}
        {...register('password')}
      />
      <PasswordInput
        label="Confirm password"
        autoComplete="new-password"
        error={errors.confirm_password?.message}
        {...register('confirm_password')}
      />
      <Button type="submit" fullWidth loading={isSubmitting}>
        Create account and keep my data
      </Button>
    </form>
  )
}
