import assert from 'node:assert/strict';
import test from 'node:test';

import { buildLandmarks, landmarkPoint, markerSphere, RULES } from '../src/landmarks.mjs';

// A "bone": a vertical stick with a bump on the right side near the top (−X is the right).
const bone = new Float32Array([
  0,
  0,
  0, //  bottom
  0,
  1,
  0, //  top
  -0.2,
  0.9,
  0, // lateral bump near the top (right side)
  -0.3,
  0.1,
  0, // further lateral, but near the bottom
  0,
  0.5,
  0.4, // anterior
]);

test('landmarkPoint: extreme along the rule direction, within the band', () => {
  assert.deepEqual(landmarkPoint(bone, { dir: [0, 1, 0] }, 'r').map(Number), [0, 1, 0]);
  assert.deepEqual(
    landmarkPoint(bone, { dir: [0, 0, 1] }, 'r').map((n) => Math.round(n * 10) / 10),
    [0, 0.5, 0.4],
  );
  // Most lateral overall is near the bottom; the top band keeps the upper bump.
  assert.deepEqual(
    landmarkPoint(bone, { dir: [1, 0, 0] }, 'r').map((n) => Math.round(n * 10) / 10),
    [-0.3, 0.1, 0],
  );
  assert.deepEqual(
    landmarkPoint(bone, { dir: [1, 0, 0], band: 'top', frac: 0.2 }, 'r').map((n) => Math.round(n * 10) / 10),
    [-0.2, 0.9, 0],
  );
});

test('buildLandmarks: one marker per side, named <code>.<side>; skips bones not in the model', () => {
  const parts = [{ meshKey: 'bone.ulna.r', positions: bone }];
  const {
    parts: markers,
    meshMap,
    skipped,
  } = buildLandmarks(parts, [{ code: 'landmark.olecranon', bilateral: 'true' }]);
  assert.deepEqual(Object.keys(meshMap), ['landmark.olecranon.r']);
  assert.deepEqual(skipped, ['landmark.olecranon.l']);
  assert.equal(markers[0].meshKey, 'landmark.olecranon.r');
  assert.ok(markers[0].indices.length > 0);
});

test('every rule names a bone and a direction; marker spheres are small', () => {
  for (const [code, rule] of Object.entries(RULES)) {
    assert.match(rule.bone, /^bone\./, code);
    assert.equal(rule.dir.length, 3, code);
  }
  const m = markerSphere([0, 0, 0], 0.006);
  const max = Math.max(...m.positions.map(Math.abs));
  assert.ok(max <= 0.0061);
});
