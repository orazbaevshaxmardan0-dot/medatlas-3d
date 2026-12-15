import assert from 'node:assert/strict';
import { test } from 'node:test';

import { parseCsv } from '../src/csv.mjs';
import { parseObj } from '../src/obj.mjs';
import { checkMappingRows, concatMeshes, transformPositions } from '../src/objModel.mjs';
import { normalizeUzApostrophes } from '../src/uzText.mjs';
import { validateModel } from '../src/validate.mjs';

test('parseCsv handles quotes, escaped quotes, CRLF and BOM', () => {
  const rows = parseCsv('﻿a,b\r\n"x, y","say ""hi"""\r\n1,2\n');
  assert.deepEqual(rows, [
    { a: 'x, y', b: 'say "hi"' },
    { a: '1', b: '2' },
  ]);
});

test('parseCsv rejects ragged rows', () => {
  assert.throws(() => parseCsv('a,b\n1\n'), /row 2/);
});

test('normalizeUzApostrophes uses ʻ for oʻ/gʻ and ʼ for tutuq belgisi', () => {
  assert.equal(normalizeUzApostrophes("O'mrov suyagi"), 'Oʻmrov suyagi');
  assert.equal(normalizeUzApostrophes("bo'g'im"), 'boʻgʻim');
  assert.equal(normalizeUzApostrophes("ta'lim"), 'taʼlim');
  assert.equal(normalizeUzApostrophes('No’xatsimon'), 'Noʻxatsimon');
});

test('parseObj reads triangles, quads (fan), slashes and negative indices', () => {
  const obj = [
    '# comment',
    'v 0 0 0',
    'v 1 0 0',
    'v 1 1 0',
    'v 0 1 0',
    'vn 0 0 1',
    'f 1//1 2//1 3//1 4//1',
    'f -4 -3 -1',
  ].join('\n');
  const { positions, indices } = parseObj(obj);
  assert.equal(positions.length, 12);
  assert.deepEqual([...indices], [0, 1, 2, 0, 2, 3, 0, 1, 3]);
});

test('parseObj rejects out-of-range faces and empty files', () => {
  assert.throws(() => parseObj('v 0 0 0\nf 1 2 3'), /out of range/);
  assert.throws(() => parseObj('v 0 0 0'), /no faces/);
});

test('transformPositions scales mm → m and converts Z-up to Y-up', () => {
  const out = transformPositions(new Float32Array([1000, 2000, 3000]), { scale: 0.001, zUp: true });
  assert.deepEqual(
    [...out].map((n) => Math.round(n * 1000) / 1000),
    [1, 3, -2],
  );
});

test('concatMeshes offsets indices of later meshes', () => {
  const a = { positions: new Float32Array(9), indices: new Uint32Array([0, 1, 2]) };
  const b = { positions: new Float32Array(9), indices: new Uint32Array([0, 1, 2]) };
  const m = concatMeshes([a, b]);
  assert.equal(m.positions.length, 18);
  assert.deepEqual([...m.indices], [0, 1, 2, 3, 4, 5]);
});

test('checkMappingRows requires columns and consistent mesh_key', () => {
  assert.throws(() => checkMappingRows([]), /no rows/);
  assert.throws(() => checkMappingRows([{ fma_id: '1' }]), /missing columns/);
  const row = { element_file_id: 'FJ1', fma_id: '1', structure_code: 'bone.x', side: 'r', mesh_key: 'k' };
  assert.doesNotThrow(() => checkMappingRows([row, { ...row, element_file_id: 'FJ2' }]));
  assert.throws(() => checkMappingRows([row, { ...row, structure_code: 'bone.y' }]), /two structures/);
});

test('validateModel passes a consistent model', () => {
  const r = validateModel({
    glbMeshKeys: ['bone.a.r'],
    meshMap: { 'bone.a.r': { code: 'bone.a', side: 'r' } },
    seedCodes: new Set(['bone.a']),
    bytes: 10,
    maxBytes: 100,
  });
  assert.equal(r.ok, true);
});

test('validateModel reports every class of error (SRS AP-04)', () => {
  const r = validateModel({
    glbMeshKeys: ['bone.a.r', 'extra', 'extra'],
    meshMap: { 'bone.a.r': { code: 'bone.unknown', side: 'x' }, 'bone.missing.r': { code: 'bone.a', side: 'r' } },
    seedCodes: new Set(['bone.a']),
    bytes: 200,
    maxBytes: 100,
  });
  assert.equal(r.ok, false);
  const text = r.errors.join('\n');
  assert.match(text, /duplicate mesh name in GLB: extra/);
  assert.match(text, /"extra" in GLB has no entry/);
  assert.match(text, /"bone.missing.r" not found in GLB/);
  assert.match(text, /"bone.unknown" .* not in seed/);
  assert.match(text, /side must be/);
  assert.match(text, /limit is 100/);
});
