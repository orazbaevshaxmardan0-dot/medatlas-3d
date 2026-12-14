/**
 * SCHEMATIC DEMO GEOMETRY — NOT ANATOMICAL DATA.
 *
 * Simple capsules/ellipsoids roughly placed like a right upper limb in anatomical
 * position (meters, +Y up, +Z anterior, patient's right = -X). Used only to develop and
 * test the 3D engine until licensed BodyParts3D meshes are converted (ADR-005, ADR-022).
 */
import { CapsuleGeometry, Matrix4, Quaternion, SphereGeometry, Vector3 } from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

const UP = new Vector3(0, 1, 0);

/** Capsule ("long bone") between two points. */
function rod(a, b, radius) {
  const start = new Vector3(...a);
  const end = new Vector3(...b);
  const dir = end.clone().sub(start);
  const length = Math.max(dir.length() - 2 * radius, 0.0001);
  const g = new CapsuleGeometry(radius, length, 6, 14);
  const q = new Quaternion().setFromUnitVectors(UP, dir.clone().normalize());
  g.applyMatrix4(new Matrix4().compose(start.clone().add(end).multiplyScalar(0.5), q, new Vector3(1, 1, 1)));
  return g;
}

/** Ellipsoid ("short/flat bone"). */
function blob(center, radii, rotationZ = 0) {
  const g = new SphereGeometry(1, 18, 12);
  const m = new Matrix4().compose(
    new Vector3(...center),
    new Quaternion().setFromAxisAngle(new Vector3(0, 0, 1), rotationZ),
    new Vector3(...radii),
  );
  g.applyMatrix4(m);
  return g;
}

function merge(...geoms) {
  for (const g of geoms) g.deleteAttribute('uv');
  return geoms.length === 1 ? geoms[0] : mergeGeometries(geoms, false);
}

/** Digit layout, lateral (thumb, digit 1) → medial (little finger, digit 5). */
const DIGITS = [
  { n: 1, x: -0.236, z: 0.018, mc: 0.045, ph: [0.032, 0.026] },
  { n: 2, x: -0.217, z: 0.004, mc: 0.066, ph: [0.04, 0.024, 0.018] },
  { n: 3, x: -0.199, z: 0.0, mc: 0.064, ph: [0.044, 0.028, 0.019] },
  { n: 4, x: -0.183, z: 0.0, mc: 0.058, ph: [0.041, 0.026, 0.018] },
  { n: 5, x: -0.169, z: 0.002, mc: 0.052, ph: [0.032, 0.02, 0.016] },
];
const PHALANX_NAMES = { 2: ['proximal', 'distal'], 3: ['proximal', 'middle', 'distal'] };

/** @returns {Map<string, import('three').BufferGeometry>} structure code → geometry */
export function buildDemoUpperLimb() {
  const out = new Map();
  out.set('bone.clavicle', rod([-0.025, 1.43, 0.03], [-0.165, 1.445, -0.005], 0.0075));
  out.set('bone.scapula', merge(blob([-0.13, 1.35, -0.075], [0.05, 0.075, 0.01], -0.25), rod([-0.17, 1.43, -0.06], [-0.1, 1.40, -0.08], 0.006)));
  out.set('bone.humerus', merge(blob([-0.178, 1.405, -0.005], [0.024, 0.024, 0.024]), rod([-0.18, 1.39, 0], [-0.19, 1.105, 0], 0.011), blob([-0.19, 1.098, 0], [0.03, 0.012, 0.016])));
  out.set('bone.radius', rod([-0.212, 1.075, 0.004], [-0.222, 0.83, 0.008], 0.008));
  out.set('bone.ulna', merge(blob([-0.176, 1.09, -0.012], [0.01, 0.016, 0.01]), rod([-0.176, 1.08, -0.006], [-0.172, 0.83, 0.0], 0.007)));

  // Carpus: proximal row (lateral→medial) and distal row.
  const carpals = [
    ['bone.scaphoid', [-0.222, 0.815, 0.006], [0.0085, 0.0065, 0.007]],
    ['bone.lunate', [-0.204, 0.816, 0.003], [0.0075, 0.0065, 0.007]],
    ['bone.triquetrum', [-0.187, 0.813, 0.0], [0.007, 0.006, 0.0065]],
    ['bone.pisiform', [-0.182, 0.811, 0.012], [0.0045, 0.0045, 0.0045]],
    ['bone.trapezium', [-0.228, 0.797, 0.012], [0.0075, 0.0065, 0.007]],
    ['bone.trapezoid', [-0.214, 0.797, 0.006], [0.0062, 0.006, 0.0065]],
    ['bone.capitate', [-0.199, 0.795, 0.003], [0.0075, 0.0085, 0.0075]],
    ['bone.hamate', [-0.183, 0.796, 0.002], [0.0075, 0.0075, 0.007]],
  ];
  for (const [code, c, r] of carpals) out.set(code, blob(c, r));

  for (const d of DIGITS) {
    const top = d.n === 1 ? 0.792 : 0.786;
    const mcEnd = top - d.mc;
    const lean = d.n === 1 ? -0.018 : 0;
    out.set(`bone.metacarpal_${d.n}`, rod([d.x - lean * 0.2, top, d.z], [d.x + lean, mcEnd, d.z + (d.n === 1 ? 0.012 : 0)], d.n === 1 ? 0.0055 : 0.0045));
    let y = mcEnd - 0.003;
    const x = d.x + lean;
    const z = d.z + (d.n === 1 ? 0.012 : 0);
    d.ph.forEach((len, i) => {
      const kind = PHALANX_NAMES[d.ph.length][i];
      const radius = 0.0045 - i * 0.0007;
      out.set(`bone.hand_phalanx_${d.n}_${kind}`, rod([x, y, z], [x, y - len, z], radius));
      y -= len + 0.003;
    });
  }
  return out;
}

/** BufferGeometry → plain arrays for buildDocument(). */
export function toPart(meshKey, geometry) {
  const index = geometry.getIndex();
  return {
    meshKey,
    positions: new Float32Array(geometry.getAttribute('position').array),
    normals: new Float32Array(geometry.getAttribute('normal').array),
    indices: new Uint32Array(index.array),
  };
}
