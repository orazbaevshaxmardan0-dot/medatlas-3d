/**
 * Bone landmarks (ADR-067). BodyParts3D has no landmark meshes, so each landmark is placed by a
 * geometric rule on its bone (model coordinates: metres, +Y up, +Z anterior, −X the body's right)
 * and drawn as a small marker sphere, a mesh of its own, so selection, isolation and
 * "find in 3D" work like for any structure.
 *
 * A rule picks the bone vertex that lies furthest along `dir` = [lateral, up, anterior],
 * optionally only within the top or bottom `frac` of the bone's height. `half` keeps one side
 * of an unpaired bone (e.g. the mandible) for a paired landmark. Positions are approximate and
 * need expert review like the names.
 */
import { IcosahedronGeometry } from 'three';
import { mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

const LAT = 1;
const UP = 1;
const ANT = 1;

/** landmark code → rule. Bone codes are seed codes; the side comes from the landmark row. */
export const RULES = {
  'landmark.acromion': { bone: 'bone.scapula', dir: [LAT, UP, 0] },
  'landmark.coracoid_process': { bone: 'bone.scapula', dir: [0, 0, ANT] },
  'landmark.inferior_angle_scapula': { bone: 'bone.scapula', dir: [0, -UP, 0] },
  'landmark.greater_tubercle': { bone: 'bone.humerus', band: 'top', frac: 0.15, dir: [LAT, 0, 0] },
  'landmark.medial_epicondyle_humerus': { bone: 'bone.humerus', band: 'bottom', frac: 0.15, dir: [-LAT, 0, 0] },
  'landmark.lateral_epicondyle_humerus': { bone: 'bone.humerus', band: 'bottom', frac: 0.15, dir: [LAT, 0, 0] },
  'landmark.olecranon': { bone: 'bone.ulna', dir: [0, UP, 0] },
  'landmark.styloid_process_ulna': { bone: 'bone.ulna', dir: [0, -UP, 0] },
  'landmark.styloid_process_radius': { bone: 'bone.radius', dir: [0, -UP, 0] },
  'landmark.iliac_crest': { bone: 'bone.hip_bone', dir: [0, UP, 0] },
  'landmark.anterior_superior_iliac_spine': { bone: 'bone.hip_bone', band: 'top', frac: 0.35, dir: [0, 0, ANT] },
  'landmark.ischial_tuberosity': { bone: 'bone.hip_bone', dir: [0, -UP, 0] },
  'landmark.head_of_femur': { bone: 'bone.femur', band: 'top', frac: 0.15, dir: [-LAT, 0, 0] },
  'landmark.greater_trochanter': { bone: 'bone.femur', band: 'top', frac: 0.15, dir: [LAT, 0, 0] },
  'landmark.medial_epicondyle_femur': { bone: 'bone.femur', band: 'bottom', frac: 0.12, dir: [-LAT, 0, 0] },
  'landmark.lateral_epicondyle_femur': { bone: 'bone.femur', band: 'bottom', frac: 0.12, dir: [LAT, 0, 0] },
  'landmark.tibial_tuberosity': { bone: 'bone.tibia', band: 'top', frac: 0.25, dir: [0, 0, ANT] },
  'landmark.medial_malleolus': { bone: 'bone.tibia', dir: [0, -UP, 0] },
  'landmark.head_of_fibula': { bone: 'bone.fibula', dir: [0, UP, 0] },
  'landmark.lateral_malleolus': { bone: 'bone.fibula', dir: [0, -UP, 0] },
  'landmark.calcaneal_tuberosity': { bone: 'bone.calcaneus', dir: [0, 0, -ANT] },
  'landmark.spinous_process_c7': { bone: 'bone.vertebra_c7', dir: [0, 0, -ANT] },
  'landmark.external_occipital_protuberance': { bone: 'bone.occipital', dir: [0, 0, -ANT] },
  'landmark.angle_of_mandible': { bone: 'bone.mandible', half: true, dir: [0, -UP, -ANT] },
};

/** Lateral is −X on the right, +X on the left; unpaired ("m") landmarks have no lateral. */
const LATERAL_X = { r: -1, l: 1, m: 0 };

/**
 * The landmark point on a bone.
 * @param {Float32Array} positions bone vertices, xyz interleaved, model coordinates
 * @param {{dir: number[], band?: 'top'|'bottom', frac?: number, half?: boolean}} rule
 * @param {'l'|'r'|'m'} side
 * @returns {[number, number, number]}
 */
export function landmarkPoint(positions, rule, side) {
  const [lat, up, ant] = rule.dir;
  const d = [lat * LATERAL_X[side], up, ant];
  let ymin = Infinity;
  let ymax = -Infinity;
  for (let i = 1; i < positions.length; i += 3) {
    ymin = Math.min(ymin, positions[i]);
    ymax = Math.max(ymax, positions[i]);
  }
  const h = ymax - ymin;
  const frac = rule.frac ?? 1;
  let best = -Infinity;
  let point = null;
  for (let i = 0; i < positions.length; i += 3) {
    const x = positions[i];
    const y = positions[i + 1];
    const z = positions[i + 2];
    if (rule.band === 'top' && y < ymax - frac * h) continue;
    if (rule.band === 'bottom' && y > ymin + frac * h) continue;
    if (rule.half && side !== 'm' && Math.sign(x) !== LATERAL_X[side]) continue;
    const score = x * d[0] + y * d[1] + z * d[2];
    if (score > best) {
      best = score;
      point = [x, y, z];
    }
  }
  if (!point) throw new Error('landmark: no vertex matches the rule');
  return point;
}

/** A small indexed sphere (marker) centred on `center`. */
export function markerSphere(center, radius = 0.006) {
  const geo = mergeVertices(new IcosahedronGeometry(radius, 1));
  geo.translate(center[0], center[1], center[2]);
  return {
    positions: new Float32Array(geo.getAttribute('position').array),
    indices: new Uint32Array(geo.getIndex().array),
  };
}

/**
 * Marker parts and mesh_map entries for landmark seed rows whose bone is in the model.
 * @param {{meshKey: string, positions: Float32Array}[]} parts
 * @param {{code: string, bilateral?: string}[]} rows landmark seed rows
 * @returns {{parts: object[], meshMap: Record<string, {code: string, side: string}>, skipped: string[]}}
 */
export function buildLandmarks(parts, rows) {
  const byKey = new Map(parts.map((p) => [p.meshKey, p]));
  const out = { parts: [], meshMap: {}, skipped: [] };
  for (const row of rows) {
    const rule = RULES[row.code];
    if (!rule) throw new Error(`landmark ${row.code}: no rule`);
    const sides = row.bilateral === 'false' ? ['m'] : ['l', 'r'];
    for (const side of sides) {
      // A paired landmark on an unpaired bone (angle of mandible) uses the bone's "m" mesh.
      const bone = byKey.get(`${rule.bone}.${side}`) ?? (rule.half ? byKey.get(`${rule.bone}.m`) : undefined);
      if (!bone) {
        out.skipped.push(`${row.code}.${side}`);
        continue;
      }
      const meshKey = `${row.code}.${side}`;
      out.parts.push({ meshKey, ...markerSphere(landmarkPoint(bone.positions, rule, side)) });
      out.meshMap[meshKey] = { code: row.code, side };
    }
  }
  return out;
}
