#!/usr/bin/env node
/**
 * Draft the BodyParts3D mapping for the internal organs seed (ADR-068).
 *
 *   node scripts/make-bp3d-organ-mapping.mjs \
 *     --element-parts source/bodyparts3d/download/isa_element_parts.txt \
 *     --source source/bodyparts3d/extracted/isa_BP3D_4.0_obj_99 \
 *     --out mappings/bodyparts3d_organs.csv
 *
 * The is-a list files several organs only as parts: the heart as its chamber walls, the liver
 * as its hepatovenous (Couinaud) segments, the jejunum and ileum as many short pieces. ORGAN_PARTS
 * lists them and the parts become one mesh. Paired organs ("right kidney") follow the muscle rules:
 * the side comes from the concept name and is checked against the OBJ centroid.
 * BodyParts3D 4.0 has no lung parenchyma, brain as a whole, sigmoid colon or caecum.
 */
import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

import { parseCsv } from '../src/csv.mjs';
import { parseObj } from '../src/obj.mjs';
import { buildMapping, conceptsFor, sideFromCentroidX } from './make-bp3d-muscle-mapping.mjs';
import { parseElementParts } from './make-bp3d-skeleton-mapping.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '../..');

const parts3 = (organ) => ['proximal', 'middle', 'distal'].map((p) => `${p} part of ${organ}`);

/** Concept names per seed code, where the organ is not "<en_name>" or "right <en_name>". */
export const ORGAN_PARTS = {
  'organ.heart': ['wall of ventricle', 'wall of left atrium', 'wall of right atrium'],
  // BodyParts3D names the two sides differently.
  'organ.main_bronchus': { r: ['right main bronchus proper'], l: ['left main bronchus'] },
  'organ.thymus': ['right lobe of thymus', 'left lobe of thymus'],
  'organ.liver': [
    'caudate lobe of liver',
    ...['ii', 'iii', 'iv', 'v', 'vi', 'vii', 'viii', 'ix'].map((n) => `hepatovenous segment ${n}`),
  ],
  'organ.jejunum': parts3('jejunum'),
  'organ.ileum': [...parts3('ileum'), 'ileocecal junction'],
};

async function main() {
  const { values } = parseArgs({
    options: {
      'element-parts': { type: 'string' },
      source: { type: 'string' },
      out: { type: 'string' },
      seed: { type: 'string', default: path.join(ROOT, 'backend/seeds/verified/organs_draft.csv') },
    },
  });
  for (const k of ['element-parts', 'source', 'out']) if (!values[k]) throw new Error(`--${k} is required`);
  const parts = parseElementParts(await readFile(values['element-parts'], 'utf8'));
  const seed = parseCsv(await readFile(values.seed, 'utf8'));
  const cache = new Map();
  for (const s of seed) {
    for (const side of ['l', 'r']) {
      for (const c of conceptsFor(s, side, ORGAN_PARTS)) {
        for (const f of parts.get(c)?.files ?? []) {
          if (cache.has(f)) continue;
          const { positions } = parseObj(await readFile(path.join(values.source, `${f}.obj`), 'utf8'));
          let x = 0;
          for (let i = 0; i < positions.length; i += 3) x += positions[i];
          cache.set(f, sideFromCentroidX(x / (positions.length / 3)));
        }
      }
    }
  }
  const { rows, problems } = buildMapping(seed, parts, (f) => cache.get(f), ORGAN_PARTS);
  await writeFile(values.out, ['element_file_id,fma_id,structure_code,side,mesh_key', ...rows, ''].join('\n'));
  console.log(`wrote ${rows.length} files for ${seed.length} organs → ${values.out}`);
  for (const p of problems) console.error(`PROBLEM ${p}`);
  if (problems.some((p) => !p.includes(' but lies on '))) process.exit(1);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((err) => {
    console.error(`ERROR ${err.message}`);
    process.exit(1);
  });
}
