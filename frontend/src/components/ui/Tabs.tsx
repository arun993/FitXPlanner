import type { LucideIcon } from 'lucide-react'
import { useId, useRef, useState, type KeyboardEvent, type ReactNode } from 'react'

import { cn } from '@/lib/cn'

export interface TabItem {
  id: string
  label: ReactNode
  icon?: LucideIcon
  content: ReactNode
  disabled?: boolean
}

interface TabsProps {
  items: TabItem[]
  /** Accessible name of the tab list. */
  label: string
  /** Controlled selection; omit to let the component manage it. */
  value?: string
  defaultValue?: string
  onValueChange?: (id: string) => void
  className?: string
}

/**
 * WAI-ARIA tabs: arrow keys, Home and End move between tabs (selection follows focus),
 * and only the selected tab is in the Tab order.
 */
export function Tabs({ items, label, value, defaultValue, onValueChange, className }: TabsProps) {
  const baseId = useId()
  const [uncontrolled, setUncontrolled] = useState(defaultValue ?? items[0]?.id)
  const selected = value ?? uncontrolled
  const tabRefs = useRef(new Map<string, HTMLButtonElement>())

  const select = (id: string) => {
    if (value === undefined) setUncontrolled(id)
    onValueChange?.(id)
  }

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const enabled = items.filter((item) => !item.disabled)
    const index = enabled.findIndex((item) => item.id === selected)
    const last = enabled.length - 1
    const nextIndex = {
      ArrowRight: index >= last ? 0 : index + 1,
      ArrowLeft: index <= 0 ? last : index - 1,
      Home: 0,
      End: last,
    }[event.key]
    if (nextIndex === undefined || enabled.length === 0) return
    event.preventDefault()
    const next = enabled[nextIndex]
    select(next.id)
    tabRefs.current.get(next.id)?.focus()
  }

  return (
    <div className={className}>
      <div
        role="tablist"
        aria-label={label}
        onKeyDown={onKeyDown}
        className="inline-flex max-w-full gap-1 overflow-x-auto rounded-xl bg-surface-muted p-1"
      >
        {items.map(({ id, label: tabLabel, icon: Icon, disabled }) => {
          const isSelected = id === selected
          return (
            <button
              key={id}
              ref={(element) => {
                if (element) tabRefs.current.set(id, element)
                else tabRefs.current.delete(id)
              }}
              id={`${baseId}-tab-${id}`}
              type="button"
              role="tab"
              aria-selected={isSelected}
              aria-controls={`${baseId}-panel-${id}`}
              tabIndex={isSelected ? 0 : -1}
              disabled={disabled}
              onClick={() => select(id)}
              className={cn(
                'inline-flex items-center gap-2 rounded-lg px-3 py-1.5 text-sm font-medium whitespace-nowrap transition-colors disabled:opacity-50',
                isSelected
                  ? 'bg-surface text-foreground shadow-sm'
                  : 'text-muted hover:text-foreground',
              )}
            >
              {Icon && <Icon className="size-4" aria-hidden />}
              {tabLabel}
            </button>
          )
        })}
      </div>
      {items.map(({ id, content }) => (
        <div
          key={id}
          id={`${baseId}-panel-${id}`}
          role="tabpanel"
          aria-labelledby={`${baseId}-tab-${id}`}
          hidden={id !== selected}
          tabIndex={0}
          className="mt-4 rounded-lg"
        >
          {id === selected && content}
        </div>
      ))}
    </div>
  )
}
