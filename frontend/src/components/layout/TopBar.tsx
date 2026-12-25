import { Menu, PanelLeftClose, PanelLeftOpen } from 'lucide-react'
import { Link } from 'react-router'

import { Logo } from '@/components/layout/Logo'
import { MOBILE_NAV_ID, SIDEBAR_ID } from '@/components/layout/Sidebar'
import { ThemeToggle } from '@/components/theme/ThemeToggle'
import { Button } from '@/components/ui/Button'

interface TopBarProps {
  sidebarCollapsed: boolean
  onToggleSidebar: () => void
  menuOpen: boolean
  onOpenMenu: () => void
}

export function TopBar({ sidebarCollapsed, onToggleSidebar, menuOpen, onOpenMenu }: TopBarProps) {
  return (
    <header className="sticky top-0 z-30 flex h-16 shrink-0 items-center gap-2 border-b border-border bg-background/85 px-4 backdrop-blur-md sm:px-6 lg:px-8">
      <Button
        variant="ghost"
        size="icon"
        icon={Menu}
        className="-ml-2 lg:hidden"
        aria-label="Open navigation"
        aria-haspopup="dialog"
        aria-expanded={menuOpen}
        aria-controls={MOBILE_NAV_ID}
        onClick={onOpenMenu}
      />
      <Button
        variant="ghost"
        size="icon"
        icon={sidebarCollapsed ? PanelLeftOpen : PanelLeftClose}
        className="-ml-2 hidden lg:inline-flex"
        aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        title={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        aria-expanded={!sidebarCollapsed}
        aria-controls={SIDEBAR_ID}
        onClick={onToggleSidebar}
      />
      <Link to="/dashboard" aria-label="FitPlanner dashboard" className="rounded-xl lg:hidden">
        <Logo />
      </Link>
      <div className="ml-auto flex items-center gap-1">
        <ThemeToggle />
      </div>
    </header>
  )
}
