import { screen, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { SIDEBAR_STORAGE_KEY } from '@/layouts/AppLayout'
import { fakeAuth, renderApp } from '@/test/utils'

const SECTION_ORDER = [
  'Dashboard',
  'My Profile',
  'Diet Planner',
  'Calorie Calculator',
  'Food Diary',
  'Workout Planner',
  'Progress Tracker',
  'Grocery Planner',
  'AI Fitness Assistant',
]

const sidebar = () => within(screen.getByRole('complementary', { name: 'Sidebar' }))

describe('app shell', () => {
  it('lists the ten sections in order and marks the current page', async () => {
    renderApp('/diet', { auth: fakeAuth() })
    await screen.findByRole('heading', { level: 1, name: 'Diet Planner' })

    const mainNav = within(sidebar().getByRole('navigation', { name: 'Main' }))
    expect(mainNav.getAllByRole('link').map((link) => link.textContent)).toEqual(SECTION_ORDER)
    expect(sidebar().getByRole('link', { name: 'Settings' })).toHaveAttribute('href', '/settings')
    expect(mainNav.getByRole('link', { name: 'Diet Planner' })).toHaveAttribute(
      'aria-current',
      'page',
    )
    expect(mainNav.getByRole('link', { name: 'Dashboard' })).not.toHaveAttribute('aria-current')
  })

  it('shows who is signed in', async () => {
    renderApp('/dashboard', { auth: fakeAuth() })
    await screen.findByRole('heading', { level: 1 })

    expect(sidebar().getByText('Asha Rao')).toBeInTheDocument()
    expect(sidebar().getByText('asha@example.com')).toBeInTheDocument()
  })

  it('collapses the sidebar to icons and remembers the choice', async () => {
    const { user } = renderApp('/dashboard', { auth: fakeAuth() })
    await screen.findByRole('heading', { level: 1 })

    await user.click(screen.getByRole('button', { name: 'Collapse sidebar' }))

    expect(screen.getByRole('button', { name: 'Expand sidebar' })).toHaveAttribute(
      'aria-expanded',
      'false',
    )
    expect(localStorage.getItem(SIDEBAR_STORAGE_KEY)).toBe('true')
    // Labels are visually hidden but still name the links.
    expect(sidebar().getByRole('link', { name: 'Food Diary' })).toBeInTheDocument()
  })

  it('starts collapsed when the user collapsed it last time', async () => {
    localStorage.setItem(SIDEBAR_STORAGE_KEY, 'true')
    renderApp('/dashboard', { auth: fakeAuth() })

    expect(await screen.findByRole('button', { name: 'Expand sidebar' })).toBeInTheDocument()
  })

  it('opens the mobile drawer and closes it after navigating', async () => {
    const { user, router } = renderApp('/dashboard', { auth: fakeAuth() })
    await screen.findByRole('heading', { level: 1 })
    const menuButton = screen.getByRole('button', { name: 'Open navigation' })

    await user.click(menuButton)

    const drawer = screen.getByRole('dialog', { name: 'Navigation' })
    expect(drawer).toHaveAttribute('open')
    expect(menuButton).toHaveAttribute('aria-expanded', 'true')

    await user.click(within(drawer).getByRole('link', { name: 'Progress Tracker' }))

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Progress Tracker' }),
    ).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/progress')
    // A closed dialog is hidden, so it has no accessible name to query by.
    expect(screen.getByRole('dialog', { hidden: true })).not.toHaveAttribute('open')
    expect(menuButton).toHaveAttribute('aria-expanded', 'false')
  })

  it('moves focus to the new page heading after navigation', async () => {
    const { user } = renderApp('/dashboard', { auth: fakeAuth() })
    await screen.findByRole('heading', { level: 1 })

    await user.click(sidebar().getByRole('link', { name: 'Food Diary' }))

    expect(await screen.findByRole('heading', { level: 1, name: 'Food Diary' })).toHaveFocus()
  })

  it('signs out from the sidebar', async () => {
    const signOut = vi.fn()
    const { user } = renderApp('/dashboard', { auth: fakeAuth({ signOut }) })
    await screen.findByRole('heading', { level: 1 })

    await user.click(sidebar().getByRole('button', { name: 'Sign out' }))

    expect(signOut).toHaveBeenCalledTimes(1)
  })

  it('offers a skip link to the main content', async () => {
    renderApp('/dashboard', { auth: fakeAuth() })
    await screen.findByRole('heading', { level: 1 })

    expect(screen.getByRole('link', { name: 'Skip to main content' })).toHaveAttribute(
      'href',
      '#main',
    )
    expect(screen.getByRole('main')).toHaveAttribute('id', 'main')
  })
})
