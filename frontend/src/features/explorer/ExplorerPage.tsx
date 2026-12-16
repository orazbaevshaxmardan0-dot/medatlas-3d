import { useQuery } from '@tanstack/react-query';
import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link, useSearchParams } from 'react-router';
import { SceneErrorBoundary } from '@/components/SceneErrorBoundary';

import { useAuthStore } from '@/features/auth/store';
import { TutorPanel } from '@/features/tutor/TutorPanel';
import { ApiError } from '@/lib/api';

import { InfoPanel } from './components/InfoPanel';
import { StructureActions } from './components/StructureActions';
import { StructureList } from './components/StructureList';
import { Toolbar } from './components/Toolbar';
import { fetchDefaultAware, isDefaultModel, modelCode, sceneUrls } from './manifest';
import { structureName } from './names';
import { layersOf } from './layers';
import { useExplorerStore } from './store';
import { useExplorerShortcuts } from './useExplorerShortcuts';
import { useViewTracking } from './useViewTracking';
import { hasWebGL2 } from './webgl';

const ExplorerScene = lazy(() => import('./scene/ExplorerScene'));

export function ExplorerPage() {
  const { t, i18n } = useTranslation();
  const [webgl] = useState(hasWebGL2);
  const reset = useExplorerStore((s) => s.reset);
  const selected = useExplorerStore((s) => s.selected);
  useExplorerShortcuts();

  // Fresh view state every time the page is opened.
  useEffect(() => reset, [reset]);

  const [params] = useSearchParams();
  const authStatus = useAuthStore((s) => s.status);
  const loggedIn = authStatus === 'authenticated';
  const modelParam = params.get('model');
  const code = modelCode(modelParam, loggedIn);
  const fallbackToDemo = isDefaultModel(modelParam);

  const manifest = useQuery({
    // Logging in can unlock a model that returned 401, so auth state is part of the key.
    queryKey: ['model', code, loggedIn],
    queryFn: ({ signal }) => fetchDefaultAware(code, fallbackToDemo, signal),
    staleTime: Infinity,
    // Wait until the session is restored from the refresh cookie, so a protected model
    // is not first requested without a token.
    enabled: authStatus !== 'unknown',
  });

  const byCode = useMemo(
    () => new Map((manifest.data?.structures ?? []).map((s) => [s.code, s])),
    [manifest.data],
  );
  const labelFor = useCallback(
    (code: string) => {
      const s = byCode.get(code);
      return s ? structureName(s, i18n.language) : code;
    },
    [byCode, i18n.language],
  );

  // Layers (ADR-062, ADR-067, ADR-068): codes per system, so muscles, organs and landmarks can be coloured
  // and shown/hidden at once.
  const layers = useMemo(() => layersOf(manifest.data?.structures ?? []), [manifest.data]);
  const muscles = useMemo(() => new Set(layers.muscular), [layers]);
  const organs = useMemo(() => new Set(layers.visceral), [layers]);
  const vessels = useMemo(() => new Set(layers.vascular), [layers]);
  const landmarks = useMemo(() => new Set(layers.landmark), [layers]);

  const selectedStructure = selected ? (byCode.get(selected) ?? null) : null;
  // Hooks run before the early returns below.
  useViewTracking(selectedStructure?.id);

  if (manifest.isPending) {
    return <p className="p-8 text-text-muted">{t('explorer.loading')}</p>;
  }
  if (manifest.isError && manifest.error instanceof ApiError && manifest.error.status === 401) {
    return (
      <p role="alert" className="p-8 text-text">
        {t('explorer.loginRequired')}{' '}
        <Link
          to={`/login?next=${encodeURIComponent(`/explorer?model=${code}`)}`}
          className="font-semibold text-accent underline"
        >
          {t('auth.login.submit')}
        </Link>
      </p>
    );
  }
  if (manifest.isError) {
    return (
      <p role="alert" className="p-8 text-danger">
        {t('explorer.loadError')}: {manifest.error.message}
      </p>
    );
  }

  const data = manifest.data;
  return (
    <main className="grid h-[calc(100vh-4rem)] grid-cols-1 grid-rows-[auto_1fr] md:grid-cols-[280px_1fr_320px]">
      {data.is_demo && (
        <p
          role="note"
          className="border-b border-warning/40 bg-warning/10 px-4 py-2 text-sm text-warning md:col-span-3"
        >
          {t('explorer.demoBanner')}
        </p>
      )}

      <div className="flex min-h-0 flex-col border-border p-4 md:border-r">
        <h1 className="mb-3 font-display text-lg font-bold">{t('explorer.title')}</h1>
        <StructureList structures={data.structures} />
      </div>

      <section className="relative min-h-[360px] bg-[radial-gradient(ellipse_at_center,var(--color-surface-raised),var(--color-bg)_70%)]">
        {webgl ? (
          <SceneErrorBoundary>
            <Suspense fallback={<p className="p-6 text-text-muted">{t('explorer.loading')}</p>}>
              <ExplorerScene
                {...sceneUrls(data)}
                meshMap={data.mesh_map}
                labelFor={labelFor}
                ariaLabel={t('explorer.sceneLabel')}
                muscles={muscles}
                organs={organs}
                vessels={vessels}
                landmarks={landmarks}
              />
            </Suspense>
          </SceneErrorBoundary>
        ) : (
          <p role="alert" className="m-6 rounded-lg border border-warning/40 p-4 text-warning">
            {t('explorer.noWebgl')}
          </p>
        )}
        <div className="absolute top-3 left-3">
          <Toolbar
            {...((layers.muscular.length > 0 ||
              layers.visceral.length > 0 ||
              layers.vascular.length > 0 ||
              layers.landmark.length > 0) && { layers })}
          />
        </div>
        <div className="pointer-events-none absolute inset-x-3 bottom-3 flex items-end gap-4 text-xs text-text-muted">
          <p className="hidden flex-1 xl:block">{t('explorer.shortcuts')}</p>
          <p className="ml-auto max-w-md text-right">
            {t('explorer.attribution')}: {data.license.attribution}
          </p>
        </div>
      </section>

      <div className="min-h-0 overflow-y-auto border-border md:border-l">
        <InfoPanel structure={selectedStructure} />
        <StructureActions structureId={selectedStructure?.id} />
        <TutorPanel structureId={selectedStructure?.id ?? null} />
      </div>
    </main>
  );
}
