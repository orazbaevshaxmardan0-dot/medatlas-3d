/**
 * Uzbek Latin orthography: oʻ / gʻ use U+02BB (ʻ), the tutuq belgisi uses U+02BC (ʼ).
 * Source CSVs are typed with ASCII apostrophes; normalize them for display (ADR-016).
 */
const APOSTROPHES = /['`‘’ʻʼ]/g;

export function normalizeUzApostrophes(text) {
  return text.replace(APOSTROPHES, "'").replace(/([oOgG])'/g, '$1ʻ').replace(/'/g, 'ʼ');
}
