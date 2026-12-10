// The visor's languages. English is the default; the owner switches in the frame (src/Frame.tsx).
import type { Text } from './en.ts'
import { en } from './en.ts'
import { es } from './es.ts'

export type Language = 'en' | 'es'
export type { Text }

export const LANGUAGES: Language[] = ['en', 'es']
export const DEFAULT_LANGUAGE: Language = 'en'

/** How dates and numbers are formatted in each language (src/lib/format.ts). */
export const LOCALES: Record<Language, string> = { en: 'en-GB', es: 'es-ES' }

export const TEXTS: Record<Language, Text> = { en, es }

/** Where the browser keeps the owner's choice. */
export const STORAGE_KEY = 'naia.language'

export function isLanguage(value: unknown): value is Language {
  return value === 'en' || value === 'es'
}
