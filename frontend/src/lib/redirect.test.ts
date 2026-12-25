import { describe, expect, it } from 'vitest'

import { loginPathFor, safeRedirectPath } from '@/lib/redirect'

describe('safeRedirectPath', () => {
  it.each([
    ['/diet', '/diet'],
    ['/diary?date=2026-12-25#lunch', '/diary?date=2026-12-25#lunch'],
  ])('keeps the same-origin path %s', (next, expected) => {
    expect(safeRedirectPath(next)).toBe(expected)
  })

  it.each([
    null,
    undefined,
    '',
    'diet',
    '//evil.example',
    '/\\evil.example',
    'https://evil.example/diet',
    'javascript:alert(1)',
    '/login',
    '/register?next=/diet',
  ])('falls back to the dashboard for %s', (next) => {
    expect(safeRedirectPath(next)).toBe('/dashboard')
  })
})

describe('loginPathFor', () => {
  it('remembers the page the visitor asked for', () => {
    expect(loginPathFor({ pathname: '/diet', search: '?day=2', hash: '' })).toBe(
      '/login?next=%2Fdiet%3Fday%3D2',
    )
  })

  it('leaves out next for the default page', () => {
    expect(loginPathFor({ pathname: '/', search: '', hash: '' })).toBe('/login')
  })
})
