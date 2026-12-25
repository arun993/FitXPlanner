import { LogOut } from 'lucide-react'
import { NavLink } from 'react-router'

import { Button } from '@/components/ui/Button'
import { getSection, SECTIONS, type Section } from '@/config/sections'
import { useAuth } from '@/hooks/useAuth'
import { cn } from '@/lib/cn'
import { initials } from '@/lib/format'

const MAIN_SECTIONS = SECTIONS.filter((section) => section.id !== 'settings')
const SETTINGS = getSection('settings')

interface SidebarContentProps {
  /** Icon-only rail (desktop). Labels stay available to screen readers. */
  collapsed?: boolean
  /** Called after a link is chosen, e.g. to close the mobile drawer. */
  onNavigate?: () => void
}

function NavItem({ section, collapsed, onNavigate }: { section: Section } & SidebarContentProps) {
  const Icon = section.icon
  return (
    <li>
      <NavLink
        to={section.path}
        onClick={onNavigate}
        title={collapsed ? section.label : undefined}
        className={({ isActive }) =>
          cn(
            'group flex h-10 items-center gap-3 rounded-lg px-3 text-sm font-medium transition-colors',
            collapsed && 'justify-center px-0',
            isActive
              ? 'bg-brand-50 text-brand-800 dark:bg-brand-950/70 dark:text-brand-200'
              : 'text-muted hover:bg-surface-muted hover:text-foreground',
          )
        }
      >
        {({ isActive }) => (
          <>
            <Icon
              className={cn(
                'size-5 shrink-0 transition-colors',
                isActive ? 'text-brand-700 dark:text-brand-400' : 'group-hover:text-foreground',
              )}
              aria-hidden
            />
            <span className={cn('truncate', collapsed && 'sr-only')}>{section.label}</span>
          </>
        )}
      </NavLink>
    </li>
  )
}

function UserCard({ collapsed }: { collapsed?: boolean }) {
  const { user, signOut } = useAuth()
  if (!user) return null

  return (
    <div
      className={cn('flex items-center gap-3 rounded-xl p-2', collapsed && 'flex-col gap-2 px-0')}
    >
      <span
        aria-hidden
        title={collapsed ? user.full_name : undefined}
        className="grid size-9 shrink-0 place-items-center rounded-full bg-brand-100 text-sm font-semibold text-brand-800 dark:bg-brand-900 dark:text-brand-100"
      >
        {initials(user.full_name)}
      </span>
      {collapsed ? (
        <span className="sr-only">Signed in as {user.full_name}</span>
      ) : (
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-semibold">{user.full_name}</p>
          <p className="truncate text-xs text-muted">{user.email}</p>
        </div>
      )}
      <Button
        variant="ghost"
        size="icon-sm"
        icon={LogOut}
        aria-label="Sign out"
        title="Sign out"
        onClick={signOut}
      />
    </div>
  )
}

/** Navigation and account area shared by the desktop sidebar and the mobile drawer. */
export function SidebarContent({ collapsed = false, onNavigate }: SidebarContentProps) {
  return (
    <>
      <nav aria-label="Main" className="flex-1 overflow-y-auto px-3 py-4">
        <ul className="space-y-1">
          {MAIN_SECTIONS.map((section) => (
            <NavItem
              key={section.id}
              section={section}
              collapsed={collapsed}
              onNavigate={onNavigate}
            />
          ))}
        </ul>
      </nav>
      <div className="space-y-2 border-t border-border px-3 py-3">
        <ul>
          <NavItem section={SETTINGS} collapsed={collapsed} onNavigate={onNavigate} />
        </ul>
        <UserCard collapsed={collapsed} />
      </div>
    </>
  )
}
