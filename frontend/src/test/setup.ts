import '@testing-library/jest-dom/vitest'

import { cleanup, configure } from '@testing-library/react'
import { afterEach, beforeEach, vi } from 'vitest'

import { session } from '@/lib/session'
import { mockApi } from '@/test/mock-api'

// Lazy pages load their code on first render; under a full parallel run that can take
// longer than the default 1 s that findBy* queries wait.
configure({ asyncUtilTimeout: 3000 })

// No test reaches the network: unmocked API calls answer 404. Tests mock what they need.
beforeEach(() => {
  mockApi({})
})

afterEach(() => {
  cleanup()
  session.end()
  session.takeEndReason()
  localStorage.clear()
  sessionStorage.clear()
  document.documentElement.className = ''
  document.title = ''
})

// jsdom has no modal dialogs: emulate showModal()/close() and the "close" event.
if (!HTMLDialogElement.prototype.showModal) {
  HTMLDialogElement.prototype.showModal = function showModal(this: HTMLDialogElement) {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function close(this: HTMLDialogElement) {
    if (!this.open) return
    this.open = false
    this.dispatchEvent(new Event('close'))
  }
}

// React Router's <ScrollRestoration> calls window.scrollTo, which jsdom does not implement.
window.scrollTo = vi.fn() as unknown as typeof window.scrollTo
