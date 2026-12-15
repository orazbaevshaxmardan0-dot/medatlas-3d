import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';

const run = promisify(execFile);
const SCRIPT = path.join(path.dirname(fileURLToPath(import.meta.url)), '../scripts/make-bp3d-mapping.mjs');

/** A tetrahedron centred at x (BodyParts3D: patient's right is −X). */
const tetra = (x) => `v ${x} 0 0\nv ${x + 1} 0 0\nv ${x} 1 0\nv ${x} 0 1\nf 1 2 3\nf 1 2 4\nf 1 3 4\nf 2 3 4\n`;

async function fixture(seedRows) {
  const dir = await mkdtemp(path.join(os.tmpdir(), 'ma-mapping-'));
  // humerus: FJ1 right (−X), FJ2 left; "right humerus" names FJ1 explicitly.
  // scaphoid (seed "Scaphoid bone" → BP3D "scaphoid"): FJ4 right, FJ3 left.
  const files = { FJ1: -200, FJ2: 200, FJ3: 150, FJ4: -150 };
  for (const [id, x] of Object.entries(files)) await writeFile(path.join(dir, `${id}.obj`), tetra(x));
  await writeFile(
    path.join(dir, 'parts.txt'),
    [
      'concept id\tname\telement file id',
      'FMA13303\thumerus\tFJ1',
      'FMA13303\thumerus\tFJ2',
      'FMA23130\tright humerus\tFJ1',
      'FMA23709\tscaphoid\tFJ3',
      'FMA23709\tscaphoid\tFJ4',
      '',
    ].join('\n'),
  );
  await writeFile(
    path.join(dir, 'seed.csv'),
    ['code,region,group,sort_order,latin_name,en_name', ...seedRows, ''].join('\n'),
  );
  const args = (side) => [
    SCRIPT,
    '--side',
    side,
    '--element-parts',
    path.join(dir, 'parts.txt'),
    '--source',
    dir,
    '--seed',
    path.join(dir, 'seed.csv'),
    '--out',
    path.join(dir, 'out.csv'),
  ];
  return { dir, args };
}

test('make-bp3d-mapping picks the requested side by centroid and maps names', async () => {
  const { dir, args } = await fixture([
    'bone.humerus,upper_limb,arm,3,Humerus,Humerus',
    'bone.scaphoid,upper_limb,carpus,6,Os scaphoideum,Scaphoid bone',
  ]);
  try {
    await run(process.execPath, args('r'));
    assert.deepEqual((await readFile(path.join(dir, 'out.csv'), 'utf8')).trim().split('\n'), [
      'element_file_id,fma_id,structure_code,side,mesh_key',
      'FJ1,FMA13303,bone.humerus,r,bone.humerus.r',
      'FJ4,FMA23709,bone.scaphoid,r,bone.scaphoid.r',
    ]);
    await run(process.execPath, args('l'));
    assert.match(await readFile(path.join(dir, 'out.csv'), 'utf8'), /FJ3,FMA23709,bone\.scaphoid,l,bone\.scaphoid\.l/);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('make-bp3d-mapping fails loudly on a structure it cannot find', async () => {
  const { dir, args } = await fixture([
    'bone.humerus,upper_limb,arm,3,Humerus,Humerus',
    'bone.lunate,upper_limb,carpus,7,Os lunatum,Lunate bone',
  ]);
  try {
    await assert.rejects(run(process.execPath, args('r')), (err) => {
      assert.match(err.stderr, /MISSING bone\.lunate: concept "lunate" not found/);
      return true;
    });
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});
