import { expect, test } from '@playwright/test';

import { registerVerified } from './helpers';

test('@smoke guests are sent to login from signed-in pages', async ({ page }) => {
  await page.goto('/app/quiz');
  await expect(page).toHaveURL(/\/login\?next=/);
});

test('students cannot open the admin panel', async ({ page }) => {
  await registerVerified(page, 'noadmin');
  await page.goto('/admin');
  await expect(page.getByText('Bu sahifaga ruxsatingiz yoʻq.')).toBeVisible();
  await expect(page.getByRole('link', { name: 'Admin' })).toHaveCount(0);
});

test('language switch changes the interface to English and back', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'en' }).click();
  await expect(page.getByRole('link', { name: 'Open the 3D Atlas', exact: false })).toBeVisible();
  await page.getByRole('button', { name: 'uz' }).click();
  await expect(page.getByRole('link', { name: '3D Atlasni ochish' })).toBeVisible();
});
