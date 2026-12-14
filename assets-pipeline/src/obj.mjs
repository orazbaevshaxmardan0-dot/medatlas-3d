/**
 * Wavefront OBJ parser for single-object anatomy meshes (BodyParts3D style).
 * Supports v, vn, f (v, v/vt, v//vn, v/vt/vn, negative indices, polygons → fan).
 * Normals are not trusted from the file: they are recomputed after welding.
 */
export function parseObj(text) {
  const verts = [];
  const indices = [];

  const resolve = (token) => {
    const raw = Number.parseInt(token.split('/')[0], 10);
    if (!Number.isFinite(raw) || raw === 0) throw new Error(`OBJ: bad face index "${token}"`);
    const idx = raw > 0 ? raw - 1 : verts.length / 3 + raw;
    if (idx < 0 || idx >= verts.length / 3) throw new Error(`OBJ: face index out of range "${token}"`);
    return idx;
  };

  for (const line of text.split(/\r?\n/)) {
    const t = line.trim();
    if (t === '' || t.startsWith('#')) continue;
    const parts = t.split(/\s+/);
    if (parts[0] === 'v') {
      if (parts.length < 4) throw new Error(`OBJ: bad vertex line "${t}"`);
      for (let k = 1; k <= 3; k++) {
        const n = Number(parts[k]);
        if (!Number.isFinite(n)) throw new Error(`OBJ: bad vertex line "${t}"`);
        verts.push(n);
      }
    } else if (parts[0] === 'f') {
      const face = parts.slice(1).map(resolve);
      if (face.length < 3) throw new Error(`OBJ: face with < 3 vertices "${t}"`);
      for (let k = 1; k < face.length - 1; k++) indices.push(face[0], face[k], face[k + 1]);
    }
  }
  if (indices.length === 0) throw new Error('OBJ: no faces');
  return { positions: new Float32Array(verts), indices: new Uint32Array(indices) };
}
