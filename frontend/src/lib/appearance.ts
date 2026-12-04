import { useState } from 'react'

export type Theme = 'light' | 'dark'
export const ACCENTS = [
  { value: 'blue', label: 'Ocean blue' },
  { value: 'teal', label: 'Deep teal' },
  { value: 'violet', label: 'Slate violet' },
  { value: 'copper', label: 'Burnished copper' },
] as const
type Accent = typeof ACCENTS[number]['value']

type Preference = 'theme' | 'accent'

function readPreference(key: Preference) {
  try {
    return localStorage.getItem(`haulcast-${key}`)
  } catch {
    return null
  }
}

function savePreference(key: Preference, value: string) {
  try {
    localStorage.setItem(`haulcast-${key}`, value)
  } catch {
    // Appearance remains available when storage is blocked.
  }
}

export function useAppearance() {
  const [theme, setTheme] = useState<Theme>(() => {
    const saved = readPreference('theme')
    if (saved === 'light' || saved === 'dark') return saved
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
  })
  const [accent, setAccent] = useState<Accent>(() => {
    const saved = readPreference('accent')
    return ACCENTS.find(({ value }) => value === saved)?.value ?? 'blue'
  })
  return {
    theme,
    accent,
    selectTheme(value: Theme) {
      setTheme(value)
      savePreference('theme', value)
    },
    selectAccent(value: Accent) {
      setAccent(value)
      savePreference('accent', value)
    },
  }
}
