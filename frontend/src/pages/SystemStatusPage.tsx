import { useQuery } from '@tanstack/react-query'
import {
  Bot,
  CircleCheck,
  CircleX,
  Database,
  RefreshCw,
  Server,
  type LucideIcon,
} from 'lucide-react'
import { Link } from 'react-router'

import { Logo } from '@/components/layout/Logo'
import { ThemeSelector } from '@/components/theme/ThemeSelector'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { useDocumentTitle } from '@/hooks/useDocumentTitle'
import { getHealth } from '@/services/health'

interface StatusRowProps {
  icon: LucideIcon
  label: string
  ok: boolean | undefined
  okText: string
  failText: string
}

function StatusRow({ icon: Icon, label, ok, okText, failText }: StatusRowProps) {
  return (
    <li className="flex items-center justify-between gap-4 py-3">
      <span className="flex items-center gap-3 text-sm font-medium">
        <Icon className="size-5 text-muted" aria-hidden />
        {label}
      </span>
      {ok === undefined ? (
        <Badge>Checking…</Badge>
      ) : ok ? (
        <Badge tone="brand" icon={CircleCheck}>
          {okText}
        </Badge>
      ) : (
        <Badge tone="danger" icon={CircleX}>
          {failText}
        </Badge>
      )}
    </li>
  )
}

/** Public page: is the API up, is the database reachable, is the AI assistant configured? */
export default function SystemStatusPage() {
  useDocumentTitle('System status')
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
      <header>
        <Logo />
        <p className="mt-2 text-sm text-muted">
          Smart Fitness. Smarter Nutrition. Affordable Living.
        </p>
      </header>

      <Card>
        <CardHeader
          title="System status"
          action={
            <Button
              variant="ghost"
              size="sm"
              icon={RefreshCw}
              loading={health.isFetching}
              onClick={() => void health.refetch()}
            >
              Recheck
            </Button>
          }
        />
        <CardContent className="pt-2">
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
        </CardContent>
      </Card>

      <Card>
        <CardHeader title="Theme" />
        <CardContent>
          <ThemeSelector />
        </CardContent>
      </Card>

      <p className="text-center text-sm">
        <Link to="/" className="font-semibold text-brand-700 hover:underline dark:text-brand-400">
          Open FitPlanner
        </Link>
      </p>
    </main>
  )
}
