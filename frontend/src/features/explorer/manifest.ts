import { apiFetch, ApiError } from '@/lib/api';

import type { ModelManifest, ReviewStatus, Side, Structure } from './types';

/** Opened when `?model=` is missing for a guest: the public demo model (SRS §6: guests get the demo). */
export const DEFAULT_MODEL = 'demo_upper_limb';

/**
 * Opened when `?model=` is missing for a signed-in user: bones + muscles (ADR-062). A server
 * that has only the skeleton (or neither) falls back along SIGNED_IN_FALLBACKS, then to the demo.
 */
export const SIGNED_IN_MODEL = 'musculoskeletal';
export const SIGNED_IN_FALLBACKS = ['skeleton'];

const CODE_RE = /^[a-z0-9_]{1,50}$/;

/**
 * `?model=<code>` → model code. With no valid code, a signed-in user gets the full model
 * and a guest the demo.
 */
export function modelCode(param: string | null, loggedIn = false): string {
  if (param && CODE_RE.test(param)) return param;
  return loggedIn ? SIGNED_IN_MODEL : DEFAULT_MODEL;
}

/** True when the URL named no valid model, so the page may fall back to the demo. */
export function isDefaultModel(param: string | null): boolean {
  return !(param && CODE_RE.test(param));
}

// ── API shapes (OpenAPI Model3DDetail, StructureSummary) ──────────────────────
export interface ApiModel {
  code: string;
  version: string;
  is_demo_allowed: boolean;
  lods: { level: number; url: string; size_bytes: number; triangles: number; sha256: string }[];
  mesh_map: Record<string, { structure_id: string; code: string; side: 'left' | 'right' | 'none' }>;
  attribution: string;
  license: string;
  source_name: string;
}

export interface ApiStructure {
  id?: string;
  code: string;
  system?: string;
  region: string;
  group: string;
  sort_order: number;
  names: { latin: string; uz: string | null; en: string | null };
  review_status: 'approved' | 'draft';
}

const SIDES: Record<string, Side> = { left: 'l', right: 'r', none: 'm' };

/** Adapt the API to the explorer's manifest shape (also produced by assets-pipeline). */
export function toManifest(model: ApiModel, structures: ApiStructure[]): ModelManifest {
  if (model.lods.length === 0) throw new Error('model: no LOD files');
  return {
    schema: 1,
    model_code: model.code,
    version: model.version,
    is_demo: model.is_demo_allowed,
    license: { name: model.license, attribution: model.attribution },
    files: model.lods.map((l) => ({
      lod: l.level,
      url: l.url,
      bytes: l.size_bytes,
      sha256: l.sha256,
      triangles: l.triangles,
    })),
    mesh_map: Object.fromEntries(
      Object.entries(model.mesh_map).map(([key, m]) => [
        key,
        { code: m.code, side: SIDES[m.side] ?? 'm' },
      ]),
    ),
    structures: structures.map((s): Structure => ({
      ...(s.id !== undefined && { id: s.id }),
      code: s.code,
      ...(s.system !== undefined && { system: s.system }),
      region: s.region,
      group: s.group,
      sort_order: s.sort_order,
      latin_name: s.names.latin,
      // A hidden (unreviewed) translation falls back to the Latin name.
      names: { en: s.names.en ?? s.names.latin, uz: s.names.uz ?? s.names.latin },
      review_status: s.review_status as ReviewStatus,
    })),
  };
}

/**
 * Loads the model the page chose. When the URL named none and the full model is not installed
 * on this server (404), falls back to the demo instead of showing an error.
 */
export async function fetchDefaultAware(
  code: string,
  fallbackToDemo: boolean,
  signal?: AbortSignal,
): Promise<ModelManifest> {
  const chain = fallbackToDemo
    ? [code, ...(code === SIGNED_IN_MODEL ? SIGNED_IN_FALLBACKS : []), DEFAULT_MODEL]
    : [code];
  const tries = [...new Set(chain)];
  for (const [i, c] of tries.entries()) {
    try {
      return await fetchModel(c, signal);
    } catch (err) {
      const last = i === tries.length - 1;
      if (last || !(err instanceof ApiError && err.status === 404)) throw err;
    }
  }
  throw new Error('unreachable');
}

export async function fetchModel(code: string, signal?: AbortSignal): Promise<ModelManifest> {
  const opts = signal ? { signal } : {};
  const model = await apiFetch<ApiModel>(`/models/${code}`, opts);
  const structures = await apiFetch<ApiStructure[]>(
    `/structures?model=${encodeURIComponent(code)}`,
    opts,
  );
  return toManifest(model, structures);
}

/** LOD0 above this size is shown first as LOD1, then swapped in (ADR-065). */
export const PREVIEW_ABOVE_BYTES = 4_000_000;

/**
 * URL of a lighter LOD to draw while LOD0 downloads, or undefined when LOD0 is small enough
 * to load directly. On "Save-Data" connections the light LOD is kept: callers pass
 * `saveData` and use the returned URL as the only model file.
 */
export function previewFileUrl(manifest: ModelManifest): string | undefined {
  const lod0 = manifest.files.find((f) => f.lod === 0);
  const lod1 = manifest.files.find((f) => f.lod === 1);
  if (!lod0 || !lod1 || lod0.bytes <= PREVIEW_ABOVE_BYTES) return undefined;
  return new URL(lod1.url, window.location.origin).pathname;
}

/** True when the browser asks to save data (Network Information API, where supported). */
export function prefersSaveData(): boolean {
  const nav = navigator as Navigator & { connection?: { saveData?: boolean } };
  return nav.connection?.saveData === true;
}

/** URL of the preferred LOD file (LOD0 by default), resolved against the page origin. */
export function modelFileUrl(manifest: ModelManifest, lod = 0): string {
  const file = manifest.files.find((f) => f.lod === lod) ?? manifest.files[0];
  if (!file) throw new Error('model: no files');
  return new URL(file.url, window.location.origin).pathname;
}

/** Model file URLs for ExplorerScene: LOD0 plus an optional preview (ADR-065). */
export function sceneUrls(manifest: ModelManifest): { modelUrl: string; previewUrl?: string } {
  const preview = previewFileUrl(manifest);
  if (preview === undefined) return { modelUrl: modelFileUrl(manifest) };
  if (prefersSaveData()) return { modelUrl: preview };
  return { modelUrl: modelFileUrl(manifest), previewUrl: preview };
}
