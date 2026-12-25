import { Moon, Sun } from 'lucide-react'

import { Button } from '@/components/ui/Button'
import { useTheme } from '@/hooks/useTheme'

/** One-click switch between light and dark (Settings also offers "System"). */
export function ThemeToggle({ className }: { className?: string }) {
  const { resolvedTheme, setTheme } = useTheme()
  const next = resolvedTheme === 'dark' ? 'light' : 'dark'
  const label = `Switch to ${next} theme`

  return (
    <Button
      variant="ghost"
      size="icon"
      icon={resolvedTheme === 'dark' ? Sun : Moon}
      aria-label={label}
      title={label}
      onClick={() => setTheme(next)}
      className={className}
    />
  )
}
