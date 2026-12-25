import { ShieldCheck, Target, Wallet, type LucideIcon } from 'lucide-react'
import { Link, Outlet } from 'react-router'

import { Logo } from '@/components/layout/Logo'
import { ThemeToggle } from '@/components/theme/ThemeToggle'

const HIGHLIGHTS: { icon: LucideIcon; title: string; text: string }[] = [
  {
    icon: Target,
    title: 'Targets from established equations',
    text: 'Calories and macros from Mifflin-St Jeor, adjusted gently for your goal.',
  },
  {
    icon: Wallet,
    title: 'Meals that fit your budget',
    text: 'Affordable Indian foods, priced in ₹ with estimates you can edit.',
  },
  {
    icon: ShieldCheck,
    title: 'Nutrition you can check',
    text: 'Values come from published food composition tables, never from AI.',
  },
]

/** Sign-in and registration: brand panel on wide screens, form column everywhere. */
export default function AuthLayout() {
  return (
    <div className="grid min-h-svh lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
      <aside className="relative hidden overflow-hidden bg-linear-to-br from-brand-700 via-brand-800 to-brand-950 p-12 text-white lg:flex lg:flex-col lg:justify-between">
        <div
          aria-hidden
          className="pointer-events-none absolute -top-24 -right-24 size-80 rounded-full bg-brand-400/20 blur-3xl"
        />
        <div
          aria-hidden
          className="pointer-events-none absolute -bottom-32 -left-20 size-96 rounded-full bg-brand-300/10 blur-3xl"
        />

        <Logo inverted className="relative" />

        <div className="relative max-w-md">
          <p className="text-3xl leading-tight font-semibold tracking-tight">
            Smart Fitness. Smarter Nutrition. Affordable Living.
          </p>
          <p className="mt-4 text-brand-100">
            Personal calorie targets, Indian meal plans that fit your daily budget, and progress you
            can see.
          </p>
          <ul className="mt-10 space-y-6">
            {HIGHLIGHTS.map(({ icon: Icon, title, text }) => (
              <li key={title} className="flex gap-4">
                <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-white/10 ring-1 ring-white/20">
                  <Icon className="size-5" aria-hidden />
                </span>
                <div>
                  <p className="font-semibold">{title}</p>
                  <p className="mt-0.5 text-sm text-brand-100">{text}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>

        <p className="relative text-xs text-brand-200">Educational guidance, not medical advice.</p>
      </aside>

      <div className="flex min-h-svh flex-col px-4 py-6 sm:px-6 lg:px-12">
        <div className="flex items-center justify-between lg:justify-end">
          <Logo className="lg:hidden" />
          <ThemeToggle />
        </div>
        <main className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center py-10">
          <Outlet />
        </main>
        <footer className="text-center text-xs text-muted">
          <Link to="/status" className="hover:text-foreground hover:underline">
            System status
          </Link>
        </footer>
      </div>
    </div>
  )
}
