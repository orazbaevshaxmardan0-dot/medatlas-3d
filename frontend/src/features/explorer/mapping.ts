import type { MeshEntry } from './types';

export interface MeshReconciliation {
  /** mesh_key → entry for meshes that exist in the scene AND in mesh_map (selectable). */
  selectable: Map<string, MeshEntry>;
  /** Meshes in the scene without a mapping: rendered, but not selectable (SRS 3D-02). */
  unmapped: string[];
  /** mesh_map keys that the scene does not contain. */
  missing: string[];
}

export function reconcileMeshes(
  sceneMeshNames: string[],
  meshMap: Record<string, MeshEntry>,
): MeshReconciliation {
  const selectable = new Map<string, MeshEntry>();
  const unmapped: string[] = [];
  for (const name of sceneMeshNames) {
    const entry = meshMap[name];
    if (entry) selectable.set(name, entry);
    else unmapped.push(name);
  }
  const inScene = new Set(sceneMeshNames);
  const missing = Object.keys(meshMap).filter((k) => !inScene.has(k));
  return { selectable, unmapped, missing };
}

/** First mesh_key that shows a structure code (one structure may have l/r meshes). */
export function meshKeysForCode(meshMap: Record<string, MeshEntry>, code: string): string[] {
  return Object.entries(meshMap)
    .filter(([, e]) => e.code === code)
    .map(([k]) => k);
}
