import { expect, test, type Page } from '@playwright/test';
import type { EngineStats } from '../src/engine';
import { closestEdge, inside, PORCHES, Solids } from '../src/engine/solids';
import { buildGraph, distanceToRoute, nearestNode, routeLength, shortestPath } from '../src/graph';
import { createStore, mainGate, type Store, type TourState } from '../src/state';
import type { Vec2 } from '../src/types';
import { fixtureLayout, fixturePlaces, layout, places, usingFixture } from './data';

declare global {
  interface Window {
    __tour: { state(): TourState; store: Store; teleport(x: number, y: number): void; clickBuilding(id: string): boolean; stats(): EngineStats | null };
  }
}

const solids = new Solids(layout.buildings, layout.boundary);
const state = (page: Page) => page.evaluate(() => window.__tour.state());
const far = (a: { x: number; y: number }, b: { x: number; y: number }) => Math.hypot(a.x - b.x, a.y - b.y);
const shot = (page: Page, name: string) => page.screenshot({ path: `test-results/${name}.png` });

function watch(page: Page) {
  const problems: string[] = [], urls: string[] = [];
  page.on('pageerror', e => problems.push(e.message));
  page.on('console', m => { if (m.type() === 'error') problems.push(m.text()); });
  page.on('request', r => urls.push(r.url()));
  return { problems, urls };
}
async function open(page: Page, query = '') {
  await page.goto(`/${query}`);
  await page.waitForFunction(() => window.__tour?.stats(), null, { timeout: 25_000 });
  await expect(page.getByTestId('loading')).toHaveCount(0);
}
/** Turns the camera by dragging; positive is clockwise. */
async function turn(page: Page, angle: number) {
  const total = Math.atan2(Math.sin(angle), Math.cos(angle)) / 0.0042;
  for (let i = 0; i < 2; i++) {
    await page.mouse.move(640 - total / 4, 300);
    await page.mouse.down();
    await page.mouse.move(640 + total / 4, 300, { steps: 4 });
    await page.mouse.up();
  }
}
async function hold(page: Page, keys: string[], ms: number) {
  for (const k of keys) await page.keyboard.down(k);
  await page.waitForTimeout(ms);
  for (const k of keys) await page.keyboard.up(k);
}
/** A wall with free ground in front of it, and the way to face it. */
function approach(distance: number) {
  for (const b of layout.buildings) {
    for (let i = 0; i < b.footprint.length; i++) {
      const [ax, ay] = b.footprint[i], [bx, by] = b.footprint[(i + 1) % b.footprint.length], l = Math.hypot(bx - ax, by - ay);
      if (l < 8) continue;
      const nx = (by - ay) / l, ny = -(bx - ax) / l, mx = (ax + bx) / 2, my = (ay + by) / 2;
      const clear = [1, 2, 3, 4, 5, 6, 7, 8].every(k => {
        const p: Vec2 = [mx + (nx * distance * k) / 8, my + (ny * distance * k) / 8], q = solids.resolve(p[0], p[1], 0.41);
        return q && Math.hypot(q[0] - p[0], q[1] - p[1]) < 0.01;
      });
      if (clear) return { building: b, x: mx + nx * distance, y: my + ny * distance, heading: Math.atan2(-nx, -ny) };
    }
  }
  throw new Error('No building has free ground in front of it');
}

test.describe('graph', () => {
  const g = buildGraph(fixtureLayout.graph);

  test('finds the shortest path, its length and the nearest entrance', () => {
    const route = shortestPath(g, 'n1', 'n5')!;
    expect(route.nodes).toEqual(['n1', 'n2', 'n3', 'n4', 'n5']);
    expect(route.length).toBeCloseTo(149 + 45 + 13);
    expect(routeLength(g, route.nodes)).toBeCloseTo(route.length);
    expect(shortestPath(g, 'n1', ['n18', 'n5'])!.nodes.at(-1)).toBe('n5');
    expect(shortestPath(g, 'n1', 'n1')).toEqual({ nodes: ['n1'], length: 0 });
  });
  test('handles missing paths and points off the graph', () => {
    const split = buildGraph({ nodes: [{ id: 'a', x: 0, y: 0 }, { id: 'b', x: 9, y: 0 }], edges: [['a', 'zz']] });
    expect(shortestPath(split, 'a', 'b')).toBeNull();
    expect(shortestPath(split, 'nope', 'b')).toBeNull();
    expect(nearestNode(g, 2, -140)).toBe('n1');
    expect(nearestNode(new Map(), 0, 0)).toBeNull();
    expect(distanceToRoute(g, ['n1', 'n2', 'n3'], 12, -80)).toBeCloseTo(12);
    expect(distanceToRoute(g, [], 0, 0)).toBe(Infinity);
  });
  test('matches a separate shortest-path method on the campus data', () => {
    const campus = buildGraph(layout.graph), start = mainGate(layout).node, dist = new Map([[start, 0]]);
    for (let changed = true; changed;) {
      changed = false;
      for (const [a, b] of layout.graph.edges) for (const [p, q] of [[a, b], [b, a]]) {
        const d = (dist.get(p) ?? Infinity) + routeLength(campus, [p, q]);
        if (d < (dist.get(q) ?? Infinity) - 1e-9) { dist.set(q, d); changed = true; }
      }
    }
    for (const n of layout.graph.nodes) {
      const r = shortestPath(campus, start, n.id);
      expect(r?.length ?? Infinity).toBeCloseTo(dist.get(n.id) ?? Infinity, 3);
    }
  });
});

test.describe('store', () => {
  test('select is the one way to change the selection', () => {
    const s = createStore(fixturePlaces, fixtureLayout);
    expect(s.select({ placeId: 'fixture-office' })).toBe(true);
    expect(s.get()).toMatchObject({ selectedPlaceId: 'fixture-office', selectedBuildingId: 'fixture-tower' });
    expect(s.select({ placeId: 'nope' })).toBe(false);
    expect(s.select({ buildingId: 'nope' })).toBe(false);
    expect(s.get().selectedPlaceId).toBe('fixture-office');
    s.set({ route: ['n1', 'n2'] });
    s.select({ buildingId: 'fixture-tower' });
    expect(s.get().route).toHaveLength(2);
    s.select({ buildingId: 'fixture-hall' }); // two places inside
    expect(s.get()).toMatchObject({ selectedPlaceId: null, selectedBuildingId: 'fixture-hall', route: [] });
    s.select({ placeId: 'fixture-lost' });
    expect(s.get()).toMatchObject({ selectedPlaceId: 'fixture-lost', selectedBuildingId: null });
    s.select(null);
    expect(s.get().selectedPlaceId).toBeNull();
  });
  test('subscribers hear only the keys they asked for', () => {
    const s = createStore(fixturePlaces, fixtureLayout);
    let routes = 0, all = 0;
    const off = s.subscribe(() => routes++, ['route']);
    s.subscribe(() => all++);
    s.set({ player: { x: 1, y: 2, heading: 0 } });
    s.set({ mode: 'walk' }); // no change
    s.set({ route: ['n1'] });
    off();
    s.set({ route: [] });
    expect([routes, all]).toEqual([1, 3]);
  });
});

test('collisions keep a circle outside every building and inside the campus', () => {
  let seed = 5;
  const random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let walk = 0; walk < 300; walk++) {
    const b = layout.buildings[walk % layout.buildings.length], v = b.footprint[Math.floor(random() * b.footprint.length)];
    let [x, y] = solids.freeSpot(v[0] + random() * 12 - 6, v[1] + random() * 12 - 6, 0.4);
    let a = random() * 7;
    for (let i = 0; i < 80; i++) {
      a += random() - 0.5;
      [x, y] = solids.move(x, y, Math.sin(a) * 0.9, Math.cos(a) * 0.9, 0.4);
      for (const o of layout.buildings) if (inside(o.footprint, x, y)) throw new Error(`Inside ${o.id} at ${x}, ${y}`);
      if (layout.boundary.length > 2 && !inside(solids.ground, x, y)) throw new Error(`Left the campus at ${x}, ${y}`);
    }
  }
});

test('one can step out of a gate and back, but no further, and not round the wall', () => {
  const gates = PORCHES.filter(p => layout.gates.some(g => g.id === p.gate));
  test.skip(!gates.length, 'the fixture campus has no such gates');
  let seed = 9;
  const random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  // The north-west lane is looked at from both ends. It leaves the campus at a flat angle, so its mouth is long.
  const ends = gates.flatMap(({ gate, at, mouth }) => (mouth ? [{ gate, at, far: 58, mouth: 0 }, { gate: `${gate}, mouth`, at: mouth, far: 58, mouth: 48 }] : [{ gate, at, far: 45, mouth: 24 }]));
  for (const { gate, at, far, mouth } of ends) {
    // From each spot outside, straight back to the gate line without help from a route.
    const out = Array.from({ length: 4000 }, (_, i): [number, number] => [at[0] + ((i % 80) - 40), at[1] + (Math.floor(i / 80) - 40)]).filter(([x, y]) => inside(solids.ground, x, y) && !inside(layout.boundary, x, y) && closestEdge(layout.boundary, x, y).distance > 1);
    expect(out.length, gate).toBeGreaterThan(150);
    expect(Math.max(...out.map(([x, y]) => Math.hypot(x - at[0], y - at[1])))).toBeLessThan(far);
    const wrong: string[] = [];
    for (let k = 0; k < 400; k++) {
      let [x, y] = out[Math.floor(random() * out.length)], a = random() * 7;
      for (let i = 0; i < 60; i++) {
        a += random() - 0.5;
        const [u, v] = solids.move(x, y, Math.sin(a) * 0.9, Math.cos(a) * 0.9, 0.4);
        if (Math.hypot(u - x, v - y) > 1.6) wrong.push(`thrown from ${x}, ${y}`);
        // The only way between inside and outside is through the gate.
        if (inside(layout.boundary, u, v) !== inside(layout.boundary, x, y) && Math.hypot(u - at[0], v - at[1]) > mouth) wrong.push(`crossed at ${u}, ${v}`);
        if (!inside(solids.ground, u, v)) wrong.push(`got out at ${u}, ${v}`);
        [x, y] = [u, v];
      }
    }
    expect(wrong, gate).toEqual([]);
  }
});

test('the campus wall is found from both sides, at the right distance', () => {
  const yard = new Solids([], [[0, 0], [20, 0], [20, 10], [0, 10]]);
  expect(yard.fence(5, 4, 0, -1, 9)).toBeCloseTo(4);
  expect(yard.fence(5, 4, 0, 1, 9)).toBeCloseTo(6);
  expect(yard.fence(5, 4, 0.6, 0.8, 9)).toBeCloseTo(7.5);
  expect(yard.fence(5, 4, 1, 0, 9)).toBe(9);
});

test('M8: loads cleanly, walks, runs and stays at a playable speed', async ({ page }) => {
  const { problems, urls } = watch(page);
  let bytes = 0;
  page.on('response', async r => { bytes += (await r.body().catch(() => Buffer.alloc(0))).length; });
  await open(page);
  await expect(page.getByTestId('start-hint')).toBeVisible();
  await shot(page, 'start');
  const a = (await state(page)).player;
  await hold(page, ['w'], 2000);
  const b = (await state(page)).player;
  await page.waitForTimeout(300);
  const c = (await state(page)).player;
  await hold(page, ['Shift', 'w'], 2000);
  const d = await state(page);
  expect(far(a, b)).toBeGreaterThan(3);
  expect(far(c, d.player)).toBeGreaterThan(far(a, b) * 1.5);
  await hold(page, ['ArrowUp'], 4000);
  await shot(page, 'walk');
  const stats = (await page.evaluate(() => window.__tour.stats()))!;
  console.log(`\n${usingFixture ? 'fixture' : 'real'} data, ${(bytes / 1e6).toFixed(2)} MB loaded, ${JSON.stringify(stats)}`);
  // A Mac in Low Power Mode caps the browser at 30, which measures as slightly less.
  expect(stats.fps).toBeGreaterThan(28);
  expect(bytes).toBeLessThan(30e6);
  expect(problems).toEqual([]);
  const home = new URL(page.url()).origin + '/';
  expect(urls.filter(u => !u.startsWith(home) && !/^(blob:|data:)/.test(u))).toEqual([]);
});

test('M8: a building stops the player on foot and on the bike', async ({ page }) => {
  await open(page);
  const spot = approach(5), yaw = (await state(page)).player.heading;
  for (const mode of ['walk', 'bike']) {
    await page.evaluate(p => window.__tour.teleport(p.x, p.y), spot);
    if (mode === 'walk') await turn(page, spot.heading - yaw);
    else { await hold(page, ['w'], 150); await page.keyboard.press('e'); }
    await page.evaluate(() => {
      const w = window as unknown as { trail: number[][] };
      w.trail = [];
      window.__tour.store.subscribe(s => w.trail.push([s.player.x, s.player.y]), ['player']);
    });
    await hold(page, ['w'], 5000);
    const trail = await page.evaluate(() => (window as unknown as { trail: Vec2[] }).trail);
    expect((await state(page)).mode).toBe(mode);
    expect(trail.length).toBeGreaterThan(20);
    // The faces of the model are solid, not the outline: one may get onto a porch or into a corridor, but not into the rooms.
    expect(trail.filter(([x, y]) => layout.buildings.some(b => inside(b.footprint, x, y) && closestEdge(b.footprint, x, y).distance > 3.2))).toEqual([]);
    const end = (await state(page)).player;
    expect(far(end, spot)).toBeGreaterThan(3.5);
    await shot(page, `wall-${mode}`);
  }
});

test('keys do nothing while typing, and the player stops when the tab is hidden', async ({ page }) => {
  await open(page);
  await page.evaluate(() => { const i = document.createElement('input'); i.id = 'probe'; i.style.cssText = 'position:fixed;top:0;z-index:9'; document.body.append(i); });
  const before = await state(page);
  await page.focus('#probe');
  await hold(page, ['w', 'Shift'], 600);
  await page.keyboard.type('mwe');
  expect(await page.inputValue('#probe')).toMatch(/mwe$/);
  expect(await state(page)).toEqual(before);
  await page.evaluate(() => {
    document.querySelector<HTMLInputElement>('#probe')!.blur();
    Object.defineProperty(document, 'hidden', { value: true, configurable: true });
    document.dispatchEvent(new Event('visibilitychange'));
  });
  await hold(page, ['w'], 500);
  expect(await state(page)).toEqual(before);
});

test('bike: E mounts and leaves, it is faster than running and it turns', async ({ page }) => {
  await open(page);
  const a = await state(page);
  await page.keyboard.press('e');
  await hold(page, ['w'], 3000);
  await page.keyboard.down('w');
  await hold(page, ['d'], 500);
  await shot(page, 'bike');
  await page.keyboard.up('w');
  const b = await state(page);
  expect(b.mode).toBe('bike');
  expect(far(a.player, b.player)).toBeGreaterThan(14);
  expect(Math.abs(b.player.heading - a.player.heading)).toBeGreaterThan(0.2);
  await page.keyboard.press('e');
  await expect.poll(async () => (await state(page)).mode).toBe('walk');
});

test('clicking a building selects it, and a route is drawn', async ({ page }) => {
  const { problems } = watch(page);
  await open(page);
  const spot = approach(14), graph = buildGraph(layout.graph);
  await page.evaluate(p => window.__tour.teleport(p.x, p.y), spot);
  expect(await page.evaluate(id => window.__tour.clickBuilding(id), spot.building.id)).toBe(true);
  expect((await state(page)).selectedBuildingId).toBe(spot.building.id);
  expect(await page.evaluate(() => window.__tour.clickBuilding('nope'))).toBe(false);
  const route = shortestPath(graph, nearestNode(graph, spot.x, spot.y)!, mainGate(layout).node)!;
  await page.evaluate(r => window.__tour.store.set({ route: r }), route.nodes);
  await page.waitForTimeout(500);
  await shot(page, 'selected');
  const [from, to] = route.nodes.slice(0, 2).map(id => graph.get(id)!);
  await page.evaluate(([x, y]) => window.__tour.teleport(x, y), [from.x, from.y]);
  await turn(page, Math.atan2(to.x - from.x, to.y - from.y) - spot.heading);
  await page.waitForTimeout(500);
  await shot(page, 'route');
  expect(problems).toEqual([]);
});

test('links select a place, and an unknown one still opens the app', async ({ page }) => {
  const { problems } = watch(page), place = places.places.find(p => p.buildingId)!;
  await open(page, `?place=${place.id}`);
  expect(await state(page)).toMatchObject({ selectedPlaceId: place.id, selectedBuildingId: place.buildingId });
  await page.evaluate(() => window.__tour.store.select(null));
  expect(new URL(page.url()).search).toBe('');
  await open(page, '?place=nope');
  expect(await page.evaluate(() => window.__tour.store.get().missingPlaceId)).toBe('nope');
  expect((await state(page)).selectedPlaceId).toBeNull();
  expect(problems).toEqual([]);
});

test('works with the WebGL 2 fallback', async ({ page }) => {
  const { problems } = watch(page);
  await open(page, '?renderer=webgl');
  await hold(page, ['w'], 4000);
  await shot(page, 'webgl');
  const stats = (await page.evaluate(() => window.__tour.stats()))!;
  console.log(`\n${JSON.stringify(stats)}`);
  expect(stats.backend).toBe('webgl2');
  expect(problems).toEqual([]);
});

test('a readable message appears when 3D cannot start', async ({ page }) => {
  await page.route('**/assets/engine-*.js', r => r.abort());
  await page.goto('/');
  await expect(page.getByTestId('app-error')).toContainText('could not start');
  await shot(page, 'error');
  await page.getByRole('button', { name: 'Use the 2D map' }).click();
  await expect(page.getByTestId('map-2d')).toBeVisible();
});

test('phones never download three.js or models', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  const { problems, urls } = watch(page);
  await page.goto('/');
  await expect(page.getByTestId('map-2d')).toBeVisible();
  await page.waitForTimeout(800);
  expect(urls.filter(u => /engine|three|\.glb|draco/.test(u))).toEqual([]);
  expect((await state(page)).mapOpen).toBe(true);
  expect(problems).toEqual([]);
});

test('building models load and replace their blocks', async ({ page }) => {
  const problems: string[] = [];
  page.on('console', m => { if (/warn|error/.test(m.type())) problems.push(m.text()); });
  await open(page);
  await page.waitForFunction(() => window.__tour.stats()?.modelsLeft === 0, null, { timeout: 30_000 });
  const loaded = await page.evaluate(() => performance.getEntriesByType('resource').map(r => /models\/(.+)\.glb/.exec(r.name)?.[1]).filter(Boolean));
  test.skip(!loaded.length, 'No models have been exported yet');
  const b = layout.buildings.find(b => loaded.includes(b.id));
  if (b) {
    const e = b.entrances[0], cx = b.footprint.reduce((s, p) => s + p[0], 0) / b.footprint.length, cy = b.footprint.reduce((s, p) => s + p[1], 0) / b.footprint.length;
    const l = Math.hypot(e.x - cx, e.y - cy) || 1, x = e.x + ((e.x - cx) / l) * 16, y = e.y + ((e.y - cy) / l) * 16, yaw = (await state(page)).player.heading;
    await page.evaluate(p => window.__tour.teleport(p[0], p[1]), [x, y]);
    await turn(page, Math.atan2(cx - x, cy - y) - yaw);
    await page.waitForTimeout(400);
    await shot(page, 'model');
    console.log(`\n${loaded.length} models, ${b.id}: ${JSON.stringify(await page.evaluate(() => window.__tour.stats()))}`);
  }
  expect(problems).toEqual([]);
});

test('a narrow window on a computer says how to get 3D, and widening it starts 3D', async ({ page }) => {
  await page.setViewportSize({ width: 650, height: 800 });
  const { problems } = watch(page);
  await page.goto('/');
  await expect(page.getByTestId('map-2d')).toBeVisible();
  await expect(page.locator('#widen')).toBeVisible();
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.waitForFunction(() => window.__tour?.stats(), null, { timeout: 60_000 });
  await expect(page.locator('#widen')).toHaveCount(0);
  expect((await state(page)).mapOpen).toBe(false);
  expect(problems).toEqual([]);
});
