#!/usr/bin/env node
/**
 * Place a bone from another licensed source into the BodyParts3D frame.
 *
 *   node scripts/align-to-reference.mjs \
 *     --target-ref source/bodyparts3d/extracted/isa_BP3D_4.0_obj_99/FJ3393.obj \
 *     --bone source/nih3d/3DPX-016830/sacrum.obj --bone source/nih3d/3DPX-016830/coccyx.obj \
 *     --out-dir source/extra --prefix NIH3DPX016830_
 *
 * The source files are Blender OBJ exports (Y up); BodyParts3D is mm with Z up. All --bone
 * meshes together (by default; or --source-ref files) are registered onto the BodyParts3D
 * reference with a similarity ICP, trying both front/back signs and several pelvic tilts
 * as starting points and keeping the lowest symmetric distance. The one transform is
 * applied to every bone, each written as an OBJ in BodyParts3D convention.
 *
 * BodyParts3D's "sacrum" (FJ3393) includes the coccyx, so it is matched by the NIH 3D
 * sacrum + coccyx pair, and both replace it in the skeleton mapping. The report prints the
 * fit error; a person checks the result in the explorer before publishing.
 */
import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { parseArgs } from 'node:util';

import { applySimilarity, icp, meanDistance, rotationX, subsample } from '../src/align.mjs';
import { parseObj } from '../src/obj.mjs';

const { values } = parseArgs({
  options: {
    'source-ref': { type: 'string', multiple: true },
    'target-ref': { type: 'string' },
    bone: { type: 'string', multiple: true },
    'out-dir': { type: 'string' },
    prefix: { type: 'string', default: '' },
    'max-points': { type: 'string', default: '1500' },
  },
});

const toPoints = (positions) => {
  const pts = [];
  for (let i = 0; i < positions.length; i += 3) pts.push([positions[i], positions[i + 1], positions[i + 2]]);
  return pts;
};
const centroid = (pts) => [0, 1, 2].map((k) => pts.reduce((a, p) => a + p[k], 0) / pts.length);
const rms = (pts, c) =>
  Math.sqrt(pts.reduce((a, p) => a + (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 + (p[2] - c[2]) ** 2, 0) / pts.length);

/** Blender Y-up OBJ → Z-up (x, y, z) → (x, sign·z, y). */
const fromYUp = (sign) => (p) => [p[0], sign * p[2], p[1]];

async function main() {
  for (const k of ['target-ref', 'bone', 'out-dir']) if (!values[k]) throw new Error(`--${k} is required`);
  const max = Number(values['max-points']);
  const bones = [];
  for (const file of values.bone) bones.push({ file, mesh: parseObj(await readFile(file, 'utf8')) });
  const refFiles = values['source-ref'] ?? values.bone;
  const srcRefRaw = [];
  for (const file of refFiles) srcRefRaw.push(...toPoints(parseObj(await readFile(file, 'utf8')).positions));
  const target = toPoints(parseObj(await readFile(values['target-ref'], 'utf8')).positions);
  const dst = subsample(target, max);
  const tc = centroid(dst);
  const tr = rms(dst, tc);

  let best = null;
  for (const sign of [1, -1]) {
    const src = subsample(srcRefRaw.map(fromYUp(sign)), max);
    const sc = centroid(src);
    const s = tr / rms(src, sc);
    for (let deg = -90; deg <= 90; deg += 15) {
      const R = rotationX(deg);
      const rc = [0, 1, 2].map((r) => R[r][0] * sc[0] + R[r][1] * sc[1] + R[r][2] * sc[2]);
      const fit = icp(src, dst, { R, s, t: [0, 1, 2].map((k) => tc[k] - s * rc[k]) });
      // Symmetric distance: a one-way error would reward shrinking the source.
      const moved = src.map((p) => applySimilarity(fit.transform, p));
      const error = (meanDistance(moved, dst) + meanDistance(dst, moved)) / 2;
      if (!best || error < best.error) best = { transform: fit.transform, error, sign, deg };
    }
  }

  for (const { file, mesh } of bones) {
    const pts = toPoints(mesh.positions)
      .map(fromYUp(best.sign))
      .map((p) => applySimilarity(best.transform, p));
    const out = path.join(values['out-dir'], `${values.prefix}${path.basename(file)}`);
    const lines = [
      '# Aligned to the BodyParts3D frame by scripts/align-to-reference.mjs (mm, Z up)',
      `# source: ${file}; fit ${best.error.toFixed(2)} mm; scale ${best.transform.s.toFixed(3)}`,
      ...pts.map((p) => `v ${p[0].toFixed(4)} ${p[1].toFixed(4)} ${p[2].toFixed(4)}`),
    ];
    for (let i = 0; i < mesh.indices.length; i += 3) {
      lines.push(`f ${mesh.indices[i] + 1} ${mesh.indices[i + 1] + 1} ${mesh.indices[i + 2] + 1}`);
    }
    await writeFile(out, `${lines.join('\n')}\n`);
    console.log(`wrote ${out}`);
  }
  console.log(
    `symmetric fit ${best.error.toFixed(2)} mm (front sign ${best.sign}, start tilt ${best.deg}°), ` +
      `scale ${best.transform.s.toFixed(3)}`,
  );
}

main().catch((err) => {
  console.error(`ERROR ${err.message}`);
  process.exit(1);
});
