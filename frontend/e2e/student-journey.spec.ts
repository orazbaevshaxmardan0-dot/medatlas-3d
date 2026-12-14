import { expect, type Page, test } from '@playwright/test';

import { registerVerified } from './helpers';

/** SRS §8: register → Explorer → select a bone → AI question (fake LLM) → quiz → dashboard. */

async function answerVisibleQuestion(page: Page): Promise<void> {
  const main = page.getByRole('main');
  const radios = main.getByRole('radio');
  const boxes = main.getByRole('checkbox');
  const selects = main.getByRole('combobox');
  if ((await radios.count()) > 0) {
    await radios.first().check();
  } else if ((await boxes.count()) > 0) {
    await boxes.first().check();
  } else if ((await selects.count()) > 0) {
    for (let i = 0; i < (await selects.count()); i++) {
      await selects.nth(i).selectOption({ index: 1 });
    }
  }
  // find_in_3d questions stay unanswered: clicking a mesh by pixel is not stable in CI.
}

test('@smoke student journey: register, explore, ask the tutor, take a quiz, see the dashboard', async ({
  page,
}) => {
  await registerVerified(page, 'journey');

  // Explorer: pick a bone from the accessible list; the info panel follows.
  await page.goto('/explorer');
  await page.getByPlaceholder('Suyak nomi: lotin, oʻzbek yoki ingliz').fill('scaphoideum');
  await page
    .getByRole('button', { name: /Os scaphoideum|Qayiqsimon/ })
    .first()
    .click();
  await expect(page.locator('#info-title')).toContainText(/Qayiqsimon|scaphoideum/i);

  // AI tutor with the offline fake provider: an answer with a source.
  await page.getByLabel('Savolingiz').fill('Qayiqsimon suyak qaysi suyaklar bilan birikadi?');
  await page.getByRole('button', { name: 'Yuborish' }).click();
  const tutor = page.getByRole('region', { name: 'AI tutor' });
  // The answer cites the knowledge base: Gray's "Anatomy of the Human Body (1918)".
  await expect(tutor.getByText(/Anatomy of the Human Body \(1918\)/).first()).toBeVisible({
    timeout: 20_000,
  });

  // Quiz: the carpal bones quiz, answer what can be answered by keyboard/mouse, submit.
  await page.goto('/app/quiz');
  const card = page.getByRole('listitem').filter({ hasText: 'Kaft usti suyaklari' });
  await card.getByRole('button', { name: 'Boshlash' }).click();
  await expect(page).toHaveURL(/\/app\/quiz\/[0-9a-f-]+$/);
  const total = await page
    .getByRole('navigation', { name: 'Savollar' })
    .getByRole('button')
    .count();
  for (let i = 0; i < total; i++) {
    await answerVisibleQuestion(page);
    if (i < total - 1) await page.getByRole('button', { name: 'Keyingi savol' }).click();
  }
  await page.getByRole('button', { name: 'Yakunlash' }).first().click();
  await expect(page).toHaveURL(/\/result$/);
  await expect(page.getByText(/%/).first()).toBeVisible();

  // Dashboard counts the submitted attempt.
  await page.goto('/app');
  await expect(page.getByRole('main')).toContainText(/Testlar\s*1\b/);
});
