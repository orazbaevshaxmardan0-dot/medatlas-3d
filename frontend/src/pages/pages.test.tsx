import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';

import { setLocale } from '@/lib/i18n';
import { renderRoute } from '@/test/render';

function mockReady(status: number, body: unknown) {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } }),
  );
}

describe('pages', () => {
  it('landing renders the Uzbek title by default', () => {
    setLocale('uz');
    renderRoute('/');
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Anatomiyani');
  });

  it('language switch changes the UI to English', async () => {
    setLocale('uz');
    renderRoute('/');
    await userEvent.click(screen.getByRole('button', { name: 'en' }));
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Learn anatomy in 3D');
    setLocale('uz');
  });

  it('status page shows operational dependencies', async () => {
    setLocale('en');
    mockReady(200, { status: 'ok', checks: { database: 'ok', redis: 'ok' } });
    renderRoute('/status');
    expect(await screen.findAllByText('Operational')).toHaveLength(3);
    setLocale('uz');
  });

  it('status page shows a failing dependency from a 503', async () => {
    setLocale('en');
    mockReady(503, { status: 'down', checks: { database: 'ok', redis: 'fail' } });
    renderRoute('/status');
    expect(await screen.findByText('Unavailable')).toBeInTheDocument();
    expect(screen.getAllByText('Operational')).toHaveLength(2);
    setLocale('uz');
  });

  it('status page reports an unreachable API', async () => {
    setLocale('en');
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'));
    renderRoute('/status');
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not reach the API');
    setLocale('uz');
  });

  it('unknown routes show 404', () => {
    setLocale('en');
    renderRoute('/nope');
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Page not found');
    setLocale('uz');
  });
});
