import { CircleAlert, CircleCheck, Info, X, type LucideIcon } from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'

import {
  ToastContext,
  type ToastApi,
  type ToastOptions,
  type ToastTone,
} from '@/context/toast-context'
import { cn } from '@/lib/cn'

interface ToastItem {
  id: number
  tone: ToastTone
  title: string
  description?: string
}

const DEFAULT_DURATION_MS: Record<ToastTone, number> = { success: 4000, info: 5000, error: 8000 }
const MAX_VISIBLE = 3

const TONE_STYLES: Record<ToastTone, { icon: LucideIcon; iconClass: string }> = {
  success: { icon: CircleCheck, iconClass: 'text-brand-600 dark:text-brand-400' },
  info: { icon: Info, iconClass: 'text-sky-600 dark:text-sky-400' },
  error: { icon: CircleAlert, iconClass: 'text-red-600 dark:text-red-400' },
}

/** Short-lived notifications, announced politely to screen readers. */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([])
  const timers = useRef(new Map<number, ReturnType<typeof setTimeout>>())
  const nextId = useRef(1)

  const dismiss = useCallback((id: number) => {
    const timer = timers.current.get(id)
    if (timer) clearTimeout(timer)
    timers.current.delete(id)
    setToasts((current) => current.filter((toast) => toast.id !== id))
  }, [])

  const show = useCallback(
    (tone: ToastTone, title: string, options: ToastOptions = {}) => {
      const id = nextId.current++
      setToasts((current) =>
        [...current, { id, tone, title, description: options.description }].slice(-MAX_VISIBLE),
      )
      const duration = options.duration ?? DEFAULT_DURATION_MS[tone]
      if (duration > 0)
        timers.current.set(
          id,
          setTimeout(() => dismiss(id), duration),
        )
      return id
    },
    [dismiss],
  )

  useEffect(() => {
    const pending = timers.current
    return () => {
      pending.forEach((timer) => clearTimeout(timer))
      pending.clear()
    }
  }, [])

  const api = useMemo<ToastApi>(
    () => ({
      show,
      dismiss,
      success: (title, options) => show('success', title, options),
      error: (title, options) => show('error', title, options),
      info: (title, options) => show('info', title, options),
    }),
    [show, dismiss],
  )

  return (
    <ToastContext value={api}>
      {children}
      <section
        aria-label="Notifications"
        className="pointer-events-none fixed inset-x-0 bottom-0 z-50 flex justify-center p-4 sm:justify-end sm:p-6"
      >
        <ol aria-live="polite" className="flex w-full max-w-sm flex-col gap-2">
          {toasts.map(({ id, tone, title, description }) => {
            const { icon: Icon, iconClass } = TONE_STYLES[tone]
            return (
              <li
                key={id}
                className="pointer-events-auto flex animate-toast-in items-start gap-3 rounded-xl border border-border bg-surface p-4 shadow-elevated"
              >
                <Icon className={cn('mt-0.5 size-5 shrink-0', iconClass)} aria-hidden />
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-semibold">{title}</p>
                  {description && <p className="mt-0.5 text-sm text-muted">{description}</p>}
                </div>
                <button
                  type="button"
                  onClick={() => dismiss(id)}
                  aria-label="Dismiss notification"
                  className="-m-1 grid size-7 shrink-0 place-items-center rounded-md text-muted transition-colors hover:bg-surface-muted hover:text-foreground"
                >
                  <X className="size-4" aria-hidden />
                </button>
              </li>
            )
          })}
        </ol>
      </section>
    </ToastContext>
  )
}
