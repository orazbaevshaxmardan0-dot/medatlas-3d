import fs from 'node:fs';
import path from 'node:path';

import AxeBuilder from '@axe-core/playwright';
import { expect, type Page } from '@playwright/test';

import { OUTBOX } from './paths';

export const PASSWORD = 'e2e-only-passphrase-42';

export function uniqueEmail(tag: string): string {
  return `e2e-${tag}-${Date.now()}-${Math.random().toString(36).slice(2, 6)}@example.com`;
}

/** Newest link for `email` in the file outbox (EMAIL_PROVIDER=file), e.g. /verify-email#token=… */
export async function linkFromOutbox(email: string, pathPrefix: string): Promise<string> {
  let link: string | undefined;
  await expect
    .poll(
      () => {
        const files = fs.existsSync(OUTBOX) ? fs.readdirSync(OUTBOX).sort().reverse() : [];
        for (const f of files) {
          const msg = JSON.parse(fs.readFileSync(path.join(OUTBOX, f), 'utf8')) as {
            to: string;
            body: string;
          };
          if (msg.to !== email) continue;
          const match = msg.body.match(/https?:\/\/\S+/);
          if (match && new URL(match[0]).pathname === pathPrefix) {
            link = match[0];
            return true;
          }
        }
        return false;
      },
      { message: `no ${pathPrefix} email for ${email}` },
    )
    .toBe(true);
  if (link === undefined) throw new Error('unreachable: poll succeeded without a link');
  const url = new URL(link);
  return `${url.pathname}${url.search}${url.hash}`; // tokens travel in the #fragment
}

/** Registers through the UI and confirms the email; ends signed in on /explorer. */
export async function registerVerified(page: Page, tag: string): Promise<string> {
  const email = uniqueEmail(tag);
  await page.goto('/register');
  await page.getByLabel('Ism va familiya').fill('E2E Talaba');
  await page.getByLabel('Email').fill(email);
  await page.getByLabel('Parol').fill(PASSWORD);
  await page.getByRole('checkbox').check();
  await page.getByRole('button', { name: 'Hisob yaratish' }).click();
  await expect(page).toHaveURL(/\/explorer/);
  await page.goto(await linkFromOutbox(email, '/verify-email'));
  await expect(page.getByText('Email tasdiqlandi.')).toBeVisible();
  return email;
}

/** WCAG 2.1 A/AA axe scan (NFR-07). The WebGL canvas is excluded: it has its own text list. */
export async function expectNoA11yViolations(page: Page): Promise<void> {
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
    .exclude('canvas')
    .analyze();
  const summary = results.violations.map(
    (v) => `${v.id} (${v.impact}): ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`,
  );
  expect(summary, summary.join('\n')).toEqual([]);
}
