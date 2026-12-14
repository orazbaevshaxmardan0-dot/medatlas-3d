#!/usr/bin/env node
/**
 * Draft the BodyParts3D mapping for the whole skeleton (every seed row, both sides).
 *
 *   node scripts/make-bp3d-skeleton-mapping.mjs \
 *     --element-parts source/bodyparts3d/download/isa_element_parts.txt \
 *     --out mappings/bodyparts3d_skeleton.csv
 *
 * Unlike make-bp3d-mapping.mjs (one region, one side, side by OBJ centroid), this uses the
 * concepts BodyParts3D itself names with a side ("left femur", "distal phalanx of right
 * thumb", "navicular bone of left foot"), so no geometry is read. Midline bones take the
 * concept's single file. The result is a DRAFT: a person checks it in the explorer.
 */
import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

import { parseCsv } from '../src/csv.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '../..');

/** Seed en_name (lower case) → BodyParts3D concept name, where they differ beyond case. */
export const NAME_OVERRIDES = {
  'scaphoid bone': 'scaphoid',
  'lunate bone': 'lunate',
  triquetrum: 'triquetral',
  'pisiform bone': 'pisiform',
  'trapezoid bone': 'trapezoid',
  'capitate bone': 'capitate',
  'hamate bone': 'hamate',
  'navicular bone': 'navicular bone of foot',
  'proximal phalanx of great toe': 'proximal phalanx of big toe',
  'distal phalanx of great toe': 'distal phalanx of big toe',
  'ethmoid bone': 'ethmoid',
  'manubrium of sternum': 'manubrium',
};

/**
 * BodyParts3D lists two hyoid files under one concept; FJ3201 is the one numbered with the
 * other skull bones (FJ3199 ethmoid, FJ3200 frontal). Checked in the explorer.
 */
export const FILE_OVERRIDES = { 'bone.hyoid': ['FJ3201'] };

/**
 * Bones taken from another licensed source, already aligned into the BodyParts3D frame by
 * scripts/align-to-reference.mjs (files in source/extra). BodyParts3D's sacrum includes the
 * coccyx, so the NIH 3D pair (3DPX-016830, CC BY 4.0) replaces it with two separate bones.
 */
export const EXTRA_FILES = {
  'bone.sacrum': { file: 'NIH3DPX016830_sacrum', fma: 'FMA16202' },
  'bone.coccyx': { file: 'NIH3DPX016830_coccyx', fma: 'FMA20229' },
};

const SIDE_WORD = { l: 'left', r: 'right' };

/** Candidate sided concept names, e.g. "left femur", "distal phalanx of left thumb". */
export function sidedNames(concept, side) {
  const w = SIDE_WORD[side];
  const out = [`${w} ${concept}`];
  const i = concept.lastIndexOf(' of ');
  if (i >= 0) out.push(`${concept.slice(0, i)} of ${w} ${concept.slice(i + 4)}`);
  return out;
}

export function parseElementParts(text) {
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

/** Mapping rows (CSV lines without header) and problems for the given seed rows. */
export function buildMapping(seed, parts, extra = EXTRA_FILES) {
  const rows = [];
  const problems = [];
  for (const s of seed) {
    const x = extra[s.code];
    if (x) {
      rows.push([x.file, x.fma, s.code, 'm', `${s.code}.m`].join(','));
      continue;
    }
    const en = s.en_name.toLowerCase();
    const concept = NAME_OVERRIDES[en] ?? en;
    const sides = s.bilateral === 'true' ? ['l', 'r'] : ['m'];
    for (const side of sides) {
      let entry;
      if (side === 'm') {
        entry = parts.get(concept);
      } else {
        const name = sidedNames(concept, side).find((n) => parts.has(n));
        entry = name ? parts.get(name) : undefined;
      }
      if (!entry) {
        problems.push(`${s.code} (${side}): concept "${concept}" not found`);
        continue;
      }
      const files = FILE_OVERRIDES[s.code] ?? entry.files;
      if (files.length !== 1) {
        problems.push(`${s.code} (${side}): expected one file, got ${files.join(' ')}`);
        continue;
      }
      rows.push([files[0], entry.fma, s.code, side, `${s.code}.${side}`].join(','));
    }
  }
  return { rows, problems };
}

async function main() {
  const { values } = parseArgs({
    options: {
      'element-parts': { type: 'string' },
      out: { type: 'string' },
      seed: {
        type: 'string',
        default: path.join(ROOT, 'backend/seeds/verified/limb_bones_draft.csv'),
      },
    },
  });
  for (const k of ['element-parts', 'out']) if (!values[k]) throw new Error(`--${k} is required`);
  const parts = parseElementParts(await readFile(values['element-parts'], 'utf8'));
  const seed = parseCsv(await readFile(values.seed, 'utf8'));
  const { rows, problems } = buildMapping(seed, parts);
  await writeFile(values.out, ['element_file_id,fma_id,structure_code,side,mesh_key', ...rows, ''].join('\n'));
  console.log(`wrote ${rows.length} meshes for ${seed.length} structures → ${values.out}`);
  for (const p of problems) console.error(`MISSING ${p}`);
  if (problems.length) process.exit(1);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((err) => {
    console.error(`ERROR ${err.message}`);
    process.exit(1);
  });
}
