import { createContext } from 'react'

export type ToastTone = 'success' | 'error' | 'info'

export interface ToastOptions {
  description?: string
  /** Milliseconds before the toast closes itself; 0 keeps it until dismissed. */
  duration?: number
}

export interface ToastApi {
  show: (tone: ToastTone, title: string, options?: ToastOptions) => number
  success: (title: string, options?: ToastOptions) => number
  error: (title: string, options?: ToastOptions) => number
  info: (title: string, options?: ToastOptions) => number
  dismiss: (id: number) => void
}

export const ToastContext = createContext<ToastApi | null>(null)
