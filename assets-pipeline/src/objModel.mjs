/**
 * Real-model path (SRS AP-01/02): mapping CSV + source OBJ files → parts for buildDocument().
 * Node replaces the Blender step of AP-02 for import/naming/orientation/merging (ADR-023);
 * Blender stays optional for manual inspection.
 */
import { readFile } from 'node:fs/promises';
import path from 'node:path';

import { parseObj } from './obj.mjs';

const REQUIRED = ['element_file_id', 'fma_id', 'structure_code', 'side', 'mesh_key'];

export function checkMappingRows(rows) {
  if (rows.length === 0) throw new Error('mapping CSV has no rows');
  const missing = REQUIRED.filter((k) => !(k in rows[0]));
  if (missing.length) throw new Error(`mapping CSV missing columns: ${missing.join(', ')}`);
  const keyToCode = new Map();
  for (const [i, r] of rows.entries()) {
    for (const k of REQUIRED) {
      if (!r[k]) throw new Error(`mapping row ${i + 2}: empty ${k}`);
    }
    const prev = keyToCode.get(r.mesh_key);
    if (prev && prev !== `${r.structure_code}|${r.side}`) {
      throw new Error(`mapping row ${i + 2}: mesh_key ${r.mesh_key} maps to two structures`);
    }
    keyToCode.set(r.mesh_key, `${r.structure_code}|${r.side}`);
  }
}

/**
 * Convert source coordinates into the platform convention (SRS 3D-06: +Y up, +Z anterior, meters).
 * @param {Float32Array} positions
 * @param {{scale: number, zUp: boolean}} opts
 */
export function transformPositions(positions, { scale, zUp }) {
  const out = new Float32Array(positions.length);
  for (let i = 0; i < positions.length; i += 3) {
    const x = positions[i] * scale;
    const y = positions[i + 1] * scale;
    const z = positions[i + 2] * scale;
    if (zUp) {
      // Z-up → Y-up: rotate -90° about X. (x, y, z) → (x, z, -y)
      out[i] = x;
      out[i + 1] = z;
      out[i + 2] = -y;
    } else {
      out[i] = x;
      out[i + 1] = y;
      out[i + 2] = z;
    }
  }
  return out;
}

/** Concatenate several meshes into one (several OBJ elements can form one structure). */
export function concatMeshes(meshes) {
  const vCount = meshes.reduce((s, m) => s + m.positions.length, 0);
  const iCount = meshes.reduce((s, m) => s + m.indices.length, 0);
  const positions = new Float32Array(vCount);
  const indices = new Uint32Array(iCount);
  let vo = 0;
  let io = 0;
  for (const m of meshes) {
    positions.set(m.positions, vo);
    const base = vo / 3;
    for (let k = 0; k < m.indices.length; k++) indices[io + k] = m.indices[k] + base;
    vo += m.positions.length;
    io += m.indices.length;
  }
  return { positions, indices };
}

/** Load all OBJ files referenced by the mapping, grouped by mesh_key. */
export async function loadParts({ rows, sourceDir, extraSourceDirs = [], scale, zUp }) {
  checkMappingRows(rows);
  const byKey = new Map();
  for (const r of rows) {
    let text;
    for (const dir of [sourceDir, ...extraSourceDirs]) {
      try {
        text = await readFile(path.join(dir, `${r.element_file_id}.obj`), 'utf8');
        break;
      } catch {
        // try the next directory
      }
    }
    if (text === undefined) {
      throw new Error(`source OBJ not found: ${path.join(sourceDir, `${r.element_file_id}.obj`)}`);
    }
    const mesh = parseObj(text);
    mesh.positions = transformPositions(mesh.positions, { scale, zUp });
    if (!byKey.has(r.mesh_key)) byKey.set(r.mesh_key, { code: r.structure_code, side: r.side, meshes: [] });
    byKey.get(r.mesh_key).meshes.push(mesh);
  }
  const parts = [];
  const meshMap = {};
  for (const [meshKey, v] of byKey) {
    parts.push({ meshKey, ...concatMeshes(v.meshes) });
    meshMap[meshKey] = { code: v.code, side: v.side };
  }
  return { parts, meshMap };
}
