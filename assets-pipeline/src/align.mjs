/**
 * Similarity registration (rotation + uniform scale + translation) of point clouds.
 *
 * Used to place a bone from another licensed source (e.g. an NIH 3D coccyx) into the
 * BodyParts3D frame: the source's neighbouring bone (its sacrum) is registered onto the
 * BodyParts3D sacrum with ICP, and the same transform is applied to the new bone.
 */

/** Rows of a 3×3 matrix times a vector. */
const mul = (m, v) => [
  m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
  m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
  m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2],
];
const matmul = (a, b) => a.map((row) => [0, 1, 2].map((j) => row[0] * b[0][j] + row[1] * b[1][j] + row[2] * b[2][j]));
const transpose = (m) => [0, 1, 2].map((i) => [m[0][i], m[1][i], m[2][i]]);
const det = (m) =>
  m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) -
  m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) +
  m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]);

/** Jacobi eigen-decomposition of a symmetric 3×3 matrix → { values, vectors (columns) }. */
function eigSym(a) {
  const m = a.map((r) => r.slice());
  let v = [
    [1, 0, 0],
    [0, 1, 0],
    [0, 0, 1],
  ];
  for (let sweep = 0; sweep < 50; sweep++) {
    let off = 0;
    for (let p = 0; p < 3; p++) for (let q = p + 1; q < 3; q++) off += m[p][q] ** 2;
    if (off < 1e-20) break;
    for (let p = 0; p < 3; p++) {
      for (let q = p + 1; q < 3; q++) {
        if (Math.abs(m[p][q]) < 1e-30) continue;
        const theta = (m[q][q] - m[p][p]) / (2 * m[p][q]);
        const t = Math.sign(theta || 1) / (Math.abs(theta) + Math.sqrt(theta * theta + 1));
        const c = 1 / Math.sqrt(t * t + 1);
        const s = t * c;
        const r = [
          [1, 0, 0],
          [0, 1, 0],
          [0, 0, 1],
        ];
        r[p][p] = c;
        r[q][q] = c;
        r[p][q] = s;
        r[q][p] = -s;
        const next = matmul(matmul(transpose(r), m), r);
        for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) m[i][j] = next[i][j];
        v = matmul(v, r);
      }
    }
  }
  return { values: [m[0][0], m[1][1], m[2][2]], vectors: v };
}

/** 3×3 SVD via eigen-decomposition of AᵀA: A = U diag(s) Vᵀ. */
function svd3(a) {
  const { values, vectors: v } = eigSym(matmul(transpose(a), a));
  const order = [0, 1, 2].sort((i, j) => values[j] - values[i]);
  const V = [0, 1, 2].map((r) => order.map((c) => v[r][c]));
  const s = order.map((i) => Math.sqrt(Math.max(values[i], 0)));
  const AV = matmul(a, V);
  const U = [0, 1, 2].map((r) => [0, 1, 2].map((c) => (s[c] > 1e-12 ? AV[r][c] / s[c] : 0)));
  // Complete U for rank-deficient input.
  if (s[2] <= 1e-12) {
    const u0 = [U[0][0], U[1][0], U[2][0]];
    const u1 = [U[0][1], U[1][1], U[2][1]];
    const u2 = [u0[1] * u1[2] - u0[2] * u1[1], u0[2] * u1[0] - u0[0] * u1[2], u0[0] * u1[1] - u0[1] * u1[0]];
    for (let r = 0; r < 3; r++) U[r][2] = u2[r];
  }
  return { U, s, V };
}

/**
 * Umeyama (1991): similarity that maps src[i] onto dst[i] in the least-squares sense.
 * @returns {{ R: number[][], s: number, t: number[] }} dst ≈ s·R·src + t
 */
export function umeyama(src, dst) {
  const n = src.length;
  const mean = (pts) => [0, 1, 2].map((k) => pts.reduce((acc, p) => acc + p[k], 0) / n);
  const ms = mean(src);
  const md = mean(dst);
  const cov = [
    [0, 0, 0],
    [0, 0, 0],
    [0, 0, 0],
  ];
  let varS = 0;
  for (let i = 0; i < n; i++) {
    const a = [src[i][0] - ms[0], src[i][1] - ms[1], src[i][2] - ms[2]];
    const b = [dst[i][0] - md[0], dst[i][1] - md[1], dst[i][2] - md[2]];
    varS += a[0] ** 2 + a[1] ** 2 + a[2] ** 2;
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) cov[r][c] += (b[r] * a[c]) / n;
  }
  varS /= n;
  const { U, s, V } = svd3(cov);
  const D = [1, 1, det(U) * det(V) < 0 ? -1 : 1];
  const R = matmul(
    matmul(
      U,
      D.map((d, i) => [0, 1, 2].map((j) => (i === j ? d : 0))),
    ),
    transpose(V),
  );
  const scale = (s[0] * D[0] + s[1] * D[1] + s[2] * D[2]) / varS;
  const rm = mul(R, ms);
  return { R, s: scale, t: [md[0] - scale * rm[0], md[1] - scale * rm[1], md[2] - scale * rm[2]] };
}

export function applySimilarity({ R, s, t }, p) {
  const r = mul(R, p);
  return [s * r[0] + t[0], s * r[1] + t[1], s * r[2] + t[2]];
}

export function compose(outer, inner) {
  // outer(inner(p)) = s_o R_o (s_i R_i p + t_i) + t_o
  const R = matmul(outer.R, inner.R);
  const ti = mul(outer.R, inner.t);
  return {
    R,
    s: outer.s * inner.s,
    t: [0, 1, 2].map((k) => outer.s * ti[k] + outer.t[k]),
  };
}

function nearest(p, cloud) {
  let best = Infinity;
  let bi = 0;
  for (let i = 0; i < cloud.length; i++) {
    const q = cloud[i];
    const d = (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2;
    if (d < best) {
      best = d;
      bi = i;
    }
  }
  return { index: bi, dist2: best };
}

/** Mean nearest-neighbour distance from a to b. */
export function meanDistance(a, b) {
  return a.reduce((acc, p) => acc + Math.sqrt(nearest(p, b).dist2), 0) / a.length;
}

/** Iterative closest point with a similarity transform, from an initial guess. */
export function icp(src, dst, initial, iterations = 40) {
  let T = initial;
  for (let it = 0; it < iterations; it++) {
    const moved = src.map((p) => applySimilarity(T, p));
    const pairs = moved.map((p) => dst[nearest(p, dst).index]);
    const step = umeyama(moved, pairs);
    T = compose(step, T);
    if (Math.abs(step.s - 1) < 1e-6 && Math.hypot(...step.t) < 1e-4) break;
  }
  const moved = src.map((p) => applySimilarity(T, p));
  return { transform: T, error: meanDistance(moved, dst) };
}

export function rotationX(deg) {
  const a = (deg * Math.PI) / 180;
  return [
    [1, 0, 0],
    [0, Math.cos(a), -Math.sin(a)],
    [0, Math.sin(a), Math.cos(a)],
  ];
}

/** Every k-th point so that at most `max` remain. */
export function subsample(points, max) {
  const k = Math.max(1, Math.ceil(points.length / max));
  return points.filter((_, i) => i % k === 0);
}
