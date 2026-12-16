import { Html, useGLTF } from '@react-three/drei';
import { type ThreeEvent, useThree } from '@react-three/fiber';
import { useEffect, useMemo } from 'react';
import { Box3, type BufferGeometry, type Matrix4, Mesh, type Object3D, Vector3 } from 'three';

import { reconcileMeshes } from '../mapping';
import { isVisible, useExplorerStore } from '../store';
import type { MeshEntry } from '../types';
import { createMaterials, disposeMaterials, materialFor } from './materials';
import { meshKeyOf } from './meshKey';
import { vesselKind } from '../layers';

/** Pointer travel (px) above which a click is treated as an orbit drag, not a pick. */
const CLICK_TOLERANCE_PX = 4;

interface SceneMesh {
  key: string;
  geometry: BufferGeometry;
  matrix: Matrix4;
  entry: MeshEntry | undefined;
}

export interface ModelMeshesProps {
  url: string;
  meshMap: Record<string, MeshEntry>;
  /** Registry the camera controller uses to fly to a structure. */
  registry: Map<string, Object3D[]>;
  /** Localized label for the selected structure; null hides labels (SRS 3D-12). */
  labelFor: ((code: string) => string) | null;
  /** Codes drawn in the muscle colour. */
  muscles?: ReadonlySet<string>;
  /** Codes drawn in the organ colour (ADR-068). */
  organs?: ReadonlySet<string>;
  /** Blood vessels (ADR-069), coloured by kind. */
  vessels?: ReadonlySet<string>;
  /** Codes drawn as landmark markers (ADR-067). */
  landmarks?: ReadonlySet<string>;
}

const noRaycast = () => undefined;

const NONE: ReadonlySet<string> = new Set();

export function ModelMeshes({
  url,
  meshMap,
  registry,
  labelFor,
  muscles = NONE,
  organs = NONE,
  vessels = NONE,
  landmarks = NONE,
}: ModelMeshesProps) {
  // Draco off: drei would fetch its decoder from a CDN. Meshopt decoder is bundled (SRS 3D-01).
  const gltf = useGLTF(url, false, true);
  const materials = useMemo(() => createMaterials(), []);
  useEffect(() => () => disposeMaterials(materials), [materials]);

  const meshes = useMemo<SceneMesh[]>(() => {
    gltf.scene.updateMatrixWorld(true);
    const found: SceneMesh[] = [];
    gltf.scene.traverse((obj) => {
      if (obj instanceof Mesh) {
        const key = meshKeyOf(obj);
        found.push({
          key,
          geometry: obj.geometry,
          matrix: obj.matrixWorld.clone(),
          entry: meshMap[key],
        });
      }
    });
    return found;
  }, [gltf.scene, meshMap]);

  // frameloop="demand": draw the first frame once the model is in the scene.
  const invalidate = useThree((s) => s.invalidate);
  useEffect(() => {
    invalidate();
  }, [meshes, invalidate]);

  useEffect(() => {
    const { unmapped, missing } = reconcileMeshes(
      meshes.map((m) => m.key),
      meshMap,
    );
    if (unmapped.length)
      console.warn('[explorer] meshes without mapping (not selectable):', unmapped);
    if (missing.length) console.warn('[explorer] mesh_map keys missing in model:', missing);
  }, [meshes, meshMap]);

  const selected = useExplorerStore((s) => s.selected);
  const hovered = useExplorerStore((s) => s.hovered);
  const hidden = useExplorerStore((s) => s.hidden);
  const isolated = useExplorerStore((s) => s.isolated);
  const xray = useExplorerStore((s) => s.xray);
  const select = useExplorerStore((s) => s.select);
  const hover = useExplorerStore((s) => s.hover);

  const labelPosition = useMemo(() => {
    if (!selected || !labelFor) return null;
    const box = new Box3();
    for (const m of meshes) {
      if (m.entry?.code !== selected) continue;
      m.geometry.computeBoundingBox();
      if (m.geometry.boundingBox) box.union(m.geometry.boundingBox.clone().applyMatrix4(m.matrix));
    }
    if (box.isEmpty()) return null;
    const c = box.getCenter(new Vector3());
    return new Vector3(c.x, box.max.y, c.z);
  }, [selected, labelFor, meshes]);

  return (
    <group>
      {meshes.map((m) => {
        const code = m.entry?.code;
        if (!code) {
          return (
            <mesh
              key={m.key}
              geometry={m.geometry}
              material={materials.unmapped}
              matrix={m.matrix}
              matrixAutoUpdate={false}
              raycast={noRaycast}
            />
          );
        }
        if (!isVisible({ hidden, isolated }, code)) return null;

        const isSelected = selected === code;
        const isHovered = hovered === code && !isSelected;
        const material =
          materials[
            materialFor({
              isSelected,
              isHovered,
              xray,
              anySelected: selected !== null,
              isMuscle: muscles.has(code),
              isOrgan: organs.has(code),
              vessel: vessels.has(code) ? vesselKind(code) : undefined,
              isLandmark: landmarks.has(code),
            })
          ];

        return (
          <mesh
            key={m.key}
            name={m.key}
            geometry={m.geometry}
            material={material}
            matrix={m.matrix}
            matrixAutoUpdate={false}
            ref={(obj) => {
              const list = registry.get(code) ?? [];
              if (obj) {
                if (!list.includes(obj)) registry.set(code, [...list, obj]);
              } else {
                registry.set(
                  code,
                  list.filter((o) => o.name !== m.key),
                );
              }
            }}
            onPointerOver={(e: ThreeEvent<PointerEvent>) => {
              e.stopPropagation();
              hover(code);
              document.body.style.cursor = 'pointer';
            }}
            onPointerOut={() => {
              hover(null);
              document.body.style.cursor = '';
            }}
            onClick={(e: ThreeEvent<MouseEvent>) => {
              e.stopPropagation();
              if (e.delta <= CLICK_TOLERANCE_PX) select(code);
            }}
          />
        );
      })}
      {labelPosition && selected && labelFor && (
        <Html position={labelPosition} center zIndexRange={[20, 0]}>
          <div className="pointer-events-none -translate-y-6 rounded-md border border-border bg-surface-raised/95 px-2.5 py-1 text-sm font-semibold whitespace-nowrap text-text shadow-lg">
            {labelFor(selected)}
          </div>
        </Html>
      )}
    </group>
  );
}
