import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { defineConfig, devices } from '@playwright/test';

import { OUTBOX } from './e2e/paths';

/**
 * E2E (SRS §8, NFR-06, NFR-07). Starts its own backend on :8001 against a throw-away
 * database `<POSTGRES_DB>_e2e` (re-created on every run) and a Vite dev server on :5174,
 * so the developer's servers on :8000/:5173 and their data are untouched.
 * AI providers are the offline fakes: no API keys, no paid calls.
 */
const here = path.dirname(fileURLToPath(import.meta.url));
const API = 'http://localhost:8001/api/v1';
const WEB = 'http://localhost:5174';

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  forbidOnly: !!process.env.CI,
  reporter: process.env.CI ? [['github'], ['html', { open: 'never' }]] : 'list',
  timeout: 60_000,
  expect: { timeout: 10_000 },
  use: {
    baseURL: WEB,
    locale: 'uz-UZ',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'firefox', use: { ...devices['Desktop Firefox'] }, grep: /@smoke/ },
    { name: 'webkit', use: { ...devices['Desktop Safari'] }, grep: /@smoke/ },
    {
      name: 'tablet',
      use: { ...devices['Desktop Chrome'], viewport: { width: 768, height: 1024 } },
      grep: /@smoke/,
    },
  ],
  webServer: [
    {
      command: 'uv run python -m tests.e2e_server --port 8001',
      cwd: path.join(here, '..', 'backend'),
      url: `${API}/health`,
      timeout: 180_000,
      reuseExistingServer: false,
      stdout: 'pipe',
      env: {
        APP_ENV: 'test',
        POSTGRES_DB: `${process.env.POSTGRES_DB ?? 'medatlas'}_e2e`,
        REDIS_URL: process.env.E2E_REDIS_URL ?? 'redis://127.0.0.1:6379/1',
        LLM_PROVIDER: 'fake',
        EMBEDDING_PROVIDER: 'fake',
        EMAIL_PROVIDER: 'file',
        EMAIL_OUTBOX_DIR: OUTBOX,
        APP_PUBLIC_URL: WEB,
        APP_CORS_ORIGINS: WEB,
        CONTENT_EXPOSE_DRAFTS: 'true',
        // Several sign-ups a minute from one IP; the limit itself is covered by backend tests.
        AUTH_RATE_LIMIT_PER_MINUTE: '100',
        // Plain http: WebKit (like Safari) drops Secure cookies on http://localhost.
        AUTH_COOKIE_SECURE: 'false',
      },
    },
    {
      // --bypass-lock: a developer's own dev server on :5173 may be running at the same time
      command: 'npx vite --port 5174 --strictPort --bypass-lock',
      url: WEB,
      timeout: 120_000,
      reuseExistingServer: false,
      env: { VITE_API_BASE_URL: API },
    },
  ],
});
