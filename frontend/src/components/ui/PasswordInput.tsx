import { Eye, EyeOff, Lock } from 'lucide-react'
import { useState } from 'react'

import { Input, type InputProps } from '@/components/ui/Input'

type PasswordInputProps = Omit<InputProps, 'type' | 'trailing'>

/** Password field with a show/hide toggle. */
export function PasswordInput({ icon = Lock, ...props }: PasswordInputProps) {
  const [visible, setVisible] = useState(false)
  const ToggleIcon = visible ? EyeOff : Eye

  return (
    <Input
      {...props}
      icon={icon}
      type={visible ? 'text' : 'password'}
      trailing={
        <button
          type="button"
          onClick={() => setVisible((current) => !current)}
          aria-label={visible ? 'Hide password' : 'Show password'}
          aria-pressed={visible}
          className="grid size-8 place-items-center rounded-md text-muted transition-colors hover:bg-surface-muted hover:text-foreground"
        >
          <ToggleIcon className="size-4" aria-hidden />
        </button>
      }
    />
  )
}
