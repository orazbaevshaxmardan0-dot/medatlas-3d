import { act, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { apiFetch, ApiError, refreshSession, shouldRetry } from '@/lib/api';
import { setLocale } from '@/lib/i18n';
import { renderRoute } from '@/test/render';

import { safeNext, tokenFromHash } from './api';
import { type AuthResponse, useAuthStore } from './store';

const user = {
  id: '0190a1b2-0000-7000-8000-000000000001',
  full_name: 'Test Student',
  email: 'student@example.com',
  locale: 'uz' as const,
  roles: ['student' as const],
  email_verified: false,
  is_active: true,
  course_year: null,
  faculty: null,
  onboarding_completed: false,
  created_at: '2026-12-10T00:00:00Z',
};
const session = (token: string): AuthResponse => ({
  access_token: token,
  token_type: 'bearer',
  expires_in: 900,
  user,
});
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': status >= 400 ? 'application/problem+json' : 'application/json' },
  });

type Call = { path: string; init: RequestInit };
function route(handler: (path: string, init: RequestInit) => Response) {
  const calls: Call[] = [];
  vi.spyOn(globalThis, 'fetch').mockImplementation((input, init = {}) => {
    const path = new URL(String(input)).pathname.replace(/^\/api\/v1/, '');
    calls.push({ path, init });
    return Promise.resolve(handler(path, init));
  });
  return calls;
}
const auth = (c: Call) => (c.init.headers as Record<string, string>).Authorization;

beforeEach(() => {
  act(() => useAuthStore.setState({ accessToken: null, user: null, status: 'unknown' }));
  setLocale('uz');
});
afterEach(() => vi.restoreAllMocks());

describe('link helpers', () => {
  it('reads the token from the URL fragment only when it looks like one', () => {
    expect(tokenFromHash('#token=abcdefghij_KLMN-123')).toBe('abcdefghij_KLMN-123');
    expect(tokenFromHash('#token=short')).toBeNull();
    expect(tokenFromHash('#token=<script>alert(1)</script>')).toBeNull();
    expect(tokenFromHash('')).toBeNull();
  });

  it('only allows same-site paths after login (no open redirect)', () => {
    expect(safeNext('/explorer?model=upper_limb')).toBe('/explorer?model=upper_limb');
    for (const bad of [null, 'https://evil.example', '//evil.example', '/\\evil.example', 'x']) {
      expect(safeNext(bad)).toBe('/explorer');
    }
  });
});

describe('api client (SRS AU-02..AU-05)', () => {
  it('sends credentials and the bearer token, and maps problem+json to ApiError', async () => {
    act(() => useAuthStore.getState().setSession(session('A')));
    const calls = route(() => json({ status: 409, title: 'Conflict', code: 'EMAIL_TAKEN' }, 409));
    const err = await apiFetch('/me').catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).code).toBe('EMAIL_TAKEN');
    expect(calls[0]?.init.credentials).toBe('include');
    expect(calls[0] && auth(calls[0])).toBe('Bearer A');
  });

  it('refreshes once on 401 and retries with the new token', async () => {
    act(() => useAuthStore.getState().setSession(session('OLD')));
    const calls = route((path, init) => {
      if (path === '/auth/refresh') return json(session('NEW'));
      const h = init.headers as Record<string, string>;
      return h.Authorization === 'Bearer NEW' ? json({ ok: true }) : json({ status: 401 }, 401);
    });
    await expect(apiFetch('/me')).resolves.toEqual({ ok: true });
    expect(calls.map((c) => c.path)).toEqual(['/me', '/auth/refresh', '/me']);
    expect(useAuthStore.getState().accessToken).toBe('NEW');
  });

  it('de-duplicates concurrent refreshes: the single-use cookie is sent once', async () => {
    const calls = route(() => json(session('NEW')));
    const results = await Promise.all([refreshSession(), refreshSession(), refreshSession()]);
    expect(results).toEqual(['NEW', 'NEW', 'NEW']);
    expect(calls.filter((c) => c.path === '/auth/refresh')).toHaveLength(1);
  });

  it('does not retry client errors', () => {
    expect(shouldRetry(0, new ApiError(401, null))).toBe(false);
    expect(shouldRetry(0, new ApiError(503, null))).toBe(true);
    expect(shouldRetry(3, new Error('network'))).toBe(false);
  });

  it('a rejected refresh logs the user out', async () => {
    act(() => useAuthStore.getState().setSession(session('A')));
    route(() => json({ status: 401, code: 'AUTH_TOKEN_REUSED' }, 401));
    await expect(refreshSession()).resolves.toBeNull();
    expect(useAuthStore.getState()).toMatchObject({ accessToken: null, status: 'anonymous' });
  });
});

describe('auth pages', () => {
  it('login: wrong password shows a translated error, success goes to ?next', async () => {
    let attempts = 0;
    route((path) => {
      if (path === '/auth/refresh') return json({ status: 401 }, 401);
      if (path === '/auth/login') {
        attempts += 1;
        return attempts === 1
          ? json({ status: 401, code: 'AUTH_INVALID_CREDENTIALS' }, 401)
          : json(session('T'));
      }
      return json({ status: 404 }, 404);
    });
    renderRoute('/login?next=%2Fstatus');
    await userEvent.type(await screen.findByLabelText('Email'), 'student@example.com');
    await userEvent.type(screen.getByLabelText('Parol'), 'wrong password!');
    await userEvent.click(screen.getByRole('button', { name: 'Kirish' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Email yoki parol notoʻgʻri.');

    await userEvent.click(screen.getByRole('button', { name: 'Kirish' }));
    expect(await screen.findByRole('heading', { name: /Tizim holati|System/ })).toBeInTheDocument();
    expect(useAuthStore.getState().user?.full_name).toBe('Test Student');
    expect(screen.getByText('Test Student')).toBeInTheDocument();
  });

  it('register requires accepting the terms before calling the API', async () => {
    const calls = route((path) =>
      path === '/auth/refresh' ? json({ status: 401 }, 401) : json(session('T'), 201),
    );
    renderRoute('/register');
    await userEvent.type(await screen.findByLabelText('Ism va familiya'), 'Test Student');
    await userEvent.type(screen.getByLabelText('Email'), 'student@example.com');
    await userEvent.type(screen.getByLabelText('Parol'), 'correct horse battery');
    await userEvent.click(screen.getByRole('button', { name: 'Hisob yaratish' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('shartlarga rozilik');
    expect(calls.some((c) => c.path === '/auth/register')).toBe(false);

    await userEvent.click(screen.getByRole('checkbox'));
    await userEvent.click(screen.getByRole('button', { name: 'Hisob yaratish' }));
    await waitFor(() => expect(calls.some((c) => c.path === '/auth/register')).toBe(true));
    const sent = calls.find((c) => c.path === '/auth/register');
    expect(JSON.parse(String(sent?.init.body))).toMatchObject({
      accepted_terms: true,
      locale: 'uz',
    });
  });

  it('verify-email posts the fragment token exactly once', async () => {
    const calls = route((path) =>
      path === '/auth/verify-email' ? new Response(null, { status: 204 }) : json({}, 401),
    );
    renderRoute('/verify-email#token=abcdefghij_KLMN-123');
    expect(await screen.findByText('Email tasdiqlandi.')).toBeInTheDocument();
    const verify = calls.filter((c) => c.path === '/auth/verify-email');
    expect(verify).toHaveLength(1);
    expect(JSON.parse(String(verify[0]?.init.body))).toEqual({ token: 'abcdefghij_KLMN-123' });
  });

  it('a protected model asks guests to log in', async () => {
    route((path) =>
      path.startsWith('/models/')
        ? json({ status: 401, code: 'AUTH_REQUIRED' }, 401)
        : json({ status: 401 }, 401),
    );
    renderRoute('/explorer?model=upper_limb');
    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('roʻyxatdan oʻtgan');
    expect(within(alert).getByRole('link', { name: 'Kirish' })).toHaveAttribute(
      'href',
      '/login?next=%2Fexplorer%3Fmodel%3Dupper_limb',
    );
  });
});
