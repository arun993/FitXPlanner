import type { ReactNode } from 'react'

import { useNativeDialog } from '@/components/ui/dialog'

interface DrawerProps {
  open: boolean
  onClose: () => void
  /** Accessible name of the drawer, e.g. "Navigation". */
  label: string
  id?: string
  children: ReactNode
}

/** Full-height panel that slides in from the left (mobile navigation). */
export function Drawer({ open, onClose, label, id, children }: DrawerProps) {
  const dialog = useNativeDialog(open, onClose)

  return (
    <dialog
      {...dialog}
      id={id}
      aria-label={label}
      className="m-0 h-dvh max-h-none w-80 max-w-[85vw] border-r border-border bg-surface p-0 text-foreground shadow-elevated open:animate-drawer-in"
    >
      {open && children}
    </dialog>
  )
}
