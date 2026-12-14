import { describe, expect, it } from 'vitest';

import { resources, SUPPORTED_LOCALES } from '@/lib/i18n';

type Tree = { [key: string]: string | Tree };

function flatKeys(tree: Tree, prefix = ''): string[] {
  return Object.entries(tree).flatMap(([key, value]) =>
    typeof value === 'string' ? [prefix + key] : flatKeys(value, `${prefix}${key}.`),
  );
}

function flatEntries(tree: Tree, prefix = ''): [string, string][] {
  return Object.entries(tree).flatMap(([key, value]) =>
    typeof value === 'string'
      ? [[prefix + key, value] as [string, string]]
      : flatEntries(value, `${prefix}${key}.`),
  );
}

const placeholders = (s: string) =>
  [...s.matchAll(/\{\{\s*(\w+)\s*\}\}/g)]
    .map((m) => m[1])
    .sort()
    .join();

describe('locales (SRS NFR-10)', () => {
  const reference = flatKeys(resources.uz.common as Tree).sort();

  it.each(SUPPORTED_LOCALES)('%s has exactly the same keys as uz', (lng) => {
    expect(flatKeys(resources[lng].common as Tree).sort()).toEqual(reference);
  });

  it.each(SUPPORTED_LOCALES)('%s has no empty strings', (lng) => {
    const json = JSON.stringify(resources[lng].common);
    expect(json).not.toMatch(/:""/);
  });

  it('uz text uses the modifier letter ʻ instead of ASCII apostrophes in oʻ/gʻ', () => {
    const json = JSON.stringify(resources.uz.common);
    expect(json).not.toMatch(/[oOgG]'/);
  });

  it.each(SUPPORTED_LOCALES)('%s uses the same {{placeholders}} as uz', (lng) => {
    const uz = new Map(flatEntries(resources.uz.common as Tree));
    const mismatched = flatEntries(resources[lng].common as Tree)
      .filter(([key, text]) => placeholders(text) !== placeholders(uz.get(key) ?? ''))
      .map(([key]) => key);
    expect(mismatched).toEqual([]);
  });
});
