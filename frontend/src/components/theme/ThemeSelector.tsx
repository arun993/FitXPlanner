import { Monitor, Moon, Sun, type LucideIcon } from 'lucide-react'

import type { ThemePreference } from '@/context/theme-context'
import { useTheme } from '@/hooks/useTheme'
import { cn } from '@/lib/cn'

const OPTIONS: { value: ThemePreference; label: string; icon: LucideIcon }[] = [
  { value: 'light', label: 'Light', icon: Sun },
  { value: 'dark', label: 'Dark', icon: Moon },
  { value: 'system', label: 'System', icon: Monitor },
]

/** Light, dark or follow the operating system. The choice is saved on this device. */
export function ThemeSelector({ className }: { className?: string }) {
  const { theme, setTheme } = useTheme()

  return (
    <div role="group" aria-label="Theme" className={cn('grid grid-cols-3 gap-2', className)}>
      {OPTIONS.map(({ value, label, icon: Icon }) => (
        <button
          key={value}
          type="button"
          aria-pressed={theme === value}
          onClick={() => setTheme(value)}
          className={cn(
            'flex items-center justify-center gap-2 rounded-lg border px-3 py-2 text-sm font-medium transition-colors',
            theme === value
              ? 'border-brand-600 bg-brand-50 text-brand-800 dark:border-brand-400 dark:bg-brand-950 dark:text-brand-200'
              : 'border-border text-foreground hover:bg-surface-muted',
          )}
        >
          <Icon className="size-4" aria-hidden />
          {label}
        </button>
      ))}
    </div>
  )
}
