import type { Structure } from './types';

/**
 * Normalize for search (SRS SR-03, ADR-016): case, diacritics and every apostrophe variant
 * (' ` ‘ ’ ʻ ʼ) are treated as equal, so "o'mrov", "oʻmrov" and "omrov" all match.
 */
export function normalizeSearch(text: string): string {
  return text
    .normalize('NFKD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/['`‘’ʻʼ]/g, '')
    .toLowerCase()
    .replace(/\s+/g, ' ')
    .trim();
}

/** Every token of the query must appear in the latin, English or Uzbek name. */
export function searchStructures(structures: Structure[], query: string): Structure[] {
  const tokens = normalizeSearch(query).split(' ').filter(Boolean);
  if (tokens.length === 0) return structures;
  return structures.filter((s) => {
    const hay = normalizeSearch(`${s.latin_name} ${s.names.en} ${s.names.uz}`);
    return tokens.every((t) => hay.includes(t));
  });
}

/** Structures grouped by `group`, groups ordered by their first sort_order. */
export function groupStructures(structures: Structure[]): [string, Structure[]][] {
  const sorted = [...structures].sort((a, b) => a.sort_order - b.sort_order);
  const groups = new Map<string, Structure[]>();
  for (const s of sorted) {
    const list = groups.get(s.group) ?? [];
    list.push(s);
    groups.set(s.group, list);
  }
  return [...groups.entries()];
}
