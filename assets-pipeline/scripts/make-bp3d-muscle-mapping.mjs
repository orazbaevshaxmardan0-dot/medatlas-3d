#!/usr/bin/env node
/**
 * Draft the BodyParts3D mapping for the muscles seed (both sides).
 *
 *   node scripts/make-bp3d-muscle-mapping.mjs \
 *     --element-parts source/bodyparts3d/download/isa_element_parts.txt \
 *     --source source/bodyparts3d/extracted/isa_BP3D_4.0_obj_99 \
 *     --out mappings/bodyparts3d_muscles.csv
 *
 * BodyParts3D gives several muscles only as parts ("clavicular part of right deltoid", "long
 * head of right biceps brachii", "set of lumbricals of right hand"); PARTS lists them and the
 * parts become one mesh. The side comes from the concept name, and every file is also checked
 * against its OBJ centroid (BodyParts3D: −X is the body's right), because a few concepts name
 * the side of a file differently. The result is a DRAFT: a person checks it in the explorer.
 */
import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

import { parseCsv } from '../src/csv.mjs';
import { parseObj } from '../src/obj.mjs';
import { parseElementParts } from './make-bp3d-skeleton-mapping.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '../..');

/** Right-side concept names per seed code, where the muscle is not "right <en_name>". */
export const PARTS = {
  'muscle.trapezius': [
    'descending part of right trapezius',
    'transverse part of right trapezius',
    'ascending part of right trapezius',
  ],
  'muscle.pectoralis_major': [
    'clavicular part of right pectoralis major',
    'sternocostal part of right pectoralis major',
    'abdominal part of right pectoralis major',
  ],
  'muscle.deltoid': [
    'clavicular part of right deltoid',
    'acromial part of right deltoid',
    'spinal part of right deltoid',
  ],
  'muscle.infraspinatus': ['right infraspinatus muscle'],
  'muscle.biceps_brachii': ['long head of right biceps brachii', 'short head of right biceps brachii'],
  'muscle.triceps_brachii': [
    'long head of right triceps brachii',
    'lateral head of right triceps brachii',
    'medial head of right triceps brachii',
  ],
  'muscle.pronator_teres': ['humeral head of right pronator teres', 'ulnar head of right pronator teres'],
  'muscle.flexor_carpi_ulnaris': [
    'humeral head of right flexor carpi ulnaris',
    'ulnar head of right flexor carpi ulnaris',
  ],
  // BodyParts3D: whole-muscle file + a separate superficial head (FJ1514); the whole-muscle
  // concept names its sides the other way round (caught by the centroid check).
  'muscle.flexor_pollicis_brevis': ['right flexor pollicis brevis', 'superficial head of right flexor pollicis brevis'],
  'muscle.adductor_pollicis': ['oblique head of right adductor pollicis', 'transverse head of right adductor pollicis'],
  'muscle.abductor_digiti_minimi_hand': ['abductor digiti minimi of right hand'],
  'muscle.flexor_digiti_minimi_brevis_hand': ['flexor digiti minimi brevis of right hand'],
  'muscle.opponens_digiti_minimi': ['opponens digiti minimi of right hand'],
  'muscle.lumbricals_hand': ['set of lumbricals of right hand'],
  'muscle.dorsal_interossei_hand': ['set of dorsal interossei of right hand'],
  'muscle.palmar_interossei': ['set of palmar interossei of right hand'],
  // Lower limb. Adductor minimus is the upper part of adductor magnus (one structure here).
  'muscle.adductor_magnus': ['right adductor magnus', 'right adductor minimus'],
  'muscle.biceps_femoris': ['long head of right biceps femoris', 'short head of right biceps femoris'],
  'muscle.gastrocnemius': ['medial head of right gastrocnemius', 'lateral head of right gastrocnemius'],
  'muscle.flexor_hallucis_brevis': [
    'medial head of right flexor hallucis brevis',
    'lateral head of right flexor hallucis brevis',
  ],
  'muscle.adductor_hallucis': ['oblique head of right adductor hallucis', 'transverse head of right adductor hallucis'],
  'muscle.quadratus_plantae': ['right flexor accessorius'],
  'muscle.abductor_digiti_minimi_foot': ['abductor digiti minimi of right foot'],
  'muscle.flexor_digiti_minimi_brevis_foot': ['flexor digiti minimi brevis of right foot'],
  'muscle.lumbricals_foot': [
    'first lumbrical of right foot',
    'second lumbrical of right foot',
    'third lumbrical of right foot',
    'fourth lumbrical of right foot',
  ],
  // Trunk, head and neck (ADR-066). Erector spinae parts are grouped per column; the
  // intercostals are one BodyParts3D concept for both sides (split by geometry).
  'muscle.iliocostalis': ['right iliocostalis cervicis', 'right iliocostalis thoracis', 'right iliocostalis lumborum'],
  'muscle.longissimus': ['right longissimus capitis', 'right longissimus cervicis', 'right longissimus thoracis'],
  'muscle.semispinalis': ['right semispinalis capitis', 'right semispinalis cervicis', 'right semispinalis thoracis'],
  'muscle.external_intercostals': ['external intercostal muscle'],
  'muscle.internal_intercostals': ['internal intercostal muscle'],
  'muscle.innermost_intercostals': ['innermost intercostal muscle'],
  'muscle.plantar_interossei': [
    'first plantar interosseous of right foot',
    'second plantar interosseous of right foot',
    'third plantar interosseous of right foot',
  ],
};

const SIDE_WORD = { l: 'left', r: 'right' };

/** Unpaired muscles (bilateral=false, e.g. the diaphragm) are one mesh with side "m". */
export function sidesOf(row) {
  return row.bilateral === 'false' ? ['m'] : ['l', 'r'];
}

/**
 * Concept names for one side: the PARTS entry (or "right <en_name>") with the side word swapped.
 * Unpaired rows use the plain name. A PARTS name without a side word (e.g. "external intercostal
 * muscle", which BodyParts3D files under one name for both sides) is shared by both sides.
 */
export function conceptsFor(row, side, table = PARTS) {
  const own = table[row.code];
  // An entry may name each side's concepts itself ({ l: [...], r: [...] }) when they differ.
  if (own && !Array.isArray(own)) return own[side] ?? [];
  if (side === 'm') return own ?? [row.en_name.toLowerCase()];
  const right = table[row.code] ?? [`right ${row.en_name.toLowerCase()}`];
  return right.map((n) => n.replace(/\bright\b/, SIDE_WORD[side]));
}

const SIDED = /\b(right|left)\b/;

/**
 * Files per mesh (code + side) from the concept names. `sideOf(file)` returns 'l' | 'r' from
 * geometry; a file is put on the side its geometry says, so a misnamed concept cannot swap it.
 */
export function buildMapping(seed, parts, sideOf, table = PARTS) {
  const rows = [];
  const problems = [];
  for (const s of seed) {
    const sides = sidesOf(s);
    const byside = { l: new Map(), r: new Map(), m: new Map() };
    for (const side of sides) {
      for (const concept of conceptsFor(s, side, table)) {
        const entry = parts.get(concept);
        if (!entry) {
          problems.push(`${s.code} (${side}): concept "${concept}" not found`);
          continue;
        }
        for (const f of entry.files) {
          if (side === 'm') {
            byside.m.set(f, entry.fma);
            continue;
          }
          const actual = sideOf(f);
          // A shared (unsided) concept lists both sides' files: keep only this side's.
          if (!SIDED.test(concept) && actual !== side) continue;
          if (actual !== side) problems.push(`${s.code}: ${f} named ${side} but lies on ${actual}`);
          byside[actual].set(f, entry.fma);
        }
      }
    }
    for (const side of sides) {
      if (byside[side].size === 0) {
        problems.push(`${s.code} (${side}): no files`);
        continue;
      }
      for (const [f, fma] of byside[side]) rows.push([f, fma, s.code, side, `${s.code}.${side}`].join(','));
    }
  }
  return { rows, problems };
}

/** −X is the body's right in BodyParts3D (confirmed 2026-12-10). */
export function sideFromCentroidX(x) {
  return x < 0 ? 'r' : 'l';
}

async function main() {
  const { values } = parseArgs({
    options: {
      'element-parts': { type: 'string' },
      source: { type: 'string' },
      out: { type: 'string' },
      seed: { type: 'string', default: path.join(ROOT, 'backend/seeds/verified/muscles_draft.csv') },
    },
  });
  for (const k of ['element-parts', 'source', 'out']) if (!values[k]) throw new Error(`--${k} is required`);
  const parts = parseElementParts(await readFile(values['element-parts'], 'utf8'));
  const seed = parseCsv(await readFile(values.seed, 'utf8'));
  const cache = new Map();
  for (const s of seed) {
    for (const side of ['l', 'r']) {
      for (const c of conceptsFor(s, side)) {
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
  const { rows, problems } = buildMapping(seed, parts, (f) => cache.get(f));
  await writeFile(values.out, ['element_file_id,fma_id,structure_code,side,mesh_key', ...rows, ''].join('\n'));
  console.log(`wrote ${rows.length} files for ${seed.length} muscles → ${values.out}`);
  for (const p of problems) console.error(`PROBLEM ${p}`);
  // A side mismatch is reported but resolved by geometry; anything else is fatal.
  if (problems.some((p) => !p.includes(' but lies on '))) process.exit(1);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((err) => {
    console.error(`ERROR ${err.message}`);
    process.exit(1);
  });
}
