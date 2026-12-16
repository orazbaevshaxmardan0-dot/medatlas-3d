import assert from 'node:assert/strict';
import test from 'node:test';

import { buildMapping, conceptsFor } from '../scripts/make-bp3d-muscle-mapping.mjs';
import { ORGAN_PARTS } from '../scripts/make-bp3d-organ-mapping.mjs';

const row = (code, en_name, bilateral = 'false') => ({ code, en_name, bilateral });

test('organs given in parts: heart walls, liver segments, intestine pieces', () => {
  assert.deepEqual(conceptsFor(row('organ.heart', 'Heart'), 'm', ORGAN_PARTS), [
    'wall of ventricle',
    'wall of left atrium',
    'wall of right atrium',
  ]);
  const liver = conceptsFor(row('organ.liver', 'Liver'), 'm', ORGAN_PARTS);
  assert.equal(liver.length, 9);
  assert.ok(liver.includes('hepatovenous segment viii'));
  assert.ok(conceptsFor(row('organ.ileum', 'Ileum'), 'm', ORGAN_PARTS).includes('ileocecal junction'));
  // Default: the plain name for unpaired organs, "right/left <name>" for paired ones.
  assert.deepEqual(conceptsFor(row('organ.stomach', 'Stomach'), 'm', ORGAN_PARTS), ['stomach']);
  assert.deepEqual(conceptsFor(row('organ.kidney', 'Kidney', 'true'), 'l', ORGAN_PARTS), ['left kidney']);
});

test('a per-side entry is used as it is (main bronchi are named differently)', () => {
  const r = row('organ.main_bronchus', 'Main bronchus', 'true');
  assert.deepEqual(conceptsFor(r, 'r', ORGAN_PARTS), ['right main bronchus proper']);
  assert.deepEqual(conceptsFor(r, 'l', ORGAN_PARTS), ['left main bronchus']);
  const parts = new Map([
    ['right main bronchus proper', { fma: 'FMA1', files: ['B1'] }],
    ['left main bronchus', { fma: 'FMA2', files: ['B2'] }],
  ]);
  const sides = { B1: 'r', B2: 'l' };
  const { rows, problems } = buildMapping([r], parts, (f) => sides[f], ORGAN_PARTS);
  assert.deepEqual(problems, []);
  assert.deepEqual(rows, [
    'B2,FMA2,organ.main_bronchus,l,organ.main_bronchus.l',
    'B1,FMA1,organ.main_bronchus,r,organ.main_bronchus.r',
  ]);
});

test('vessels: the brachial veins are one concept for both sides, split by geometry', async () => {
  const { VESSEL_PARTS } = await import('../scripts/make-bp3d-vessel-mapping.mjs');
  const r = row('vein.brachial', 'Brachial veins', 'true');
  assert.deepEqual(conceptsFor(r, 'l', VESSEL_PARTS), ['brachial vein']);
  const parts = new Map([['brachial vein', { fma: 'FMA9', files: ['V1', 'V2'] }]]);
  const sides = { V1: 'r', V2: 'l' };
  const { rows, problems } = buildMapping([r], parts, (f) => sides[f], VESSEL_PARTS);
  assert.deepEqual(problems, []);
  assert.deepEqual(rows, ['V2,FMA9,vein.brachial,l,vein.brachial.l', 'V1,FMA9,vein.brachial,r,vein.brachial.r']);
  // Paired vessels default to "right/left <name>".
  assert.deepEqual(conceptsFor(row('artery.femoral', 'Femoral artery', 'true'), 'r', VESSEL_PARTS), [
    'right femoral artery',
  ]);
});
