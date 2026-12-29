import { expect, test, type Page } from '@playwright/test';
import type { EngineStats } from '../src/engine';
import type { LifeState } from '../src/engine/life';
import { closestEdge, inside } from '../src/engine/solids';
import { layout } from './data';

type Tour = { stats(): EngineStats | null; teleport(x: number, y: number): void; state(): { player: { x: number; y: number } } };
type Tested = Window & { __tour?: Tour; __life(): LifeState };

const failures = (page: Page) => {
  const list: string[] = [];
  page.on('pageerror', e => list.push(e.message));
  page.on('console', m => { if (m.type() === 'error') list.push(m.text()); });
  return list;
};
async function open(page: Page, query = '') {
  await page.goto(`/${query}`);
  await page.waitForFunction(() => (window as unknown as Tested).__tour?.stats(), null, { timeout: 30_000 });
}
const life = (page: Page) => page.evaluate(() => (window as unknown as Tested).__life());
const go = (page: Page, x: number, y: number) => page.evaluate(([x, y]) => (window as unknown as Tested).__tour!.teleport(x, y), [x, y]);
/** Name of the building that a point is in, unless it is within `slack` metres of the wall. */
const building = (x: number, y: number, slack = 0) => layout.buildings.find(b => b.footprint.length > 2 && inside(b.footprint, x, y) && closestEdge(b.footprint, x, y).distance > slack)?.name;

for (const [name, query] of [['WebGPU', ''], ['WebGL 2', '?renderer=webgl']] as const) {
  test(`people, cats and buses stay outside buildings over time (${name})`, async ({ page }) => {
    const errors = failures(page);
    await open(page, query);
    const places = layout.graph.nodes.filter((_, i, all) => i % Math.ceil(all.length / 4) === 0);
    let seen = 0, moved = 0;
    for (const n of places) {
      await go(page, n.x, n.y);
      await page.waitForTimeout(400);
      let before: LifeState | null = null;
      for (let k = 0; k < 5; k++) {
        const now = await life(page);
        for (const p of [...now.people, ...now.cats]) expect(building(p.x, p.y), `someone at ${p.x.toFixed(1)}, ${p.y.toFixed(1)}`).toBeUndefined();
        for (const b of now.buses) expect(building(b.x, b.y), `a bus at ${b.x.toFixed(1)}, ${b.y.toFixed(1)}`).toBeUndefined();
        if (before) moved += now.people.filter((p, i) => before!.people[i] && Math.hypot(p.x - before!.people[i].x, p.y - before!.people[i].y) > 0.2).length;
        before = now;
        seen += now.people.length;
        await page.waitForTimeout(450);
      }
    }
    expect(seen).toBeGreaterThan(100);
    expect(moved).toBeGreaterThan(20);
    expect(errors).toEqual([]);
  });
}

test('walkers never hold up the visitor', async ({ page }) => {
  await open(page);
  // Stand in the way of someone and walk through the spot where they are: the visitor must keep moving.
  await go(page, 150, -20);
  await page.waitForTimeout(600);
  const someone = (await life(page)).people.find(p => p.fade > 0.9 && !building(p.x, p.y))!;
  await go(page, someone.x, someone.y);
  const from = await page.evaluate(() => (window as unknown as Tested).__tour!.state().player);
  let best = 0;
  for (const key of ['w', 's', 'a', 'd']) {
    await page.keyboard.down(key);
    await page.waitForTimeout(900);
    await page.keyboard.up(key);
    const at = await page.evaluate(() => (window as unknown as Tested).__tour!.state().player);
    best = Math.max(best, Math.hypot(at.x - from.x, at.y - from.y));
  }
  expect(best).toBeGreaterThan(1);
});

test('with reduced motion nobody walks and the buses stand still', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await open(page);
  await go(page, 150, -20);
  await page.waitForTimeout(1500);
  const a = await life(page);
  await page.waitForTimeout(1500);
  const b = await life(page);
  expect(a.people.length).toBeGreaterThan(5);
  // Someone may still fade in on a free bench, which shifts the list, so people are matched by place: nobody who was there may have left it.
  const moved = a.people.map(p => Math.min(...b.people.map(q => Math.hypot(p.x - q.x, p.y - q.y))));
  console.log(`${a.people.length} people, then ${b.people.length}; largest step ${Math.max(...moved).toFixed(3)} m`);
  expect(Math.max(...moved)).toBeLessThan(0.25);
  a.buses.forEach((p, i) => expect(Math.hypot(p.x - b.buses[i].x, p.y - b.buses[i].y)).toBeLessThan(0.05));
});
