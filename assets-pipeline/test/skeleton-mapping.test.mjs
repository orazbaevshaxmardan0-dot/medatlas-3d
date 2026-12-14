import assert from 'node:assert/strict';
import { test } from 'node:test';

import { buildMapping, parseElementParts, sidedNames } from '../scripts/make-bp3d-skeleton-mapping.mjs';

const PARTS = parseElementParts(
  [
    'concept id\tname\telement file id',
    'FMA1\tleft femur\tFJ1',
    'FMA2\tright femur\tFJ2',
    'FMA3\tdistal phalanx of left big toe\tFJ3',
    'FMA4\tdistal phalanx of right big toe\tFJ4',
    'FMA5\tnavicular bone of left foot\tFJ5',
    'FMA6\tnavicular bone of right foot\tFJ6',
    'FMA7\tsacrum\tFJ7',
    'FMA8\thyoid bone\tFJ2772',
    'FMA8\thyoid bone\tFJ3201',
    'FMA9\tmanubrium\tFJ9',
  ].join('\n'),
);

const row = (code, en, bilateral) => ({
  code,
  en_name: en,
  bilateral: String(bilateral),
});

test('sided concept names cover "left X" and "X of left Y"', () => {
  assert.deepEqual(sidedNames('femur', 'l'), ['left femur']);
  assert.deepEqual(sidedNames('navicular bone of foot', 'r'), [
    'right navicular bone of foot',
    'navicular bone of right foot',
  ]);
});

test('bilateral bones map both sides, midline bones one file, with name overrides', () => {
  const { rows, problems } = buildMapping(
    [
      row('bone.femur', 'Femur', true),
      row('bone.foot_phalanx_1_distal', 'Distal phalanx of great toe', true),
      row('bone.navicular', 'Navicular bone', true),
      row('bone.sacrum', 'Sacrum', false),
      row('bone.hyoid', 'Hyoid bone', false),
      row('bone.sternum_manubrium', 'Manubrium of sternum', false),
    ],
    PARTS,
    {},
  );
  assert.deepEqual(problems, []);
  assert.deepEqual(rows, [
    'FJ1,FMA1,bone.femur,l,bone.femur.l',
    'FJ2,FMA2,bone.femur,r,bone.femur.r',
    'FJ3,FMA3,bone.foot_phalanx_1_distal,l,bone.foot_phalanx_1_distal.l',
    'FJ4,FMA4,bone.foot_phalanx_1_distal,r,bone.foot_phalanx_1_distal.r',
    'FJ5,FMA5,bone.navicular,l,bone.navicular.l',
    'FJ6,FMA6,bone.navicular,r,bone.navicular.r',
    'FJ7,FMA7,bone.sacrum,m,bone.sacrum.m',
    'FJ3201,FMA8,bone.hyoid,m,bone.hyoid.m',
    'FJ9,FMA9,bone.sternum_manubrium,m,bone.sternum_manubrium.m',
  ]);
});

test('a bone missing from BodyParts3D is reported, not silently dropped', () => {
  const { rows, problems } = buildMapping([row('bone.coccyx', 'Coccyx', false)], PARTS, {});
  assert.equal(rows.length, 0);
  assert.match(problems[0], /bone\.coccyx/);
});

test('bones from another source replace the BodyParts3D concept (sacrum + coccyx from NIH 3D)', () => {
  const { rows, problems } = buildMapping(
    [row('bone.sacrum', 'Sacrum', false), row('bone.coccyx', 'Coccyx', false)],
    PARTS,
  );
  assert.deepEqual(problems, []);
  assert.deepEqual(rows, [
    'NIH3DPX016830_sacrum,FMA16202,bone.sacrum,m,bone.sacrum.m',
    'NIH3DPX016830_coccyx,FMA20229,bone.coccyx,m,bone.coccyx.m',
  ]);
});
