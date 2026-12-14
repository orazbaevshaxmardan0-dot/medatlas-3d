import assert from 'node:assert/strict';
import test from 'node:test';

import { applySimilarity, icp, rotationX, umeyama } from '../src/align.mjs';

// An asymmetric point cloud (a bent rod with a side branch), so the fit is unique.
const cloud = [];
for (let i = 0; i < 200; i++) cloud.push([i * 0.1, Math.sin(i / 30) * 3, i * 0.02]);
for (let i = 1; i < 80; i++) cloud.push([4, i * 0.1, -i * 0.04]);

const truth = { R: rotationX(25), s: 1.3, t: [10, -4, 7] };
const moved = cloud.map((p) => applySimilarity(truth, p));

const close = (a, b, eps) => a.every((v, i) => Math.abs(v - b[i]) < eps);

test('umeyama recovers a known rotation, scale and translation', () => {
  const T = umeyama(cloud, moved);
  assert.ok(Math.abs(T.s - 1.3) < 1e-6);
  for (let r = 0; r < 3; r++) assert.ok(close(T.R[r], truth.R[r], 1e-6));
  assert.ok(close(T.t, truth.t, 1e-6));
});

test('icp converges from a nearby start without correspondences', () => {
  const start = { R: rotationX(15), s: 1.2, t: [9.5, -3.5, 7.5] };
  const { transform, error } = icp(cloud, moved, start);
  assert.ok(error < 0.05, `mean distance ${error}`);
  assert.ok(Math.abs(transform.s - 1.3) < 0.02);
});
