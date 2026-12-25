import { LoaderCircle, type LucideIcon } from 'lucide-react'
import type { ComponentProps } from 'react'

import { buttonVariants, type ButtonStyleOptions } from '@/components/ui/button-variants'

export interface ButtonProps
  extends ComponentProps<'button'>, Omit<ButtonStyleOptions, 'className'> {
  /** Shows a spinner, disables the button and marks it busy for assistive technology. */
  loading?: boolean
  icon?: LucideIcon
}

export function Button({
  variant,
  size,
  fullWidth,
  loading = false,
  icon: Icon,
  disabled,
  className,
  children,
  type = 'button',
  ...props
}: ButtonProps) {
  const iconClass = size === 'sm' || size === 'icon-sm' ? 'size-3.5' : 'size-4'
  return (
    <button
      type={type}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={buttonVariants({ variant, size, fullWidth, className })}
      {...props}
    >
      {loading ? (
        <LoaderCircle className={`${iconClass} animate-spin`} aria-hidden />
      ) : (
        Icon && <Icon className={iconClass} aria-hidden />
      )}
      {children}
    </button>
  )
}
