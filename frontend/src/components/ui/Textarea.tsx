import { useId, type ComponentProps, type ReactNode } from 'react'

import { Field } from '@/components/ui/Field'
import { controlClasses, fieldMessageId, type FieldMessageProps } from '@/components/ui/field-utils'
import { cn } from '@/lib/cn'

interface TextareaProps extends ComponentProps<'textarea'>, FieldMessageProps {
  label: ReactNode
  containerClassName?: string
}

/** Labelled multi-line text box. Spread React Hook Form's register() into it. */
export function Textarea({
  label,
  hint,
  error,
  id,
  required,
  rows = 4,
  className,
  containerClassName,
  ...props
}: TextareaProps) {
  const generatedId = useId()
  const textareaId = id ?? generatedId

  return (
    <Field
      id={textareaId}
      label={label}
      hint={hint}
      error={error}
      required={required}
      className={containerClassName}
    >
      <textarea
        id={textareaId}
        rows={rows}
        required={required}
        aria-invalid={error ? true : undefined}
        aria-describedby={fieldMessageId(textareaId, { hint, error })}
        className={cn(controlClasses, 'h-auto py-2', className)}
        {...props}
      />
    </Field>
  )
}
