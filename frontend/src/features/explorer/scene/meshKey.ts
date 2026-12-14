import type { Object3D } from 'three';

/**
 * GLTFLoader sanitizes node names ("bone.humerus.r" → "bonehumerusr") but keeps the
 * original glTF node name in userData.name. mesh_key always means the original name.
 */
export function meshKeyOf(obj: Object3D): string {
  const original: unknown = obj.userData['name'];
  return typeof original === 'string' && original !== '' ? original : obj.name;
}
