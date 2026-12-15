import assert from 'node:assert/strict';
import test from 'node:test';

import { buildMapping, conceptsFor, sideFromCentroidX, sidesOf } from '../scripts/make-bp3d-muscle-mapping.mjs';

const parts = new Map([
  ['right supraspinatus', { fma: 'FMA1', files: ['F1'] }],
  ['left supraspinatus', { fma: 'FMA2', files: ['F1M'] }],
  ['long head of right biceps brachii', { fma: 'FMA3', files: ['F2'] }],
  ['short head of right biceps brachii', { fma: 'FMA4', files: ['F3'] }],
  ['long head of left biceps brachii', { fma: 'FMA5', files: ['F2M'] }],
  ['short head of left biceps brachii', { fma: 'FMA6', files: ['F3M'] }],
  // Misnamed in the source: the "left" concept points at the right-side file.
  ['right flexor pollicis brevis', { fma: 'FMA7', files: ['F4M'] }],
  ['left flexor pollicis brevis', { fma: 'FMA8', files: ['F4'] }],
  ['superficial head of right flexor pollicis brevis', { fma: 'FMA9', files: ['F5'] }],
  ['superficial head of left flexor pollicis brevis', { fma: 'FMA10', files: ['F5M'] }],
]);
// Like BodyParts3D: plain ids lie on the right, "M" ids are the mirrored left side.
const sideOf = (f) => (f.endsWith('M') ? 'l' : 'r');
const row = (code, en) => ({ code, en_name: en });

test('concept names: "right <name>" by default, PARTS for muscles given in parts', () => {
  assert.deepEqual(conceptsFor(row('muscle.supraspinatus', 'Supraspinatus'), 'l'), ['left supraspinatus']);
  assert.deepEqual(conceptsFor(row('muscle.biceps_brachii', 'Biceps brachii'), 'r'), [
    'long head of right biceps brachii',
    'short head of right biceps brachii',
  ]);
});

test('parts of one muscle become one mesh per side', () => {
  const { rows, problems } = buildMapping([row('muscle.biceps_brachii', 'Biceps brachii')], parts, sideOf);
  assert.deepEqual(problems, []);
  assert.deepEqual(rows, [
    'F2M,FMA5,muscle.biceps_brachii,l,muscle.biceps_brachii.l',
    'F3M,FMA6,muscle.biceps_brachii,l,muscle.biceps_brachii.l',
    'F2,FMA3,muscle.biceps_brachii,r,muscle.biceps_brachii.r',
    'F3,FMA4,muscle.biceps_brachii,r,muscle.biceps_brachii.r',
  ]);
});

test('a file named for the wrong side is placed by its geometry and reported', () => {
  const { rows, problems } = buildMapping(
    [row('muscle.flexor_pollicis_brevis', 'Flexor pollicis brevis')],
    parts,
    sideOf,
  );
  assert.ok(rows.includes('F4,FMA8,muscle.flexor_pollicis_brevis,r,muscle.flexor_pollicis_brevis.r'));
  assert.ok(rows.includes('F4M,FMA7,muscle.flexor_pollicis_brevis,l,muscle.flexor_pollicis_brevis.l'));
  assert.equal(problems.length, 2);
  assert.ok(problems.every((p) => p.includes(' but lies on ')));
});

test('a missing concept is a problem; −X is the right side', () => {
  const { problems } = buildMapping([row('muscle.anconeus', 'Anconeus')], parts, sideOf);
  assert.ok(problems.some((p) => p.includes('"right anconeus" not found')));
  assert.equal(sideFromCentroidX(-12), 'r');
  assert.equal(sideFromCentroidX(12), 'l');
});

test('lower limb: adductor minimus is filed under adductor magnus; foot lumbricals are one structure', () => {
  assert.deepEqual(conceptsFor(row('muscle.adductor_magnus', 'Adductor magnus'), 'l'), [
    'left adductor magnus',
    'left adductor minimus',
  ]);
  assert.equal(conceptsFor(row('muscle.lumbricals_foot', 'Lumbricals of foot'), 'r').length, 4);
});

test('unpaired muscles are one "m" mesh; a shared concept is split by geometry', () => {
  const diaphragm = { ...row('muscle.diaphragm', 'Diaphragm'), bilateral: 'false' };
  assert.deepEqual(sidesOf(diaphragm), ['m']);
  assert.deepEqual(conceptsFor(diaphragm, 'm'), ['diaphragm']);
  const shared = new Map([
    ['diaphragm', { fma: 'FMA1', files: ['D1'] }],
    ['external intercostal muscle', { fma: 'FMA2', files: ['I1', 'I1M'] }],
  ]);
  const side = (f) => (f.endsWith('M') ? 'l' : 'r');
  const { rows, problems } = buildMapping(
    [diaphragm, row('muscle.external_intercostals', 'External intercostal muscles')],
    shared,
    side,
  );
  assert.deepEqual(problems, []);
  assert.ok(rows.includes('D1,FMA1,muscle.diaphragm,m,muscle.diaphragm.m'));
  assert.ok(rows.includes('I1,FMA2,muscle.external_intercostals,r,muscle.external_intercostals.r'));
  assert.ok(rows.includes('I1M,FMA2,muscle.external_intercostals,l,muscle.external_intercostals.l'));
});
