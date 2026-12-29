import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { z } from '@/lib/zod'

import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { PasswordInput } from '@/components/ui/PasswordInput'
import { useAuth } from '@/hooks/useAuth'
import { useToast } from '@/hooks/useToast'
import { applyApiErrors } from '@/lib/form-errors'
import { newPasswordSchema } from '@/lib/validation'
import { changePassword } from '@/services/auth'

const changePasswordSchema = z
  .object({
    current_password: z.string().min(1, 'Enter your current password'),
    new_password: newPasswordSchema,
    confirm_password: z.string().min(1, 'Enter the new password again'),
  })
  .refine((values) => values.new_password === values.confirm_password, {
    path: ['confirm_password'],
    error: 'Passwords do not match',
  })
  .refine((values) => values.new_password !== values.current_password, {
    path: ['new_password'],
    error: 'Choose a password that differs from the current one',
  })

type ChangePasswordValues = z.infer<typeof changePasswordSchema>

const EMPTY = { current_password: '', new_password: '', confirm_password: '' }

/** Changes the password; this device stays signed in, every other one is signed out. */
export function ChangePasswordForm() {
  const { signIn } = useAuth()
  const toast = useToast()
  const [formError, setFormError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    setError,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ChangePasswordValues>({
    resolver: zodResolver(changePasswordSchema),
    defaultValues: EMPTY,
  })

  const onSubmit = handleSubmit(async ({ current_password, new_password }) => {
    setFormError(null)
    try {
      const { access_token } = await changePassword({ current_password, new_password })
      await signIn(access_token)
      reset(EMPTY)
      toast.success('Password changed', { description: 'Other devices have been signed out.' })
    } catch (error) {
      setFormError(applyApiErrors(error, setError, ['current_password', 'new_password']))
    }
  })

  return (
    <form noValidate onSubmit={onSubmit} className="max-w-md space-y-4">
      {formError && <Alert tone="danger">{formError}</Alert>}
      <PasswordInput
        label="Current password"
        autoComplete="current-password"
        error={errors.current_password?.message}
        {...register('current_password')}
      />
      <PasswordInput
        label="New password"
        autoComplete="new-password"
        hint="At least 8 characters."
        error={errors.new_password?.message}
        {...register('new_password')}
      />
      <PasswordInput
        label="Confirm new password"
        autoComplete="new-password"
        error={errors.confirm_password?.message}
        {...register('confirm_password')}
      />
      <Button type="submit" loading={isSubmitting}>
        Change password
      </Button>
    </form>
  )
}
