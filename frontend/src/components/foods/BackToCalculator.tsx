import { ArrowLeft } from 'lucide-react'
import { Link } from 'react-router'

/** Link back to the calculator from the custom food and recipe pages. */
export function BackToCalculator() {
  return (
    <Link
      to="/calculator"
      className="mb-4 inline-flex items-center gap-1.5 text-sm font-medium text-muted hover:text-foreground"
    >
      <ArrowLeft className="size-4" aria-hidden />
      Calorie Calculator
    </Link>
  )
}
