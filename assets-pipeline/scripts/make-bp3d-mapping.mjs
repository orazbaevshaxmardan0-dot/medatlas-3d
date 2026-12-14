#!/usr/bin/env node
/**
 * Draft a BodyParts3D mapping CSV for one region of the seed data.
 *
 *   node scripts/make-bp3d-mapping.mjs --region upper_limb --side r \
 *     --element-parts source/bodyparts3d/download/isa_element_parts.txt \
 *     --source source/bodyparts3d/obj --out mappings/bodyparts3d_upper_limb.csv
 *
 * For every seed row of the region it finds the BodyParts3D IS-A concept by English name
 * (seed en_name, lower-cased, with a few known spelling differences), takes the element
 * files of that concept (one per body side) and picks the requested side by the centroid X
 * of each OBJ, using a reference concept that BodyParts3D itself labels "right ...".
 * The result is a DRAFT: a person must check it in the explorer before publishing.
 */
import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

import { parseCsv } from '../src/csv.mjs';
import { parseObj } from '../src/obj.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '../..');

/** Seed en_name → BodyParts3D concept name, where they differ beyond case. */
const NAME_OVERRIDES = {
  'scaphoid bone': 'scaphoid',
  'lunate bone': 'lunate',
  triquetrum: 'triquetral',
  'pisiform bone': 'pisiform',
  'trapezoid bone': 'trapezoid',
  'capitate bone': 'capitate',
  'hamate bone': 'hamate',
};

/** Concept that BodyParts3D names with an explicit side; used to decide which X is "right". */
const SIDE_REFERENCE = { upper_limb: ['humerus', 'right humerus'] };

const { values } = parseArgs({
  options: {
    region: { type: 'string', default: 'upper_limb' },
    side: { type: 'string', default: 'r' },
    'element-parts': { type: 'string' },
    source: { type: 'string' },
    out: { type: 'string' },
    seed: { type: 'string', default: path.join(ROOT, 'backend/seeds/verified/limb_bones_draft.csv') },
  },
});

/** concept name → element file ids */
function parseElementParts(text) {
  const byName = new Map();
  for (const line of text.split(/\r?\n/).slice(1)) {
    const [fma, name, file] = line.split('\t');
    if (!fma || !name || !file) continue;
    const e = byName.get(name) ?? { fma, files: [] };
    e.files.push(file.trim());
    byName.set(name, e);
  }
  return byName;
}

async function centroidX(sourceDir, fileId) {
  const { positions } = parseObj(await readFile(path.join(sourceDir, `${fileId}.obj`), 'utf8'));
  let sum = 0;
  for (let i = 0; i < positions.length; i += 3) sum += positions[i];
  return sum / (positions.length / 3);
}

async function main() {
  for (const k of ['element-parts', 'source', 'out']) {
    if (!values[k]) throw new Error(`--${k} is required`);
  }
  if (!['l', 'r'].includes(values.side)) throw new Error('--side must be l or r');
  const parts = parseElementParts(await readFile(values['element-parts'], 'utf8'));
  const seed = parseCsv(await readFile(values.seed, 'utf8')).filter((r) => r.region === values.region);

  const [generic, sided] = SIDE_REFERENCE[values.region] ?? [];
  if (!generic) throw new Error(`no side reference for region ${values.region}`);
  const refPair = parts.get(generic)?.files ?? [];
  const refRight = parts.get(sided)?.files ?? [];
  if (refPair.length !== 2 || refRight.length !== 1) throw new Error('side reference concept not found');
  const xs = await Promise.all(refPair.map((f) => centroidX(values.source, f)));
  const midline = (xs[0] + xs[1]) / 2;
  const rightSign = Math.sign((await centroidX(values.source, refRight[0])) - midline);
  const wantSign = values.side === 'r' ? rightSign : -rightSign;

  const rows = [];
  const problems = [];
  for (const s of seed) {
    const en = s.en_name.toLowerCase();
    const concept = NAME_OVERRIDES[en] ?? en;
    const entry = parts.get(concept);
    if (!entry) {
      problems.push(`${s.code}: concept "${concept}" not found`);
      continue;
    }
    const picked = [];
    for (const f of entry.files) {
      if (Math.sign((await centroidX(values.source, f)) - midline) === wantSign) picked.push(f);
    }
    if (picked.length === 0) {
      problems.push(`${s.code}: no ${values.side} side file among ${entry.files.join(' ')}`);
      continue;
    }
    for (const f of picked) {
      rows.push([f, entry.fma, s.code, values.side, `${s.code}.${values.side}`].join(','));
    }
  }
  await writeFile(values.out, ['element_file_id,fma_id,structure_code,side,mesh_key', ...rows, ''].join('\n'));
  console.log(`wrote ${rows.length} rows for ${seed.length - problems.length}/${seed.length} structures → ${values.out}`);
  console.log(`side reference: midline x=${midline.toFixed(2)}, right sign=${rightSign}`);
  for (const p of problems) console.error(`MISSING ${p}`);
  if (problems.length) process.exit(1);
}

main().catch((err) => {
  console.error(`ERROR ${err.message}`);
  process.exit(1);
});
