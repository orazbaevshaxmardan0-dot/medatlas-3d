#!/usr/bin/env node
/**
 * Draft the BodyParts3D mapping for the blood vessels seed (ADR-069).
 *
 *   node scripts/make-bp3d-vessel-mapping.mjs \
 *     --element-parts source/bodyparts3d/download/isa_element_parts.txt \
 *     --source source/bodyparts3d/extracted/isa_BP3D_4.0_obj_99 \
 *     --out mappings/bodyparts3d_vessels.csv
 *
 * Same rules as the organs: paired vessels are "right/left <en_name>", checked against the OBJ
 * centroid; VESSEL_PARTS names the ones BodyParts3D files under another name. The brachial veins
 * are one concept for both sides (split by geometry).
 */
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { runMapping } from './make-bp3d-organ-mapping.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '../..');

export const VESSEL_PARTS = {
  'artery.aortic_arch': ['arch of aorta'],
  'artery.thoracic_aorta': ['descending thoracic aorta'],
  'artery.brachiocephalic_trunk': ['brachiocephalic artery'],
  'vein.brachial': ['brachial vein'],
};

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  runMapping(VESSEL_PARTS, path.join(ROOT, 'backend/seeds/verified/vessels_draft.csv'), 'vessels').catch((err) => {
    console.error(`ERROR ${err.message}`);
    process.exit(1);
  });
}
