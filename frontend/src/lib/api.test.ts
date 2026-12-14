import { describe, expect, it, vi } from 'vitest';

import { ApiError, apiFetch } from '@/lib/api';

function mockFetch(status: number, body: unknown, contentType = 'application/json') {
  return vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(body === undefined ? null : JSON.stringify(body), {
      status,
      headers: { 'content-type': contentType },
    }),
  );
}

describe('apiFetch', () => {
  it('returns parsed JSON on success', async () => {
    mockFetch(200, { status: 'ok' });
    await expect(apiFetch('/health')).resolves.toEqual({ status: 'ok' });
  });

  it('throws ApiError with the problem+json body', async () => {
    mockFetch(
      409,
      {
        type: 'x',
        title: 'Conflict',
        status: 409,
        code: 'EMAIL_TAKEN',
        detail: 'Email already registered',
      },
      'application/problem+json',
    );
    const err = await apiFetch('/auth/register', { method: 'POST', body: {} }).catch(
      (e: unknown) => e,
    );
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).status).toBe(409);
    expect((err as ApiError).problem?.code).toBe('EMAIL_TAKEN');
    expect((err as ApiError).message).toBe('Email already registered');
  });

  it('treats accepted statuses as data', async () => {
    mockFetch(503, { status: 'down', checks: { database: 'fail' } });
    await expect(apiFetch('/ready', { acceptStatuses: [503] })).resolves.toMatchObject({
      status: 'down',
    });
  });

  it('sends JSON body with content-type and credentials', async () => {
    const spy = mockFetch(200, {});
    await apiFetch('/x', { method: 'POST', body: { a: 1 } });
    const init = spy.mock.calls[0]?.[1];
    expect(init?.method).toBe('POST');
    expect(init?.body).toBe('{"a":1}');
    expect(init?.credentials).toBe('include');
    expect((init?.headers as Record<string, string>)['Content-Type']).toBe('application/json');
  });
});
