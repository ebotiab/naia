import { createContext, useContext } from 'react'

import { DEFAULT_LANGUAGE, TEXTS, type Language, type Text } from './locales.ts'

export type TextContext = {
  text: Text
  language: Language
  setLanguage: (language: Language) => void
}

export const LanguageContext = createContext<TextContext>({
  text: TEXTS[DEFAULT_LANGUAGE],
  language: DEFAULT_LANGUAGE,
  setLanguage: () => {},
})

/**
 * What the visor says in the owner's language, and the language itself:
 *
 *   const { text, language } = useText()
 *   <h1>{text.boardHeading}</h1>
 */
export function useText(): TextContext {
  return useContext(LanguageContext)
}
