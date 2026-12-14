import { vi } from 'vitest';

import type { Role, User } from '@/features/auth/store';

export const testUser = (roles: Role[] = ['student']): User => ({
  id: '0190a1b2-0000-7000-8000-000000000001',
  full_name: 'Dilnoza Karimova',
  email: 'student@example.com',
  locale: 'uz',
  roles,
  email_verified: true,
  is_active: true,
  course_year: null,
  faculty: null,
  onboarding_completed: false,
  created_at: '2026-12-10T00:00:00Z',
});

export const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': status >= 400 ? 'application/problem+json' : 'application/json' },
  });

export type Call = { path: string; method: string; body: unknown };

/**
 * Route fetch by "METHOD /path". /auth/refresh restores a session for `user` (or answers 401
 * for guests), so pages behind RequireAuth render as in the browser.
 */
export function routeApi(
  user: User | null,
  handler: (key: string, body: unknown) => Response | undefined,
) {
  const calls: Call[] = [];
  vi.spyOn(globalThis, 'fetch').mockImplementation((input, init = {}) => {
    const url = new URL(String(input));
    const path = url.pathname.replace(/^\/api\/v1/, '');
    const method = init.method ?? 'GET';
    const body = typeof init.body === 'string' ? (JSON.parse(init.body) as unknown) : undefined;
    calls.push({ path, method, body });
    if (path === '/auth/refresh') {
      return Promise.resolve(
        user
          ? json({ access_token: 'tok', token_type: 'bearer', expires_in: 900, user })
          : json({ status: 401, code: 'AUTH_INVALID_REFRESH' }, 401),
      );
    }
    const res = handler(`${method} ${path}`, body);
    return Promise.resolve(res ?? json({ status: 404, code: 'NOT_FOUND' }, 404));
  });
  return calls;
}
