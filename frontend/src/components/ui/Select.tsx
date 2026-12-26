import { ChevronDown } from 'lucide-react'
import { useId, type ComponentProps, type ReactNode } from 'react'

import { Field } from '@/components/ui/Field'
import { controlClasses, fieldMessageId, type FieldMessageProps } from '@/components/ui/field-utils'
import { cn } from '@/lib/cn'

export interface SelectOption {
  value: string
  label: string
  disabled?: boolean
}

export interface SelectProps extends Omit<ComponentProps<'select'>, 'size'>, FieldMessageProps {
  label: ReactNode
  options: SelectOption[]
  /** Optional first, empty choice such as "Select an option". */
  placeholder?: string
  containerClassName?: string
}

/** Labelled native <select>: keyboard, screen-reader and mobile friendly by default. */
export function Select({
  label,
  hint,
  error,
  options,
  placeholder,
  id,
  required,
  className,
  containerClassName,
  ...props
}: SelectProps) {
  const generatedId = useId()
  const selectId = id ?? generatedId

  return (
    <Field
      id={selectId}
      label={label}
      hint={hint}
      error={error}
      required={required}
      className={containerClassName}
    >
      <div className="relative">
        <select
          id={selectId}
          required={required}
          aria-invalid={error ? true : undefined}
          aria-describedby={fieldMessageId(selectId, { hint, error })}
          className={cn(controlClasses, 'appearance-none pr-9', className)}
          {...props}
        >
          {placeholder !== undefined && <option value="">{placeholder}</option>}
          {options.map((option) => (
            <option key={option.value} value={option.value} disabled={option.disabled}>
              {option.label}
            </option>
          ))}
        </select>
        <ChevronDown
          className="pointer-events-none absolute top-1/2 right-3 size-4 -translate-y-1/2 text-muted"
          aria-hidden
        />
      </div>
    </Field>
  )
}
