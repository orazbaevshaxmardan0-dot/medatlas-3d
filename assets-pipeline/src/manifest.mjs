/**
 * Model manifest (SRS AP-05). Same shape the backend will return from GET /models/{code}
 * in Phase 6 (SRS 3D-02); until then the frontend reads this file directly.
 */
import { normalizeUzApostrophes } from './uzText.mjs';

/** Seed CSV row → structure record used by the explorer. */
export function structureFromSeed(row) {
  return {
    code: row.code,
    region: row.region,
    group: row.group,
    sort_order: Number(row.sort_order),
    latin_name: row.latin_name,
    names: { en: row.en_name, uz: normalizeUzApostrophes(row.uz_name_draft) },
    review_status: row.review_status,
  };
}

export function buildManifest({ modelCode, version, isDemo, license, files, meshMap, structures }) {
  return {
    schema: 1,
    model_code: modelCode,
    version,
    is_demo: isDemo,
    up_axis: '+Y',
    forward_axis: '+Z (anterior)',
    units: 'm',
    license,
    files,
    mesh_map: meshMap,
    structures,
    generated_at: new Date().toISOString(),
  };
}
