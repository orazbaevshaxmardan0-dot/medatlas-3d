/**
 * Model validator (SRS AP-04). Pure function: returns errors/warnings, the CLI decides the exit code.
 *
 * @param {object} input
 * @param {string[]} input.glbMeshKeys        mesh-carrying node names in the GLB
 * @param {Record<string, {code: string, side: string}>} input.meshMap
 * @param {Set<string>} input.seedCodes       structure codes present in the seed CSV
 * @param {number} input.bytes                GLB file size
 * @param {number} input.maxBytes
 */
export function validateModel({ glbMeshKeys, meshMap, seedCodes, bytes, maxBytes }) {
  const errors = [];
  const warnings = [];
  const inGlb = new Set(glbMeshKeys);

  const dupes = glbMeshKeys.filter((k, i) => glbMeshKeys.indexOf(k) !== i);
  for (const k of new Set(dupes)) errors.push(`duplicate mesh name in GLB: ${k}`);

  for (const key of inGlb) {
    if (!(key in meshMap)) errors.push(`mesh "${key}" in GLB has no entry in mesh_map`);
  }
  for (const [key, entry] of Object.entries(meshMap)) {
    if (!inGlb.has(key)) errors.push(`mesh_map key "${key}" not found in GLB`);
    if (!seedCodes.has(entry.code)) errors.push(`structure "${entry.code}" (${key}) not in seed data`);
    if (!['l', 'r', 'm'].includes(entry.side)) errors.push(`mesh_map "${key}": side must be l, r or m`);
  }
  if (bytes > maxBytes) errors.push(`GLB is ${bytes} bytes, limit is ${maxBytes}`);
  if (bytes > maxBytes * 0.8 && bytes <= maxBytes) warnings.push(`GLB uses >80% of the size limit`);

  return { ok: errors.length === 0, errors, warnings };
}
