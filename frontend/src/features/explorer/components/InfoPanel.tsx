import { useTranslation } from 'react-i18next';

import { Button } from '@/components/ui/button';

import { useExplorerStore } from '../store';
import type { Structure } from '../types';

export function InfoPanel({ structure }: { structure: Structure | null }) {
  const { t, i18n } = useTranslation();
  const isolated = useExplorerStore((s) => s.isolated);
  const isolate = useExplorerStore((s) => s.isolate);
  const exitIsolation = useExplorerStore((s) => s.exitIsolation);
  const toggleHidden = useExplorerStore((s) => s.toggleHidden);
  const focus = useExplorerStore((s) => s.focus);

  if (!structure) {
    return (
      <aside aria-live="polite" className="p-5 text-sm text-text-muted">
        {t('explorer.nothingSelected')}
      </aside>
    );
  }

  const uzUi = i18n.language.startsWith('uz');
  const primary = uzUi ? structure.names.uz : structure.names.en;
  const secondary = uzUi ? structure.names.en : structure.names.uz;
  const isIsolated = isolated === structure.code;

  return (
    <aside aria-live="polite" aria-labelledby="info-title" className="flex flex-col gap-4 p-5">
      <div>
        <p className="font-latin text-lg text-accent italic" lang="la">
          {structure.latin_name}
        </p>
        <h2 id="info-title" className="mt-1 font-display text-2xl leading-tight font-bold">
          {primary}
        </h2>
        {structure.review_status !== 'approved' && (
          <span className="mt-2 inline-block rounded-full bg-warning/15 px-2.5 py-1 text-xs font-medium text-warning">
            {t('explorer.draftBadge')}
          </span>
        )}
      </div>

      <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-sm">
        <dt className="text-text-muted">{t('explorer.latin')}</dt>
        <dd lang="la" className="font-latin italic">
          {structure.latin_name}
        </dd>
        <dt className="text-text-muted">{t('explorer.otherName')}</dt>
        <dd lang={uzUi ? 'en' : 'uz'}>{secondary}</dd>
        <dt className="text-text-muted">{t('explorer.region')}</dt>
        <dd>{t(`explorer.regions.${structure.region}`, { defaultValue: structure.region })}</dd>
        <dt className="text-text-muted">{t('explorer.group')}</dt>
        <dd>{t(`explorer.groups.${structure.group}`, { defaultValue: structure.group })}</dd>
      </dl>

      <div className="flex flex-wrap gap-2">
        <Button size="sm" variant="secondary" onClick={focus}>
          {t('explorer.focus')}
        </Button>
        {isIsolated ? (
          <Button size="sm" variant="secondary" onClick={exitIsolation}>
            {t('explorer.exitIsolation')}
          </Button>
        ) : (
          <Button size="sm" variant="secondary" onClick={() => isolate(structure.code)}>
            {t('explorer.isolate')}
          </Button>
        )}
        <Button
          size="sm"
          variant="ghost"
          disabled={Boolean(isolated)}
          onClick={() => toggleHidden(structure.code)}
        >
          {t('explorer.hide')}
        </Button>
      </div>
    </aside>
  );
}
