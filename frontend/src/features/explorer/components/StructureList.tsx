import { useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { cn } from '@/lib/utils';

import { structureName } from '../names';
import { groupStructures, searchStructures } from '../search';
import { isVisible, useExplorerStore } from '../store';
import type { Structure } from '../types';

/** Keyboard-accessible alternative to picking in 3D (SRS 3D-11) with search (SRS SR-03). */
export function StructureList({ structures }: { structures: Structure[] }) {
  const { t, i18n } = useTranslation();
  const [query, setQuery] = useState('');
  const selected = useExplorerStore((s) => s.selected);
  const hidden = useExplorerStore((s) => s.hidden);
  const isolated = useExplorerStore((s) => s.isolated);
  const select = useExplorerStore((s) => s.select);
  const focus = useExplorerStore((s) => s.focus);
  const toggleHidden = useExplorerStore((s) => s.toggleHidden);

  const groups = useMemo(
    () => groupStructures(searchStructures(structures, query)),
    [structures, query],
  );

  return (
    <div className="flex min-h-0 flex-col">
      <label htmlFor="structure-search" className="sr-only">
        {t('explorer.search')}
      </label>
      <input
        id="structure-search"
        type="search"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder={t('explorer.searchPlaceholder')}
        autoComplete="off"
        className="h-10 w-full rounded-md border border-border bg-bg px-3 text-sm text-text placeholder:text-text-muted"
      />
      <nav
        aria-label={t('explorer.structures')}
        className="mt-3 min-h-0 flex-1 overflow-y-auto pr-1"
      >
        {groups.length === 0 && (
          <p className="px-2 py-4 text-sm text-text-muted">{t('explorer.noResults')}</p>
        )}
        {groups.map(([group, items]) => (
          <section key={group} className="mb-3">
            <h3 className="px-2 pb-1 text-xs font-semibold tracking-wide text-text-muted uppercase">
              {t(`explorer.groups.${group}`, { defaultValue: group })}
            </h3>
            <ul>
              {items.map((s) => {
                const visible = isVisible({ hidden, isolated }, s.code);
                const isSelected = selected === s.code;
                return (
                  <li key={s.code} className="group flex items-center gap-1">
                    <button
                      type="button"
                      aria-pressed={isSelected}
                      onClick={() => {
                        select(s.code);
                        focus();
                      }}
                      className={cn(
                        'flex-1 truncate rounded-md px-2 py-1.5 text-left text-sm',
                        isSelected
                          ? 'bg-accent/15 font-semibold text-text'
                          : 'text-text-muted hover:bg-surface-raised hover:text-text',
                        !visible && 'line-through opacity-60',
                      )}
                    >
                      {structureName(s, i18n.language)}
                    </button>
                    <button
                      type="button"
                      disabled={Boolean(isolated)}
                      onClick={() => toggleHidden(s.code)}
                      aria-label={`${visible ? t('explorer.hide') : t('explorer.show')}: ${structureName(s, i18n.language)}`}
                      className="grid h-7 w-7 place-items-center rounded-md text-text-muted opacity-0 group-hover:opacity-100 hover:text-text focus-visible:opacity-100 disabled:hidden"
                    >
                      <EyeIcon off={!visible} />
                    </button>
                  </li>
                );
              })}
            </ul>
          </section>
        ))}
      </nav>
    </div>
  );
}

function EyeIcon({ off }: { off: boolean }) {
  return (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      aria-hidden="true"
    >
      <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" />
      <circle cx="12" cy="12" r="3" />
      {off && <path d="M3 3l18 18" />}
    </svg>
  );
}
