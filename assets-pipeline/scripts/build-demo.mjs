#!/usr/bin/env node
/**
 * Build the SCHEMATIC demo model of the right upper limb (32 bones).
 *   npm run build:demo
 * Output: frontend/public/models/demo_upper_limb/v1/{lod0.glb, lod1.glb, manifest.json}
 */
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { parseCsv } from '../src/csv.mjs';
import { buildDemoUpperLimb, toPart } from '../src/demoGeometry.mjs';
import { buildDocument, createIO } from '../src/gltf.mjs';
import { structureFromSeed } from '../src/manifest.mjs';
import { publishModel } from '../src/publish.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const SEED = path.join(ROOT, 'backend/seeds/verified/limb_bones_draft.csv');
const OUT = path.join(ROOT, 'frontend/public/models/demo_upper_limb/v1');
const SIDE = 'r';

async function main() {
  const seed = parseCsv(await readFile(SEED, 'utf8'));
  const seedCodes = new Set(seed.map((r) => r.code));
  const upper = seed.filter((r) => r.region === 'upper_limb');

  const geometries = buildDemoUpperLimb();
  const missing = upper.filter((r) => !geometries.has(r.code)).map((r) => r.code);
  if (missing.length) throw new Error(`demo geometry missing for: ${missing.join(', ')}`);

  const parts = [];
  const meshMap = {};
  for (const row of upper) {
    const meshKey = `${row.code}.${SIDE}`;
    parts.push(toPart(meshKey, geometries.get(row.code)));
    meshMap[meshKey] = { code: row.code, side: SIDE };
  }

  const io = await createIO();
  await publishModel({
    io,
    doc: buildDocument(parts),
    outDir: OUT,
    modelCode: 'demo_upper_limb',
    version: '1',
    isDemo: true,
    license: {
      name: 'Project-internal procedural geometry',
      attribution: 'MedAtlas 3D schematic demo geometry — not anatomical data.',
      source: 'assets-pipeline/src/demoGeometry.mjs',
    },
    meshMap,
    structures: upper.map(structureFromSeed),
    seedCodes,
  });
}

main().catch((err) => {
  console.error(`ERROR ${err.message}`);
  process.exit(1);
});
