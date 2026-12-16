import { useTranslation } from 'react-i18next';

import { cn } from '@/lib/utils';

import type { Layers } from '../layers';
import { useExplorerStore } from '../store';

const btn =
  'h-9 rounded-md border border-border bg-surface/90 px-3 text-sm font-medium text-text backdrop-blur hover:border-accent disabled:opacity-40 disabled:hover:border-border';

export interface ToolbarProps {
  /** Structure codes per system; the layer buttons show only when there is more than bones. */
  layers?: Layers;
}

export function Toolbar({ layers }: ToolbarProps) {
  const { t } = useTranslation();
  const isolated = useExplorerStore((s) => s.isolated);
  const hiddenCount = useExplorerStore((s) => s.hidden.size);
  const xray = useExplorerStore((s) => s.xray);
  const reset = useExplorerStore((s) => s.reset);
  const showAll = useExplorerStore((s) => s.showAll);
  const exitIsolation = useExplorerStore((s) => s.exitIsolation);
  const toggleXray = useExplorerStore((s) => s.toggleXray);
  const hidden = useExplorerStore((s) => s.hidden);
  const setLayerHidden = useExplorerStore((s) => s.setLayerHidden);

  return (
    <div role="toolbar" aria-label="3D" className="flex flex-wrap gap-2">
      <button type="button" className={btn} onClick={reset}>
        {t('explorer.resetView')}
      </button>
      {isolated ? (
        <button type="button" className={btn} onClick={exitIsolation}>
          {t('explorer.exitIsolation')}
        </button>
      ) : (
        <button type="button" className={btn} onClick={showAll} disabled={hiddenCount === 0}>
          {t('explorer.showAll')}
        </button>
      )}
      <button
        type="button"
        aria-pressed={xray}
        className={cn(btn, xray && 'border-accent text-accent')}
        onClick={toggleXray}
      >
        {t('explorer.xray')}
      </button>
      {layers && (
        <div role="group" aria-label={t('explorer.layers.title')} className="flex gap-2">
          {(['skeletal', 'muscular', 'visceral', 'vascular', 'landmark'] as const).map((system) => {
            const codes = layers[system];
            if (codes.length === 0) return null;
            // A layer is "on" while any of its structures is shown.
            const on = codes.some((c) => !hidden.has(c));
            return (
              <button
                key={system}
                type="button"
                aria-pressed={on}
                disabled={isolated !== null}
                className={cn(btn, on && 'border-accent text-accent')}
                onClick={() => setLayerHidden(codes, on)}
              >
                {t(`explorer.layers.${system}`)}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
