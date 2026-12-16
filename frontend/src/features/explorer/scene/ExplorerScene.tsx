import { Bounds, OrbitControls } from '@react-three/drei';
import { Canvas, useThree } from '@react-three/fiber';
import { startTransition, Suspense, useCallback, useEffect, useState } from 'react';
import type { Object3D } from 'three';

import { useExplorerStore } from '../store';
import type { MeshEntry } from '../types';
import { FocusController } from './FocusController';
import { ModelMeshes } from './ModelMeshes';

export interface ExplorerSceneProps {
  modelUrl: string;
  /** Lighter LOD drawn first; LOD0 replaces it once downloaded, camera untouched (ADR-065). */
  previewUrl?: string | undefined;
  meshMap: Record<string, MeshEntry>;
  labelFor: ((code: string) => string) | null;
  ariaLabel: string;
  muscles?: ReadonlySet<string>;
  organs?: ReadonlySet<string>;
  vessels?: ReadonlySet<string>;
  landmarks?: ReadonlySet<string>;
}

/**
 * frameloop="demand" draws only on change: a scene mounted in a hidden tab would stay blank
 * until the next interaction, so redraw when the page becomes visible.
 */
function RedrawOnVisible() {
  const invalidate = useThree((s) => s.invalidate);
  useEffect(() => {
    const redraw = () => {
      if (document.visibilityState === 'visible') invalidate();
    };
    document.addEventListener('visibilitychange', redraw);
    return () => document.removeEventListener('visibilitychange', redraw);
  }, [invalidate]);
  return null;
}

/**
 * Mounted next to the preview model once it is on screen; asks for LOD0 inside a transition,
 * so React keeps the preview visible (no Suspense fallback) until LOD0 has loaded.
 */
function UpgradeWhenShown({ onShown }: { onShown: () => void }) {
  useEffect(() => {
    startTransition(onShown);
  }, [onShown]);
  return null;
}

/** The WebGL part of the explorer. Lazy-loaded: three.js is not in the main bundle. */
export default function ExplorerScene({
  modelUrl,
  previewUrl,
  meshMap,
  labelFor,
  ariaLabel,
  muscles,
  organs,
  vessels,
  landmarks,
}: ExplorerSceneProps) {
  // Mutable registry shared with children; a lazy useState keeps one instance per mount.
  const [registry] = useState(() => new Map<string, Object3D[]>());
  const select = useExplorerStore((s) => s.select);
  // Which modelUrl has been upgraded to; a new model starts from its preview again.
  const [upgraded, setUpgraded] = useState<string | null>(null);
  const showPreview = previewUrl !== undefined && upgraded !== modelUrl;
  const url = showPreview ? previewUrl : modelUrl;
  const upgrade = useCallback(() => setUpgraded(modelUrl), [modelUrl]);

  return (
    <Canvas
      frameloop="demand" // SRS 3D-09: redraw only on change
      dpr={[1, 2]}
      camera={{ position: [0.2, 1.15, 1.4], fov: 35, near: 0.01, far: 50 }}
      gl={{ antialias: true, alpha: true }}
      onPointerMissed={(e) => {
        if (e.type === 'click') select(null);
      }}
      aria-label={ariaLabel}
      role="img"
    >
      <RedrawOnVisible />
      <ambientLight intensity={0.55} />
      <hemisphereLight args={['#e8f1fa', '#0b1a2e', 0.5]} />
      <directionalLight position={[1.5, 2.5, 2]} intensity={1.3} />
      <directionalLight position={[-2, 1, -1.5]} intensity={0.45} />
      <Suspense fallback={null}>
        <Bounds clip margin={1.15} maxDuration={0.5}>
          <ModelMeshes
            url={url}
            meshMap={meshMap}
            registry={registry}
            labelFor={labelFor}
            {...(muscles && { muscles })}
            {...(organs && { organs })}
            {...(vessels && { vessels })}
            {...(landmarks && { landmarks })}
          />
          <FocusController registry={registry} />
          {showPreview && <UpgradeWhenShown onShown={upgrade} />}
        </Bounds>
      </Suspense>
      <OrbitControls makeDefault enableDamping={false} minDistance={0.05} maxDistance={6} />
    </Canvas>
  );
}
