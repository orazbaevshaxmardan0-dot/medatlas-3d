import { defineConfig, devices } from '@playwright/test';

/**
 * Smoke test of a running production stack (docker-compose.prod.yml), e.g. before a pilot:
 *   $env:PROD_URL="https://medatlas.example.uz"; npx playwright test -c playwright.prod.config.ts
 * Against the local stack on https://localhost:8443 its temporary self-signed certificate is
 * accepted with PROD_INSECURE_TLS=1; never set that for a real domain.
 * It registers one throw-away account (smoke-…@example.com) and sends one pilot feedback.
 */
const base = process.env.PROD_URL ?? 'https://localhost:8443';

export default defineConfig({
  testDir: './e2e-prod',
  workers: 1,
  retries: 0,
  reporter: 'list',
  timeout: 60_000,
  expect: { timeout: 15_000 },
  use: {
    baseURL: base,
    locale: 'uz-UZ',
    ignoreHTTPSErrors:
      process.env.PROD_INSECURE_TLS === '1' && new URL(base).hostname === 'localhost',
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
