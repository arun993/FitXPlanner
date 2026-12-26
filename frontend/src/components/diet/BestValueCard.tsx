import { useQuery } from '@tanstack/react-query'
import { IndianRupee } from 'lucide-react'
import { Link } from 'react-router'

import { Alert } from '@/components/ui/Alert'
import { Badge } from '@/components/ui/Badge'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { Skeleton } from '@/components/ui/Skeleton'
import { Tabs } from '@/components/ui/Tabs'
import { formatNumber, formatRupees } from '@/lib/format'
import { BEST_VALUE_QUERY_KEY } from '@/lib/queryKeys'
import { getBestValue } from '@/services/foods'
import type { ValueMetric } from '@/types/api'

const UNIT: Record<ValueMetric, string> = { protein: 'g protein', kcal: 'kcal' }

function ValueList({ metric }: { metric: ValueMetric }) {
  const page = useQuery({
    queryKey: [...BEST_VALUE_QUERY_KEY, metric],
    queryFn: ({ signal }) => getBestValue(metric, 8, signal),
  })
  if (page.isPending) return <Skeleton className="h-48 w-full" />
  if (page.isError) return <Alert tone="danger">{page.error.message}</Alert>
  return (
    <>
      <ol className="divide-y divide-border text-sm" aria-label={`Most ${UNIT[metric]} per rupee`}>
        {page.data.items.map((item, index) => (
          <li key={item.food.id} className="flex items-baseline gap-3 py-2">
            <span className="w-4 shrink-0 text-xs text-muted tabular-nums">{index + 1}</span>
            <span className="min-w-0 flex-1">
              <span className="font-medium">{item.food.name}</span>
              {item.is_your_price && (
                <Badge tone="brand" className="ml-2">
                  Your price
                </Badge>
              )}
              <span className="block text-xs text-muted">
                {formatRupees(item.cost_per_100g_inr)} per 100 g
              </span>
            </span>
            <span className="shrink-0 text-right tabular-nums">
              {formatNumber(item.per_rupee * 10, metric === 'kcal' ? 0 : 1)} {UNIT[metric]}
              <span className="block text-xs text-muted">per ₹10</span>
            </span>
          </li>
        ))}
      </ol>
      <p className="mt-3 text-xs text-muted">{page.data.note}</p>
    </>
  )
}

/** The foods the user can eat that give the most protein, or energy, for their money. */
export function BestValueCard() {
  return (
    <Card>
      <CardHeader
        title={
          <span className="inline-flex items-center gap-2">
            <IndianRupee className="size-4 text-muted" aria-hidden />
            Best value for your money
          </span>
        }
        description="Foods that fit your diet and allergies, ranked by what ₹10 buys."
      />
      <CardContent className="pt-3">
        <Tabs
          label="Rank by"
          items={[
            { id: 'protein', label: 'Protein', content: <ValueList metric="protein" /> },
            { id: 'kcal', label: 'Energy', content: <ValueList metric="kcal" /> },
          ]}
        />
        <p className="mt-3 text-sm">
          <Link
            to="/calculator/prices"
            className="font-medium text-brand-700 hover:underline dark:text-brand-300"
          >
            Set the prices you pay
          </Link>
        </p>
      </CardContent>
    </Card>
  )
}
