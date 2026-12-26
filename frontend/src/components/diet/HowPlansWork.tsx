import { Info } from 'lucide-react'
import { Link } from 'react-router'

import { Card, CardContent, CardHeader } from '@/components/ui/Card'

const linkClass = 'font-medium text-brand-700 hover:underline dark:text-brand-300'

/** How a plan is made, in plain words (docs/ARCHITECTURE.md §6.3). */
export function HowPlansWork() {
  return (
    <Card>
      <CardHeader
        title={
          <span className="inline-flex items-center gap-2">
            <Info className="size-4 text-muted" aria-hidden />
            How your plan is made
          </span>
        }
      />
      <CardContent className="pt-3">
        <ul className="list-disc space-y-2 pl-5 text-sm text-muted">
          <li>
            The calorie and protein targets come from your{' '}
            <Link to="/dashboard/body-analysis" className={linkClass}>
              body analysis
            </Link>
            .
          </li>
          <li>
            Each meal is a familiar Indian meal, filled with foods that fit your diet type,
            allergies and dislikes. Foods you like are used first.
          </li>
          <li>
            Portions are sized together to meet your calories first, then protein, within your daily
            budget, and rounded to practical amounts: whole rotis and eggs, 25 g steps of rice and
            dal.
          </li>
          <li>
            Every number is the food&rsquo;s published composition per 100 g (IFCT 2017 or USDA
            SR28) multiplied by the grams. Costs are estimates from editable typical prices.
          </li>
          <li>
            To change the budget, diet type or liked foods, edit{' '}
            <Link to="/profile" className={linkClass}>
              My Profile
            </Link>{' '}
            and generate a new plan.
          </li>
        </ul>
      </CardContent>
    </Card>
  )
}
