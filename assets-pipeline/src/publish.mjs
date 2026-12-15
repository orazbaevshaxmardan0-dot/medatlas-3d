/**
 * Shared final step: optimize → write lod0/lod1 → validate → write manifest.
 * Throws (non-zero exit in CLIs) when validation fails, before anything is written.
 */
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

import { inspectGlb, optimizeLods, sha256 } from './gltf.mjs';
import { buildManifest } from './manifest.mjs';
import { validateModel } from './validate.mjs';

export const DEFAULT_MAX_BYTES = 15 * 1024 * 1024; // SRS NFR: model ≤ 15 MB per LOD0

export async function publishModel({
  io,
  doc,
  outDir,
  modelCode,
  version,
  isDemo,
  license,
  meshMap,
  structures,
  seedCodes,
  maxBytes = DEFAULT_MAX_BYTES,
  lod0MaxTriangles,
  log = console.log,
}) {
  const { lod0, lod1 } = await optimizeLods(io, doc, lod0MaxTriangles ? { lod0MaxTriangles } : {});
  const info0 = await inspectGlb(io, lod0);
  const info1 = await inspectGlb(io, lod1);

  for (const [name, bytes, info] of [
    ['lod0', lod0, info0],
    ['lod1', lod1, info1],
  ]) {
    const result = validateModel({
      glbMeshKeys: info.meshes.map((m) => m.meshKey),
      meshMap,
      seedCodes,
      bytes: bytes.byteLength,
      maxBytes,
    });
    for (const w of result.warnings) log(`WARN  ${name}: ${w}`);
    if (!result.ok) {
      throw new Error(`validation failed for ${name}:\n  - ${result.errors.join('\n  - ')}`);
    }
  }

  await mkdir(outDir, { recursive: true });
  await writeFile(path.join(outDir, 'lod0.glb'), lod0);
  await writeFile(path.join(outDir, 'lod1.glb'), lod1);

  const files = [
    { lod: 0, url: 'lod0.glb', bytes: lod0.byteLength, sha256: sha256(lod0), triangles: info0.triangles },
    { lod: 1, url: 'lod1.glb', bytes: lod1.byteLength, sha256: sha256(lod1), triangles: info1.triangles },
  ];
  const manifest = buildManifest({ modelCode, version, isDemo, license, files, meshMap, structures });
  await writeFile(path.join(outDir, 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');

  log(`OK    ${modelCode}@${version}: ${info0.meshes.length} meshes`);
  log(
    `      lod0 ${files[0].bytes} B, ${files[0].triangles} tris | lod1 ${files[1].bytes} B, ${files[1].triangles} tris`,
  );
  return manifest;
}
