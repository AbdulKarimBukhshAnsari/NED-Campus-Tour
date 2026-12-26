import { expect, test } from '@playwright/test';
import { readFileSync } from 'node:fs';
const layout = JSON.parse(readFileSync(new URL('../../data/layout.json', import.meta.url), 'utf8'));

test('F opens a nearby building and visited places are counted and kept', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', e => errors.push(String(e)));
  await page.goto('/');
  await page.waitForFunction(() => (window as any).__tour?.stats(), null, { timeout: 60000 });
  const b = layout.buildings.find((b: any) => b.id === 'library'), e = b.entrances[0];
  await page.evaluate(([x, y]) => (window as any).__tour.teleport(x, y), [e.x, e.y]);
  await expect(page.locator('.found')).not.toContainText('visited: 0 ');
  const action = page.locator('.near-do');
  await expect(action).toBeVisible();
  // Someone may be walking past, and people come first.
  await expect(action).toContainText('About', { timeout: 20000 });
  await page.keyboard.press('f');
  await expect.poll(() => page.evaluate(() => (window as any).__tour.state().selectedBuildingId)).not.toBeNull();
  await page.reload();
  await expect(page.locator('.found')).not.toContainText('visited: 0 ', { timeout: 60000 });
  expect(errors).toEqual([]);
});
