import { useEffect, useMemo, useState, type ReactNode } from 'react'

import { DEFAULT_LANGUAGE, STORAGE_KEY, TEXTS, isLanguage, type Language } from './locales.ts'
import { LanguageContext } from './useText.ts'

function remembered(): Language {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    return isLanguage(stored) ? stored : DEFAULT_LANGUAGE
  } catch {
    // A browser that refuses storage: the visor still works, in the default language.
    return DEFAULT_LANGUAGE
  }
}

/** Gives every screen the owner's language (useText) and remembers the choice in the browser. */
export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState<Language>(remembered)

  useEffect(() => {
    document.documentElement.lang = language
    try {
      localStorage.setItem(STORAGE_KEY, language)
    } catch {
      // Not remembered, then; nothing else depends on it.
    }
  }, [language])

  const value = useMemo(() => ({ text: TEXTS[language], language, setLanguage }), [language])
  return <LanguageContext value={value}>{children}</LanguageContext>
}
