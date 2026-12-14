import { vi } from 'vitest';

import type { ApiModel, ApiStructure } from '@/features/explorer/manifest';

import demoManifest from '../../public/models/demo_upper_limb/v1/manifest.json';

const BASE = '/models/demo_upper_limb/v1/';
const SIDES = { l: 'left', r: 'right', m: 'none' } as const;

/** GET /models/demo_upper_limb as the backend returns it (built from the committed demo manifest). */
export const demoApiModel: ApiModel = {
  code: demoManifest.model_code,
  version: demoManifest.version,
  is_demo_allowed: true,
  lods: demoManifest.files.map((f) => ({
    level: f.lod,
    url: BASE + f.url,
    size_bytes: f.bytes,
    triangles: f.triangles,
    sha256: f.sha256,
  })),
  mesh_map: Object.fromEntries(
    Object.entries(demoManifest.mesh_map).map(([key, m]) => [
      key,
      { structure_id: m.code, code: m.code, side: SIDES[m.side as keyof typeof SIDES] },
    ]),
  ),
  attribution: demoManifest.license.attribution,
  license: demoManifest.license.name,
  source_name: 'MedAtlas 3D (procedural)',
};

/** GET /structures?model=demo_upper_limb */
export const demoApiStructures: ApiStructure[] = demoManifest.structures.map((s) => ({
  code: s.code,
  region: s.region,
  group: s.group,
  sort_order: s.sort_order,
  names: { latin: s.latin_name, uz: s.names.uz, en: s.names.en },
  review_status: 'draft',
}));

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': status >= 400 ? 'application/problem+json' : 'application/json' },
  });

const testUser = {
  id: '00000000-0000-4000-8000-000000000001',
  email: 'student@example.com',
  full_name: null,
  locale: 'uz',
  roles: ['student'],
  email_verified: true,
  is_active: true,
  course_year: null,
  faculty: null,
  onboarding_completed: true,
  created_at: '2026-12-10T00:00:00Z',
};

/**
 * Route fetch by path. `modelStatus` lets a test answer the model request with an error;
 * /auth/refresh answers 401 (guest) unless `signedIn` is set. Only the demo model is
 * installed: any other model code answers 404.
 */
export function mockApi({
  modelStatus = 200,
  signedIn = false,
}: { modelStatus?: number; signedIn?: boolean } = {}) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation((input) => {
    const url = new URL(String(input instanceof Request ? input.url : input));
    const path = url.pathname.replace(/^\/api\/v1/, '');
    if (path === '/auth/refresh') {
      return Promise.resolve(
        signedIn
          ? json({ access_token: 't', token_type: 'bearer', expires_in: 900, user: testUser })
          : json({ status: 401, code: 'AUTH_INVALID_REFRESH' }, 401),
      );
    }
    if (path.startsWith('/models/') && path !== '/models/demo_upper_limb') {
      return Promise.resolve(json({ status: 404, title: 'Not found', code: 'NOT_FOUND' }, 404));
    }
    if (path.startsWith('/models/')) {
      return Promise.resolve(
        modelStatus === 200
          ? json(demoApiModel)
          : json({ status: modelStatus, title: 'Error', code: 'X' }, modelStatus),
      );
    }
    if (path === '/structures') return Promise.resolve(json(demoApiStructures));
    return Promise.resolve(json({ status: 404, code: 'NOT_FOUND' }, 404));
  });
}
