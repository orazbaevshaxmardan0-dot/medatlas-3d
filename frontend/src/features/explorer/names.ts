import type { Structure } from './types';

/** Display name in the UI locale; falls back to English, then Latin. */
export function structureName(s: Structure, locale: string): string {
  const key = locale.startsWith('uz') ? 'uz' : 'en';
  return s.names[key] || s.names.en || s.latin_name;
}
