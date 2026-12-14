import { expect, type Page, test } from '@playwright/test';

/**
 * Collects CSP violations, page errors and failed requests: the production CSP is strict
 * (no inline code). Anonymous page loads try /auth/refresh first; its 401 (no cookie yet)
 * is expected, every other failed response is not.
 */
function watch(page: Page): () => string[] {
  const problems: string[] = [];
  page.on('pageerror', (e) => problems.push(`pageerror: ${e.message}`));
  page.on('console', (m) => {
    if (m.type() === 'error' && !m.text().startsWith('Failed to load resource'))
      problems.push(`console: ${m.text()}`);
  });
  page.on('response', (r) => {
    const path = new URL(r.url()).pathname;
    if (r.status() >= 400 && !(r.status() === 401 && path === '/api/v1/auth/refresh'))
      problems.push(`${r.status()} ${path}`);
  });
  return () => problems;
}

test('security headers, HTTPS redirect target and hidden metrics', async ({ request }) => {
  const res = await request.get('/');
  expect(res.status()).toBe(200);
  const h = res.headers();
  expect(h['strict-transport-security']).toContain('max-age=31536000');
  expect(h['content-security-policy']).toContain("script-src 'self' 'wasm-unsafe-eval';");
  expect(h['x-content-type-options']).toBe('nosniff');
  expect(h['x-frame-options']).toBe('DENY');

  const api = await request.get('/api/v1/ready');
  expect(await api.json()).toMatchObject({ status: 'ok' });
  expect(api.headers()['content-security-policy']).toContain("default-src 'none'");
  expect(api.headers()['strict-transport-security']).toBeDefined();

  const metrics = await request.get('/metrics');
  expect(await metrics.text()).not.toContain('medatlas_http_requests_total');
  const asset = await request.get(
    (await res.text()).match(/src="(\/assets\/[^"]+\.js)"/)?.[1] ?? '/missing',
  );
  expect(asset.headers()['cache-control']).toContain('immutable');
});

test('a new student explores the 3D model, edits the profile and sends pilot feedback', async ({
  page,
}) => {
  const problems = watch(page);
  await page.goto('/explorer');
  await expect(page.locator('canvas').first()).toBeVisible();
  await page.getByPlaceholder('Suyak nomi: lotin, oʻzbek yoki ingliz').fill('scaphoideum');
  await page
    .getByRole('button', { name: /Os scaphoideum|Qayiqsimon/ })
    .first()
    .click();
  await expect(page.locator('#info-title')).toContainText(/Qayiqsimon|scaphoideum/i);

  const email = `smoke-${Date.now()}@example.com`;
  await page.goto('/register');
  await page.getByLabel('Ism va familiya').fill('Smoke Test');
  await page.getByLabel('Email').fill(email);
  await page.getByLabel('Parol').fill('smoke-only-passphrase-42');
  await page.getByRole('checkbox').check();
  await page.getByRole('button', { name: 'Hisob yaratish' }).click();
  await expect(page).toHaveURL(/\/explorer/);

  await page.goto('/app/settings');
  await page.getByRole('combobox', { name: 'Kurs' }).selectOption('2');
  await page.getByRole('button', { name: 'Profilni saqlash' }).click();
  await expect(page.getByRole('status')).toHaveText('Saqlandi.');

  await page.getByRole('button', { name: 'Fikr bildirish' }).click();
  const dialog = page.getByRole('dialog', { name: 'Pilot: fikringiz' });
  await dialog.getByLabel('Xabar').fill('Production smoke test');
  await dialog.getByRole('button', { name: 'Yuborish' }).click();
  await expect(dialog.getByRole('status')).toContainText('Rahmat');

  // Reload keeps the session (refresh cookie: Secure, HttpOnly, over HTTPS).
  await page.reload();
  await expect(page.getByRole('button', { name: 'Fikr bildirish' })).toBeVisible();

  expect(problems(), problems().join('\n')).toEqual([]);
});
