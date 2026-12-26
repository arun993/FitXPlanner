export const DEFAULT_SIGNED_IN_PATH = '/dashboard'

const AUTH_PAGES = new Set(['/login', '/register'])

/**
 * Where to send the user after sign-in, from the `?next=` parameter.
 * Only same-origin paths are accepted, so a crafted link such as
 * /login?next=//evil.example cannot redirect off the site (open redirect).
 */
export function safeRedirectPath(
  next: string | null | undefined,
  fallback: string = DEFAULT_SIGNED_IN_PATH,
): string {
  if (!next || !next.startsWith('/')) return fallback
  let url: URL
  try {
    url = new URL(next, window.location.origin)
  } catch {
    return fallback
  }
  if (url.origin !== window.location.origin || AUTH_PAGES.has(url.pathname)) return fallback
  return `${url.pathname}${url.search}${url.hash}`
}

/** "/login?next=/diet%3Fday%3D2" for the page the user was trying to open. */
export function loginPathFor(location: { pathname: string; search: string; hash: string }): string {
  const target = `${location.pathname}${location.search}${location.hash}`
  if (target === '/' || target === DEFAULT_SIGNED_IN_PATH) return '/login'
  return `/login?next=${encodeURIComponent(target)}`
}
