import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import { ThemeSelector } from '@/components/theme/ThemeSelector'
import { ThemeToggle } from '@/components/theme/ThemeToggle'
import { THEME_STORAGE_KEY } from '@/context/theme-context'
import { ThemeProvider } from '@/context/ThemeProvider'

function mockSystemTheme(dark: boolean) {
  vi.spyOn(window, 'matchMedia').mockImplementation(
    (query: string) =>
      ({
        matches: dark,
        media: query,
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
      }) as unknown as MediaQueryList,
  )
}

describe('theme', () => {
  it('follows the system preference until the user chooses', () => {
    mockSystemTheme(true)
    render(
      <ThemeProvider>
        <ThemeSelector />
      </ThemeProvider>,
    )

    expect(document.documentElement).toHaveClass('dark')
    expect(screen.getByRole('button', { name: 'System' })).toHaveAttribute('aria-pressed', 'true')
  })

  it('applies and remembers an explicit choice', async () => {
    mockSystemTheme(false)
    const user = userEvent.setup()
    render(
      <ThemeProvider>
        <ThemeSelector />
      </ThemeProvider>,
    )

    await user.click(screen.getByRole('button', { name: 'Dark' }))
    expect(document.documentElement).toHaveClass('dark')
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe('dark')

    await user.click(screen.getByRole('button', { name: 'Light' }))
    expect(document.documentElement).not.toHaveClass('dark')
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe('light')
  })

  it('switches between light and dark from the toggle', async () => {
    mockSystemTheme(false)
    const user = userEvent.setup()
    render(
      <ThemeProvider>
        <ThemeToggle />
      </ThemeProvider>,
    )

    await user.click(screen.getByRole('button', { name: 'Switch to dark theme' }))

    expect(document.documentElement).toHaveClass('dark')
    expect(screen.getByRole('button', { name: 'Switch to light theme' })).toBeInTheDocument()
  })
})
