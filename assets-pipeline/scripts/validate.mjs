#!/usr/bin/env node
/**
 * Re-validate a published model directory (SRS AP-04). Exit code 1 on any error.
 *   node scripts/validate.mjs <model-dir> [--seed path/to/seed.csv] [--max-bytes N]
 */
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

import { parseCsv } from '../src/csv.mjs';
import { createIO, inspectGlb, sha256 } from '../src/gltf.mjs';
import { DEFAULT_MAX_BYTES } from '../src/publish.mjs';
import { validateModel } from '../src/validate.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');

const { values, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    seed: { type: 'string', default: path.join(ROOT, 'backend/seeds/verified/limb_bones_draft.csv') },
    'max-bytes': { type: 'string', default: String(DEFAULT_MAX_BYTES) },
  },
});

async function main() {
  const dir = positionals[0];
  if (!dir) throw new Error('usage: validate.mjs <model-dir>');
  const manifest = JSON.parse(await readFile(path.join(dir, 'manifest.json'), 'utf8'));
  const seedCodes = new Set(parseCsv(await readFile(values.seed, 'utf8')).map((r) => r.code));
  const io = await createIO();

  let failed = false;
  for (const file of manifest.files) {
    const bytes = new Uint8Array(await readFile(path.join(dir, file.url)));
    const info = await inspectGlb(io, bytes);
    const result = validateModel({
      glbMeshKeys: info.meshes.map((m) => m.meshKey),
      meshMap: manifest.mesh_map,
      seedCodes,
      bytes: bytes.byteLength,
      maxBytes: Number(values['max-bytes']),
    });
    if (sha256(bytes) !== file.sha256) result.errors.push('sha256 does not match manifest');
    if (info.triangles !== file.triangles) result.errors.push('triangle count does not match manifest');

    console.log(`${result.errors.length ? 'FAIL' : 'OK  '}  ${file.url}: ${info.meshes.length} meshes, ${info.triangles} tris, ${bytes.byteLength} B`);
    for (const w of result.warnings) console.log(`      warn: ${w}`);
    for (const e of result.errors) console.log(`      error: ${e}`);
    if (result.errors.length) failed = true;
  }
  if (failed) process.exit(1);
}

main().catch((err) => {
  console.error(`ERROR ${err.message}`);
  process.exit(1);
});
