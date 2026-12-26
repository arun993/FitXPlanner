import { createContext } from 'react'

export type ThemePreference = 'light' | 'dark' | 'system'
export type ResolvedTheme = 'light' | 'dark'

export interface ThemeContextValue {
  theme: ThemePreference
  resolvedTheme: ResolvedTheme
  setTheme: (theme: ThemePreference) => void
}

/** Same key as public/theme-init.js, which applies the theme before React loads. */
export const THEME_STORAGE_KEY = 'fitplanner.theme'

export const ThemeContext = createContext<ThemeContextValue | null>(null)
