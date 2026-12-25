/**
 * The signed-in session: the API access token, held in memory and in localStorage so a
 * page reload keeps the user signed in. Other tabs follow sign-in and sign-out through the
 * `storage` event. React reads it with useSyncExternalStore (see AuthProvider).
 */

const STORAGE_KEY = 'fitplanner.session'

export type SessionEndReason = 'signed_out' | 'expired'

type Listener = () => void

const listeners = new Set<Listener>()
let token: string | null = readStoredToken()
let lastEndReason: SessionEndReason | null = null

function readStoredToken(): string | null {
  try {
    return localStorage.getItem(STORAGE_KEY)
  } catch {
    return null // storage unavailable (private mode): sessions last until reload
  }
}

function emit(): void {
  listeners.forEach((listener) => listener())
}

export const session = {
  getToken: (): string | null => token,

  start(accessToken: string): void {
    token = accessToken
    lastEndReason = null
    try {
      localStorage.setItem(STORAGE_KEY, accessToken)
    } catch {
      // Storage unavailable: the session still works for this page load.
    }
    emit()
  },

  end(reason: SessionEndReason = 'signed_out'): void {
    if (token === null) return
    token = null
    lastEndReason = reason
    try {
      localStorage.removeItem(STORAGE_KEY)
    } catch {
      // Nothing stored.
    }
    emit()
  },

  /** Why the last session ended. Reading it clears it, so a notice is shown only once. */
  takeEndReason(): SessionEndReason | null {
    const reason = lastEndReason
    lastEndReason = null
    return reason
  },

  subscribe(listener: Listener): () => void {
    listeners.add(listener)
    return () => {
      listeners.delete(listener)
    }
  },
}

if (typeof window !== 'undefined') {
  window.addEventListener('storage', (event) => {
    // key is null when another tab cleared all storage.
    if (event.key !== STORAGE_KEY && event.key !== null) return
    const stored = readStoredToken()
    if (stored === token) return
    token = stored
    lastEndReason = stored === null ? 'signed_out' : null
    emit()
  })
}
