import { expect, test } from '@playwright/test';

import { expectNoA11yViolations, registerVerified } from './helpers';

/** NFR-07: WCAG 2.1 AA (outside the canvas) on every MVP page, guest and signed in. */

for (const path of ['/', '/login', '/register', '/forgot-password', '/explorer', '/status']) {
  test(`a11y guest ${path}`, async ({ page }) => {
    await page.goto(path);
    await expect(page.getByRole('main')).toBeVisible();
    await page.waitForLoadState('networkidle');
    await expectNoA11yViolations(page);
  });
}

test('a11y signed-in pages', async ({ page }) => {
  await registerVerified(page, 'a11y');
  for (const path of ['/app', '/app/quiz', '/app/settings', '/explorer']) {
    await page.goto(path);
    await page.waitForLoadState('networkidle');
    await expectNoA11yViolations(page);
  }
  await page.goto('/app/quiz');
  await page.getByRole('button', { name: 'Boshlash' }).first().click();
  await expect(page.getByRole('timer')).toBeVisible();
  await expectNoA11yViolations(page);
});

test('@smoke keyboard: the first Tab stop skips to the content', async ({ page, browserName }) => {
  // WebKit, like Safari by default, does not put links in the Tab order (Option+Tab does).
  test.skip(browserName === 'webkit', 'Safari Tab order skips links by default');
  await page.goto('/explorer');
  const search = page.getByPlaceholder('Suyak nomi: lotin, oʻzbek yoki ingliz');
  await expect(search).toBeVisible();
  await page.waitForLoadState('networkidle');
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link', { name: 'Asosiy qismga oʻtish' })).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('#content')).toBeFocused();
  await page.keyboard.press('Tab');
  // Past the header: the next stop is the first control of the page, the structure search.
  await expect(search).toBeFocused();
});
