import { useEffect, useRef, useState } from 'react'
import { Outlet, ScrollRestoration, useLocation } from 'react-router'

import { GuestBanner } from '@/components/auth/GuestBanner'
import { MobileNav, Sidebar } from '@/components/layout/Sidebar'
import { TopBar } from '@/components/layout/TopBar'
import { cn } from '@/lib/cn'

export const SIDEBAR_STORAGE_KEY = 'fitplanner.sidebar-collapsed'

function readCollapsed(): boolean {
  try {
    return localStorage.getItem(SIDEBAR_STORAGE_KEY) === 'true'
  } catch {
    return false
  }
}

/** Signed-in shell: sidebar (drawer on small screens), top bar and the page. */
export default function AppLayout() {
  const [collapsed, setCollapsed] = useState(readCollapsed)
  const [menuOpen, setMenuOpen] = useState(false)
  const { pathname } = useLocation()
  const previousPath = useRef(pathname)

  // After client-side navigation, move focus to the new page's heading so screen readers
  // announce it and keyboard users continue from the top of the content.
  useEffect(() => {
    if (previousPath.current === pathname) return
    previousPath.current = pathname
    document.querySelector<HTMLElement>('#main h1')?.focus({ preventScroll: true })
  }, [pathname])

  const toggleSidebar = () => {
    const next = !collapsed
    setCollapsed(next)
    try {
      localStorage.setItem(SIDEBAR_STORAGE_KEY, String(next))
    } catch {
      // Storage unavailable: the choice lasts for this visit.
    }
  }

  return (
    <div className="min-h-svh">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-lg focus:bg-surface focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:shadow-elevated"
      >
        Skip to main content
      </a>
      <Sidebar collapsed={collapsed} />
      <MobileNav open={menuOpen} onClose={() => setMenuOpen(false)} />

      <div
        className={cn(
          'flex min-h-svh flex-col transition-[padding] duration-200',
          collapsed ? 'lg:pl-[4.5rem]' : 'lg:pl-64',
        )}
      >
        <TopBar
          sidebarCollapsed={collapsed}
          onToggleSidebar={toggleSidebar}
          menuOpen={menuOpen}
          onOpenMenu={() => setMenuOpen(true)}
        />
        <main
          id="main"
          tabIndex={-1}
          className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 focus:outline-none sm:px-6 lg:px-8 lg:py-8"
        >
          <GuestBanner />
          <Outlet />
        </main>
        <footer className="mx-auto w-full max-w-7xl px-4 pb-6 text-xs text-muted sm:px-6 lg:px-8">
          FitPlanner gives educational guidance, not medical advice. Food prices are editable
          estimates, not live market prices.
        </footer>
      </div>
      <ScrollRestoration />
    </div>
  )
}
