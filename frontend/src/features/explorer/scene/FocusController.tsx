import { useBounds } from '@react-three/drei';
import { useEffect } from 'react';
import { Box3, type Object3D } from 'three';

import { useExplorerStore } from '../store';

/**
 * Frames the whole model on mount and flies to the selected structure on each focus
 * request (SRS 3D-05). Fitting is deferred one animation frame so the meshes' world
 * matrices exist; <Bounds fit> measured too early and left the first view empty.
 */
export function FocusController({ registry }: { registry: Map<string, Object3D[]> }) {
  const bounds = useBounds();
  const focusRequest = useExplorerStore((s) => s.focusRequest);

  useEffect(() => {
    const raf = requestAnimationFrame(() => {
      // Read at request time: selecting alone must not move the camera.
      const selected = useExplorerStore.getState().selected;
      let objects = selected ? (registry.get(selected) ?? []) : [];
      // Whole model = every registered mesh. Measuring our own meshes (not drei's
      // refresh() of the whole group) keeps labels and outlines out of the box.
      if (objects.length === 0) objects = [...registry.values()].flat();
      if (objects.length === 0) return;
      const box = new Box3();
      for (const o of objects) {
        o.updateWorldMatrix(true, false);
        box.expandByObject(o);
      }
      if (box.isEmpty()) return;
      bounds.refresh(box).clip().fit();
    });
    return () => cancelAnimationFrame(raf);
  }, [focusRequest, bounds, registry]);

  return null;
}
