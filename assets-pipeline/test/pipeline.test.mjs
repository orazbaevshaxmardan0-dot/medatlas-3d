import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';

import { buildDemoUpperLimb } from '../src/demoGeometry.mjs';
import { buildDocument, createIO, inspectGlb, optimizeLods } from '../src/gltf.mjs';

const run = promisify(execFile);
const HERE = path.dirname(fileURLToPath(import.meta.url));
const SCRIPTS = path.join(HERE, '../scripts');

const TETRA = 'v 0 0 0\nv 100 0 0\nv 0 100 0\nv 0 0 100\nf 1 3 2\nf 1 2 4\nf 1 4 3\nf 2 3 4\n';

test('demo geometry covers all 32 upper limb structures', () => {
  assert.equal(buildDemoUpperLimb().size, 32);
});

test('optimizeLods keeps mesh names and produces meshopt-compressed GLBs', async () => {
  const io = await createIO();
  const geo = buildDemoUpperLimb().get('bone.humerus');
  const doc = buildDocument([
    {
      meshKey: 'bone.humerus.r',
      positions: new Float32Array(geo.getAttribute('position').array),
      indices: new Uint32Array(geo.getIndex().array),
    },
  ]);
  const { lod0, lod1 } = await optimizeLods(io, doc);
  const i0 = await inspectGlb(io, lod0);
  const i1 = await inspectGlb(io, lod1);
  assert.deepEqual(
    i0.meshes.map((m) => m.meshKey),
    ['bone.humerus.r'],
  );
  assert.ok(i1.triangles < i0.triangles, 'LOD1 has fewer triangles');
  const json = new TextDecoder().decode(
    lod0.slice(20, 20 + new DataView(lod0.buffer, lod0.byteOffset).getUint32(12, true)),
  );
  assert.match(json, /EXT_meshopt_compression/);
});

test('lod0MaxTriangles caps only meshes above the limit (ADR-066)', async () => {
  const io = await createIO();
  const geo = buildDemoUpperLimb().get('bone.humerus');
  const mesh = (meshKey) => ({
    meshKey,
    positions: new Float32Array(geo.getAttribute('position').array),
    indices: new Uint32Array(geo.getIndex().array),
  });
  const full = await inspectGlb(io, (await optimizeLods(io, buildDocument([mesh('a.r')]))).lod0);
  const capAt = Math.floor(full.triangles / 2);
  const { lod0 } = await optimizeLods(io, buildDocument([mesh('a.r')]), { lod0MaxTriangles: capAt });
  const capped = await inspectGlb(io, lod0);
  assert.ok(capped.triangles < full.triangles, 'dense mesh simplified');
  const { lod0: untouched } = await optimizeLods(io, buildDocument([mesh('a.r')]), {
    lod0MaxTriangles: full.triangles,
  });
  assert.equal((await inspectGlb(io, untouched)).triangles, full.triangles);
});

test('obj-to-glb CLI: two OBJ elements merged into one mesh_key, then validated', async () => {
  const dir = await mkdtemp(path.join(os.tmpdir(), 'ma-pipeline-'));
  try {
    const src = path.join(dir, 'src');
    const out = path.join(dir, 'out');
    await run(process.execPath, ['-e', `require('fs').mkdirSync(${JSON.stringify(src)})`]);
    await writeFile(path.join(src, 'FJ1.obj'), TETRA);
    await writeFile(path.join(src, 'FJ2.obj'), TETRA);
    await writeFile(path.join(src, 'FJ3.obj'), TETRA);
    const mapping = path.join(dir, 'map.csv');
    await writeFile(
      mapping,
      [
        'element_file_id,fma_id,structure_code,side,mesh_key',
        'FJ1,13321,bone.humerus,r,bone.humerus.r',
        'FJ2,13321,bone.humerus,r,bone.humerus.r',
        'FJ3,23463,bone.radius,r,bone.radius.r',
      ].join('\n'),
    );
    await run(process.execPath, [
      path.join(SCRIPTS, 'obj-to-glb.mjs'),
      '--mapping',
      mapping,
      '--source',
      src,
      '--model',
      'test_limb',
      '--out',
      out,
      '--z-up',
    ]);
    const modelDir = path.join(out, 'test_limb', '1');
    const manifest = JSON.parse(await readFile(path.join(modelDir, 'manifest.json'), 'utf8'));
    assert.equal(manifest.is_demo, false);
    assert.deepEqual(Object.keys(manifest.mesh_map).sort(), ['bone.humerus.r', 'bone.radius.r']);
    assert.deepEqual(manifest.structures.map((s) => s.code).sort(), ['bone.humerus', 'bone.radius']);
    assert.match(manifest.license.attribution, /BodyParts3D/);
    assert.equal(manifest.files[0].triangles, 12); // 2 tetrahedra merged (8) + 1 (4)

    const { stdout } = await run(process.execPath, [path.join(SCRIPTS, 'validate.mjs'), modelDir]);
    assert.match(stdout, /^OK +lod0\.glb: 2 meshes/m);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('obj-to-glb CLI fails (non-zero) when a structure is not in seed data', async () => {
  const dir = await mkdtemp(path.join(os.tmpdir(), 'ma-pipeline-'));
  try {
    await writeFile(path.join(dir, 'FJ9.obj'), TETRA);
    const mapping = path.join(dir, 'map.csv');
    await writeFile(
      mapping,
      'element_file_id,fma_id,structure_code,side,mesh_key\nFJ9,1,bone.not_real,r,bone.not_real.r\n',
    );
    await assert.rejects(
      run(process.execPath, [
        path.join(SCRIPTS, 'obj-to-glb.mjs'),
        '--mapping',
        mapping,
        '--source',
        dir,
        '--model',
        'bad',
        '--out',
        path.join(dir, 'out'),
      ]),
      (err) => err.code === 1 && /not in seed data/.test(err.stderr),
    );
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('validate CLI detects a tampered GLB', async () => {
  const dir = await mkdtemp(path.join(os.tmpdir(), 'ma-pipeline-'));
  try {
    const demo = path.join(HERE, '../../frontend/public/models/demo_upper_limb/v1');
    const manifest = JSON.parse(await readFile(path.join(demo, 'manifest.json'), 'utf8'));
    manifest.files[0].sha256 = '0'.repeat(64);
    await writeFile(path.join(dir, 'manifest.json'), JSON.stringify(manifest));
    for (const f of ['lod0.glb', 'lod1.glb']) await writeFile(path.join(dir, f), await readFile(path.join(demo, f)));
    await assert.rejects(
      run(process.execPath, [path.join(SCRIPTS, 'validate.mjs'), dir]),
      (err) => err.code === 1 && /sha256 does not match/.test(err.stdout),
    );
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});
