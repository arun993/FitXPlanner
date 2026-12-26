import type { LucideIcon } from 'lucide-react'
import { useId, type ComponentProps, type ReactNode } from 'react'

import { Field } from '@/components/ui/Field'
import { controlClasses, fieldMessageId, type FieldMessageProps } from '@/components/ui/field-utils'
import { cn } from '@/lib/cn'

export interface InputProps extends Omit<ComponentProps<'input'>, 'size'>, FieldMessageProps {
  label: ReactNode
  /** Decorative icon inside the left edge of the input. */
  icon?: LucideIcon
  /** Element inside the right edge, e.g. a unit ("kg") or a show-password button. */
  trailing?: ReactNode
  containerClassName?: string
}

/** Labelled text input. Spread React Hook Form's register() into it; `ref` is forwarded. */
export function Input({
  label,
  hint,
  error,
  icon: Icon,
  trailing,
  id,
  required,
  className,
  containerClassName,
  ...props
}: InputProps) {
  const generatedId = useId()
  const inputId = id ?? generatedId

  return (
    <Field
      id={inputId}
      label={label}
      hint={hint}
      error={error}
      required={required}
      className={containerClassName}
    >
      <div className="relative">
        {Icon && (
          <Icon
            className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted"
            aria-hidden
          />
        )}
        <input
          id={inputId}
          required={required}
          aria-invalid={error ? true : undefined}
          aria-describedby={fieldMessageId(inputId, { hint, error })}
          className={cn(controlClasses, Icon && 'pl-9', trailing && 'pr-11', className)}
          {...props}
        />
        {trailing && (
          <div className="absolute inset-y-0 right-0 flex items-center pr-1.5 text-sm text-muted">
            {trailing}
          </div>
        )}
      </div>
    </Field>
  )
}
