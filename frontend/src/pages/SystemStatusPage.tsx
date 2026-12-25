import { useQuery } from '@tanstack/react-query'
import {
  Bot,
  CircleCheck,
  CircleX,
  Database,
  Leaf,
  Monitor,
  Moon,
  RefreshCw,
  Server,
  Sun,
  type LucideIcon,
} from 'lucide-react'

import type { ThemePreference } from '@/context/theme-context'
import { useTheme } from '@/hooks/useTheme'
import { cn } from '@/lib/cn'
import { getHealth } from '@/services/health'

interface StatusRowProps {
  icon: LucideIcon
  label: string
  ok: boolean | undefined
  okText: string
  failText: string
}

function StatusRow({ icon: Icon, label, ok, okText, failText }: StatusRowProps) {
  const pending = ok === undefined
  return (
    <li className="flex items-center justify-between gap-4 py-3">
      <span className="flex items-center gap-3 text-sm font-medium">
        <Icon className="size-5 text-muted" aria-hidden />
        {label}
      </span>
      <span
        className={cn(
          'inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold',
          pending && 'bg-surface-muted text-muted',
          ok === true && 'bg-brand-50 text-brand-700 dark:bg-brand-950 dark:text-brand-300',
          ok === false && 'bg-red-50 text-red-700 dark:bg-red-950 dark:text-red-300',
        )}
      >
        {!pending && (ok ? <CircleCheck className="size-3.5" /> : <CircleX className="size-3.5" />)}
        {pending ? 'Checking…' : ok ? okText : failText}
      </span>
    </li>
  )
}

const THEME_OPTIONS: { value: ThemePreference; label: string; icon: LucideIcon }[] = [
  { value: 'light', label: 'Light', icon: Sun },
  { value: 'dark', label: 'Dark', icon: Moon },
  { value: 'system', label: 'System', icon: Monitor },
]

export default function SystemStatusPage() {
  const { theme, setTheme } = useTheme()
  const health = useQuery({
    queryKey: ['health'],
    queryFn: ({ signal }) => getHealth(signal),
  })

  // undefined = still checking; false when the API itself cannot be reached.
  const apiReachable = health.isPending ? undefined : health.isSuccess
  const dependencyFallback = apiReachable === false ? false : undefined
  const databaseOk = health.data ? health.data.database === 'ok' : dependencyFallback
  const aiConfigured = health.data ? health.data.ai_assistant === 'configured' : dependencyFallback

  return (
    <main className="mx-auto flex min-h-svh max-w-lg flex-col justify-center gap-6 px-4 py-12">
      <header className="flex items-center gap-3">
        <span className="grid size-11 place-items-center rounded-xl bg-brand-600 text-white shadow-card">
          <Leaf className="size-6" aria-hidden />
        </span>
        <div>
          <h1 className="text-xl font-bold tracking-tight">FitPlanner</h1>
          <p className="text-sm text-muted">Smart Fitness. Smarter Nutrition. Affordable Living.</p>
        </div>
      </header>

      <section className="rounded-card border border-border bg-surface p-5 shadow-card">
        <div className="mb-2 flex items-center justify-between">
          <h2 className="text-base font-semibold">System status</h2>
          <button
            type="button"
            onClick={() => void health.refetch()}
            disabled={health.isFetching}
            className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-sm font-medium text-brand-700 transition hover:bg-brand-50 disabled:opacity-60 dark:text-brand-300 dark:hover:bg-brand-950"
          >
            <RefreshCw className={cn('size-4', health.isFetching && 'animate-spin')} aria-hidden />
            Recheck
          </button>
        </div>

        <ul className="divide-y divide-border">
          <StatusRow
            icon={Server}
            label="API server"
            ok={apiReachable}
            okText="Online"
            failText="Unreachable"
          />
          <StatusRow
            icon={Database}
            label="PostgreSQL database"
            ok={databaseOk}
            okText="Connected"
            failText="Unavailable"
          />
          <StatusRow
            icon={Bot}
            label="AI assistant"
            ok={aiConfigured}
            okText="Configured"
            failText="Not configured"
          />
        </ul>

        {health.isError && (
          <p
            role="alert"
            className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-700 dark:bg-red-950 dark:text-red-300"
          >
            {health.error.message}
          </p>
        )}
        {health.data && (
          <p className="mt-3 text-xs text-muted">
            {health.data.app} API v{health.data.version} · {health.data.environment}
          </p>
        )}
      </section>

      <fieldset className="rounded-card border border-border bg-surface p-5 shadow-card">
        <legend className="sr-only">Theme</legend>
        <p className="mb-3 text-base font-semibold" aria-hidden>
          Theme
        </p>
        <div className="grid grid-cols-3 gap-2">
          {THEME_OPTIONS.map(({ value, label, icon: Icon }) => (
            <button
              key={value}
              type="button"
              aria-pressed={theme === value}
              onClick={() => setTheme(value)}
              className={cn(
                'flex items-center justify-center gap-2 rounded-lg border px-3 py-2 text-sm font-medium transition',
                theme === value
                  ? 'border-brand-500 bg-brand-50 text-brand-700 dark:bg-brand-950 dark:text-brand-300'
                  : 'border-border hover:bg-surface-muted',
              )}
            >
              <Icon className="size-4" aria-hidden />
              {label}
            </button>
          ))}
        </div>
      </fieldset>
    </main>
  )
}
