import { MeshStandardMaterial } from 'three';

/**
 * Our own materials per visual state (SRS 3D-04): the GLB's materials are never mutated,
 * so switching state is just picking another shared instance (no per-frame allocation).
 */
const BONE = '#e9e1d3';
const MUSCLE = '#b8584f';
const ORGAN = '#c98b8f';
const ARTERY = '#d33a3a';
const VEIN = '#3f6fc4';
const LANDMARK = '#f5c542';

export interface MaterialSet {
  base: MeshStandardMaterial;
  hovered: MeshStandardMaterial;
  selected: MeshStandardMaterial;
  ghost: MeshStandardMaterial;
  /** X-ray with nothing selected: every bone see-through, so overlaps can be read. */
  xray: MeshStandardMaterial;
  muscle: MeshStandardMaterial;
  muscleHovered: MeshStandardMaterial;
  muscleSelected: MeshStandardMaterial;
  organ: MeshStandardMaterial;
  organHovered: MeshStandardMaterial;
  organSelected: MeshStandardMaterial;
  artery: MeshStandardMaterial;
  arteryHovered: MeshStandardMaterial;
  arterySelected: MeshStandardMaterial;
  vein: MeshStandardMaterial;
  veinHovered: MeshStandardMaterial;
  veinSelected: MeshStandardMaterial;
  landmark: MeshStandardMaterial;
  landmarkHovered: MeshStandardMaterial;
  landmarkSelected: MeshStandardMaterial;
  unmapped: MeshStandardMaterial;
}

export type MaterialKey = Exclude<keyof MaterialSet, 'unmapped'>;

/**
 * Visual state of one mapped mesh. Hover is shown by colour only (no outline hull: the
 * outline mesh broke on the quantized BodyParts3D geometry and covered the view).
 */
export function materialFor(state: {
  isSelected: boolean;
  isHovered: boolean;
  xray: boolean;
  anySelected: boolean;
  /** Muscles get their own colour; X-ray looks the same for every tissue. */
  isMuscle?: boolean;
  /** Internal organs (ADR-068): their own colour, like muscles. */
  isOrgan?: boolean;
  /** Blood vessels (ADR-069): arteries red, veins blue. */
  vessel?: 'artery' | 'vein' | undefined;
  /** Landmark markers (ADR-067) stay solid in X-ray so they show through the bone. */
  isLandmark?: boolean;
}): MaterialKey {
  if (state.isLandmark === true) {
    if (state.isSelected) return 'landmarkSelected';
    return state.isHovered ? 'landmarkHovered' : 'landmark';
  }
  const tissue =
    state.vessel ?? (state.isMuscle === true ? 'muscle' : state.isOrgan === true ? 'organ' : null);
  if (state.isSelected) return tissue ? `${tissue}Selected` : 'selected';
  if (state.isHovered) return tissue ? `${tissue}Hovered` : 'hovered';
  if (state.xray) return state.anySelected ? 'ghost' : 'xray';
  return tissue ?? 'base';
}

/** Base, hovered and selected materials for one tissue colour. */
function tissueMaterials<K extends string>(key: K, color: string) {
  return {
    [key]: new MeshStandardMaterial({ color, roughness: 0.45, metalness: 0 }),
    [`${key}Hovered`]: new MeshStandardMaterial({
      color,
      roughness: 0.45,
      emissive: '#38bdf8',
      emissiveIntensity: 0.35,
    }),
    [`${key}Selected`]: new MeshStandardMaterial({
      color,
      roughness: 0.4,
      emissive: '#2dd4bf',
      emissiveIntensity: 0.45,
    }),
  } as Record<K | `${K}Hovered` | `${K}Selected`, MeshStandardMaterial>;
}

export function createMaterials(): MaterialSet {
  return {
    base: new MeshStandardMaterial({ color: BONE, roughness: 0.65, metalness: 0 }),
    hovered: new MeshStandardMaterial({
      color: BONE,
      roughness: 0.65,
      emissive: '#38bdf8',
      emissiveIntensity: 0.35,
    }),
    selected: new MeshStandardMaterial({
      color: BONE,
      roughness: 0.55,
      emissive: '#2dd4bf',
      emissiveIntensity: 0.45,
    }),
    // X-ray: faint but still above the 0.1 opacity pick threshold (SRS 3D-03).
    ghost: new MeshStandardMaterial({
      color: '#9db2c8',
      roughness: 0.9,
      transparent: true,
      opacity: 0.14,
      depthWrite: false,
    }),
    xray: new MeshStandardMaterial({
      color: '#c9d8e6',
      roughness: 0.9,
      transparent: true,
      opacity: 0.35,
      depthWrite: false,
    }),
    muscle: new MeshStandardMaterial({ color: MUSCLE, roughness: 0.55, metalness: 0 }),
    muscleHovered: new MeshStandardMaterial({
      color: MUSCLE,
      roughness: 0.55,
      emissive: '#38bdf8',
      emissiveIntensity: 0.35,
    }),
    muscleSelected: new MeshStandardMaterial({
      color: MUSCLE,
      roughness: 0.5,
      emissive: '#2dd4bf',
      emissiveIntensity: 0.45,
    }),
    organ: new MeshStandardMaterial({ color: ORGAN, roughness: 0.5, metalness: 0 }),
    organHovered: new MeshStandardMaterial({
      color: ORGAN,
      roughness: 0.5,
      emissive: '#38bdf8',
      emissiveIntensity: 0.35,
    }),
    organSelected: new MeshStandardMaterial({
      color: ORGAN,
      roughness: 0.45,
      emissive: '#2dd4bf',
      emissiveIntensity: 0.45,
    }),
    ...tissueMaterials('artery', ARTERY),
    ...tissueMaterials('vein', VEIN),
    landmark: new MeshStandardMaterial({
      color: LANDMARK,
      roughness: 0.4,
      emissive: LANDMARK,
      emissiveIntensity: 0.25,
    }),
    landmarkHovered: new MeshStandardMaterial({
      color: LANDMARK,
      roughness: 0.4,
      emissive: '#38bdf8',
      emissiveIntensity: 0.6,
    }),
    landmarkSelected: new MeshStandardMaterial({
      color: LANDMARK,
      roughness: 0.4,
      emissive: '#2dd4bf',
      emissiveIntensity: 0.8,
    }),
    unmapped: new MeshStandardMaterial({ color: '#6b819a', roughness: 0.9 }),
  };
}

export function disposeMaterials(set: MaterialSet): void {
  for (const m of Object.values(set)) m.dispose();
}
