import { X } from 'lucide-react'
import { Link } from 'react-router'

import { Logo } from '@/components/layout/Logo'
import { SidebarContent } from '@/components/layout/SidebarContent'
import { Button } from '@/components/ui/Button'
import { Drawer } from '@/components/ui/Drawer'
import { cn } from '@/lib/cn'

export const SIDEBAR_ID = 'app-sidebar'
export const MOBILE_NAV_ID = 'mobile-nav'

/** Fixed sidebar on large screens; expanded (16rem) or collapsed to an icon rail (4.5rem). */
export function Sidebar({ collapsed }: { collapsed: boolean }) {
  return (
    <aside
      id={SIDEBAR_ID}
      aria-label="Sidebar"
      className={cn(
        'fixed inset-y-0 left-0 z-40 hidden flex-col border-r border-border bg-surface transition-[width] duration-200 lg:flex',
        collapsed ? 'w-[4.5rem]' : 'w-64',
      )}
    >
      <div
        className={cn(
          'flex h-16 shrink-0 items-center border-b border-border',
          collapsed ? 'justify-center' : 'px-5',
        )}
      >
        <Link to="/dashboard" aria-label="FitPlanner dashboard" className="rounded-xl">
          <Logo compact={collapsed} />
        </Link>
      </div>
      <SidebarContent collapsed={collapsed} />
    </aside>
  )
}

/** The same navigation in a slide-in drawer for phones and tablets. */
export function MobileNav({ open, onClose }: { open: boolean; onClose: () => void }) {
  return (
    <Drawer id={MOBILE_NAV_ID} open={open} onClose={onClose} label="Navigation">
      <div className="flex h-full flex-col">
        <div className="flex h-16 shrink-0 items-center justify-between border-b border-border px-5">
          <Link
            to="/dashboard"
            onClick={onClose}
            aria-label="FitPlanner dashboard"
            className="rounded-xl"
          >
            <Logo />
          </Link>
          <Button
            variant="ghost"
            size="icon-sm"
            icon={X}
            aria-label="Close navigation"
            onClick={onClose}
          />
        </div>
        <SidebarContent onNavigate={onClose} />
      </div>
    </Drawer>
  )
}
