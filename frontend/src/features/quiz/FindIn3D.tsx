import { useQuery } from '@tanstack/react-query';
import { lazy, Suspense, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { SceneErrorBoundary } from '@/components/SceneErrorBoundary';

import { layersOf } from '@/features/explorer/layers';
import { fetchModel, sceneUrls } from '@/features/explorer/manifest';
import { useExplorerStore } from '@/features/explorer/store';
import { hasWebGL2 } from '@/features/explorer/webgl';

const ExplorerScene = lazy(() => import('@/features/explorer/scene/ExplorerScene'));

interface Props {
  modelCode: string;
  /** Structure id currently given as the answer (or the correct one in the result view). */
  value: string | null;
  onPick?: (structureId: string | null) => void;
  /** Result view: highlight this structure code, no picking. */
  highlightCode?: string | null;
}

/**
 * 3D picking for find_in_3d (PRD US-602). Labels are hidden during the test (SRS 3D-12):
 * the scene gets `labelFor = null` and the side list is not shown.
 */
export function FindIn3D({ modelCode, value, onPick, highlightCode }: Props) {
  const { t } = useTranslation();
  const [webgl] = useState(hasWebGL2);
  const selected = useExplorerStore((s) => s.selected);
  const select = useExplorerStore((s) => s.select);
  const reset = useExplorerStore((s) => s.reset);
  const manifest = useQuery({
    queryKey: ['model', modelCode, true],
    queryFn: ({ signal }) => fetchModel(modelCode, signal),
    staleTime: Infinity,
  });
  const byId = useMemo(
    () => new Map((manifest.data?.structures ?? []).map((s) => [s.id, s.code])),
    [manifest.data],
  );
  const layers = useMemo(() => layersOf(manifest.data?.structures ?? []), [manifest.data]);
  const muscles = useMemo(() => new Set(layers.muscular), [layers]);
  const organs = useMemo(() => new Set(layers.visceral), [layers]);
  const vessels = useMemo(() => new Set(layers.vascular), [layers]);
  const landmarks = useMemo(() => new Set(layers.landmark), [layers]);
  const byCode = useMemo(
    () => new Map((manifest.data?.structures ?? []).map((s) => [s.code, s.id])),
    [manifest.data],
  );

  // Show the stored answer (or the highlighted correct structure) when the question opens.
  useEffect(() => {
    const code = highlightCode ?? (value ? byId.get(value) : undefined) ?? null;
    select(code);
  }, [highlightCode, value, byId, select]);
  useEffect(() => reset, [reset]);

  // Report picks made in the scene.
  useEffect(() => {
    if (!onPick || highlightCode) return;
    const id = selected ? (byCode.get(selected) ?? null) : null;
    if (id !== value) onPick(id);
  }, [selected, byCode, value, onPick, highlightCode]);

  if (!webgl) {
    return (
      <p role="alert" className="rounded-md border border-border p-4 text-sm text-text-muted">
        {t('quiz.noWebgl')}
      </p>
    );
  }
  if (manifest.isPending) return <p className="text-text-muted">{t('common.loading')}</p>;
  if (manifest.isError) {
    return (
      <p role="alert" className="text-danger">
        {t('common.loadError')}
      </p>
    );
  }
  return (
    <div className="h-[380px] overflow-hidden rounded-lg border border-border bg-[radial-gradient(ellipse_at_center,var(--color-surface-raised),var(--color-bg)_70%)]">
      <SceneErrorBoundary>
        <Suspense fallback={<p className="p-4 text-text-muted">{t('common.loading')}</p>}>
          <ExplorerScene
            {...sceneUrls(manifest.data)}
            meshMap={manifest.data.mesh_map}
            labelFor={null}
            ariaLabel={t('quiz.sceneLabel')}
            muscles={muscles}
            organs={organs}
            vessels={vessels}
            landmarks={landmarks}
          />
        </Suspense>
      </SceneErrorBoundary>
    </div>
  );
}
