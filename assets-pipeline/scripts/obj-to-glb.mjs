#!/usr/bin/env node
/**
 * Convert licensed source OBJ files (e.g. BodyParts3D) into an optimized, validated model.
 *
 *   node scripts/obj-to-glb.mjs --mapping mappings/bodyparts3d_upper_limb.csv \
 *     --source source/bodyparts3d --model upper_limb --version 1 \
 *     [--scale 0.001] [--z-up] [--out output] [--license-name ...] [--attribution ...]
 *
 * Output: <out>/<model>/<version>/{lod0.glb, lod1.glb, manifest.json}
 * NOTE: source units and up-axis of BodyParts3D are to be confirmed on the real files
 * (open item in PROJECT_STATUS); pass --scale / --z-up accordingly.
 */
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

import { parseCsv } from '../src/csv.mjs';
import { buildDocument, createIO } from '../src/gltf.mjs';
import { buildLandmarks } from '../src/landmarks.mjs';
import { structureFromSeed } from '../src/manifest.mjs';
import { loadParts } from '../src/objModel.mjs';
import { publishModel } from '../src/publish.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '../..');

const { values } = parseArgs({
  options: {
    mapping: { type: 'string', multiple: true },
    source: { type: 'string' },
    'extra-source': { type: 'string', multiple: true },
    model: { type: 'string' },
    version: { type: 'string', default: '1' },
    out: { type: 'string', default: path.join(HERE, '../output') },
    seed: {
      type: 'string',
      multiple: true,
      default: [
        path.join(ROOT, 'backend/seeds/verified/limb_bones_draft.csv'),
        path.join(ROOT, 'backend/seeds/verified/muscles_draft.csv'),
      ],
    },
    scale: { type: 'string', default: '0.001' },
    'z-up': { type: 'boolean', default: false },
    // Per-mesh triangle cap for LOD0 (ADR-066); unset keeps every mesh at full detail.
    'lod0-max-triangles': { type: 'string' },
    // Landmark seed CSV (ADR-067): marker meshes placed by rule on the model's bones.
    landmarks: { type: 'string' },
    'license-name': { type: 'string', default: 'CC BY 4.0' },
    attribution: {
      type: 'string',
      default: 'BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International',
    },
  },
});

async function main() {
  for (const k of ['mapping', 'source', 'model']) {
    if (!values[k]) throw new Error(`--${k} is required`);
  }
  if (!/^[a-z0-9_]+$/.test(values.model)) throw new Error('--model must be snake_case');
  const scale = Number(values.scale);
  if (!(scale > 0)) throw new Error('--scale must be a positive number');

  // Several mappings/seeds make one model (e.g. skeleton + muscles).
  const rows = [];
  for (const m of values.mapping) rows.push(...parseCsv(await readFile(m, 'utf8')));
  const seed = [];
  for (const p of values.seed) seed.push(...parseCsv(await readFile(p, 'utf8')));
  const seedCodes = new Set(seed.map((r) => r.code));
  const { parts, meshMap } = await loadParts({
    rows,
    sourceDir: values.source,
    extraSourceDirs: values['extra-source'] ?? [],
    scale,
    zUp: values['z-up'],
  });
  if (values.landmarks) {
    const rows = parseCsv(await readFile(values.landmarks, 'utf8'));
    const lm = buildLandmarks(parts, rows);
    parts.push(...lm.parts);
    Object.assign(meshMap, lm.meshMap);
    seed.push(...rows);
    for (const r of rows) seedCodes.add(r.code);
    console.log(
      `landmarks: ${lm.parts.length} markers${lm.skipped.length ? `, bone not in model: ${lm.skipped.join(' ')}` : ''}`,
    );
  }
  const usedCodes = new Set(Object.values(meshMap).map((m) => m.code));

  const io = await createIO();
  await publishModel({
    ...(values['lod0-max-triangles'] && { lod0MaxTriangles: Number(values['lod0-max-triangles']) }),
    io,
    doc: buildDocument(parts),
    outDir: path.join(values.out, values.model, values.version),
    modelCode: values.model,
    version: values.version,
    isDemo: false,
    license: { name: values['license-name'], attribution: values.attribution, source: values.mapping.join(' + ') },
    meshMap,
    structures: seed.filter((r) => usedCodes.has(r.code)).map(structureFromSeed),
    seedCodes,
  });
}

main().catch((err) => {
  console.error(`ERROR ${err.message}`);
  process.exit(1);
});
