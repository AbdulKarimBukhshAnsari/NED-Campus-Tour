import { expect, test, type Browser, type Page } from '@playwright/test';
import { buildGraph, routeLength, shortestPath } from '../src/graph';
import { canteens, centre } from '../src/map/names';
import { buildIndex, search, words } from '../src/map/search';
import { mainGate, type Store, type TourState } from '../src/state';
import type { Place } from '../src/types';
import { fixturePlaces, layout, places, usingFixture } from './data';

type Tour = { state(): TourState; store: Store; teleport(x: number, y: number): void; clickBuilding(id: string): boolean; stats(): unknown };

const graph = buildGraph(layout.graph), gate = mainGate(layout), index = buildIndex(places);
const edges = new Set(layout.graph.edges.flatMap(([a, b]) => [`${a} ${b}`, `${b} ${a}`]));
const building = (id: string | null) => layout.buildings.find(b => b.id === id);
const located = places.places.filter(p => p.buildingId);
const place = (id: string) => places.places.find(p => p.id === id)!;
const best = (from: string, id: string) => shortestPath(graph, from, building(id)!.entrances.map(e => e.node))!;
const crowded = [...new Set(located.map(p => p.buildingId!))].find(id => located.filter(p => p.buildingId === id).length > 1)!;

const state = (page: Page) => page.evaluate(() => (window as unknown as { __tour: Tour }).__tour.state());
const select = (page: Page, placeId: string) => page.evaluate(id => { (window as unknown as { __tour: Tour }).__tour.store.select({ placeId: id }); }, placeId);
const shot = (page: Page, name: string) => page.screenshot({ path: `test-results/map-${name}.png` });
const PHONE = { viewport: { width: 375, height: 812 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 };

function watch(page: Page) {
  const problems: string[] = [], urls: string[] = [];
  page.on('pageerror', e => problems.push(e.message));
  page.on('console', m => { if (m.type() === 'error') problems.push(m.text()); });
  page.on('request', r => urls.push(r.url()));
  return { problems, urls };
}
async function phone(browser: Browser, baseURL: string | undefined, query = '') {
  const context = await browser.newContext({ ...PHONE, baseURL }), page = await context.newPage(), log = watch(page);
  await page.goto(`/${query}`);
  await expect(page.getByTestId('map-2d')).toBeVisible();
  return { page, context, ...log };
}
async function desktop(page: Page, query = '') {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto(`/${query}`);
  await page.waitForFunction(() => (window as unknown as { __tour: Tour }).__tour?.stats(), null, { timeout: 30_000 });
  await expect(page.getByTestId('loading')).toHaveCount(0);
}
const near = (a: number, b: number, within: number) => expect(Math.abs(a - b)).toBeLessThanOrEqual(within);
function validRoute(route: readonly string[], buildingId: string) {
  expect(building(buildingId)!.entrances.map(e => e.node)).toContain(route.at(-1));
  for (let i = 1; i < route.length; i++) expect(edges.has(`${route[i - 1]} ${route[i]}`)).toBe(true);
}

test.describe('search.ts', () => {
  const at = (query: string, id: string, kind?: string) => search(index, query).results.findIndex(r => (kind === 'task' ? r.id : r.placeId) === id && (!kind || r.kind === kind));

  test('M1.1 every place name is in the first 3 results', () => {
    expect(places.places.filter(p => { const i = at(p.name, p.id); return i < 0 || i > 2; }).map(p => p.name)).toEqual([]);
  });
  test('M1.2 every alias finds its place in the first 5 results', () => {
    expect(places.places.flatMap(p => p.aliases.filter(a => { const i = at(a, p.id); return i < 0 || i > 4; }).map(a => `${a} > ${p.id}`))).toEqual([]);
  });
  test('M1.3 case, extra spaces and hyphens change nothing', () => {
    const all = [...places.places.flatMap(p => [p.name, ...p.aliases]), ...places.tasks.flatMap(t => [t.title, ...t.keywords])];
    const ids = (q: string) => search(index, q).results.map(r => `${r.kind} ${r.id}`);
    for (const q of all) {
      const want = ids(q);
      for (const variant of [q.toUpperCase(), q.toLowerCase(), `  ${q.replace(/ /g, '   ')} `, q.replace(/ /g, '-'), q.replace(/-/g, ' ')]) expect(ids(variant), variant).toEqual(want);
      if (q.includes('-')) expect(ids(q.replace(/-/g, '')), q).toContain(want[0]);
    }
  });
  test('M1.5 nonsense finds nothing', () => { expect(search(index, 'zzzzqq')).toEqual({ results: [], status: 'none' }); });
  test('U1.1 every task title and keyword finds the task in the first 3 results', () => {
    expect(places.tasks.flatMap(t => [t.title, ...t.keywords].filter(q => { const i = at(q, t.id, 'task'); return i < 0 || i > 2; }).map(q => `${q} > ${t.id}`))).toEqual([]);
  });
  test('U1.3 and U1.4 bus pass and documents', () => {
    expect(search(index, 'bus pass').results[0]).toMatchObject({ kind: 'task', placeId: 'student-affairs' });
    const wanted = places.tasks.filter(t => [t.title, ...t.keywords].some(k => words(k).includes('documents'))).map(t => t.id);
    const got = search(index, 'documents').results.filter(r => r.kind === 'task');
    expect(wanted.length).toBeGreaterThan(1);
    expect(got.map(r => r.id).sort()).toEqual([...wanted].sort());
  });
  test('U1.6 every task has a source and a known place', () => {
    expect(places.tasks.filter(t => !t.sources.length || !place(t.placeId)).map(t => t.id)).toEqual([]);
  });
  test('U2 class codes, on the fixture because the campus data has none', () => {
    const fake = buildIndex(fixturePlaces);
    for (const q of ['X1', 'x1', 'X-1', 'X 1']) expect(search(fake, q).results[0], q).toMatchObject({ kind: 'class', id: 'fixture-room-x1' });
    expect(search(fake, 'x10').results[0].id).toBe('fixture-room-x10');
    for (const q of ['J1', 'j-1', 'J 1', 'class in J1', 'X2']) expect(search(fake, q), q).toEqual({ results: [], status: 'code' });
    for (const p of places.places.filter(p => p.type === 'classroom')) for (const q of [p.name, ...p.aliases]) expect(search(index, q).results[0], q).toMatchObject({ kind: 'class', placeId: p.id });
  });
  test('typing slips and whole sentences still work', () => {
    const first = (q: string) => search(index, q).results[0]?.placeId;
    for (const [q, id] of [['libary', 'library'], ['cafetaria', 'cafeteria-students'], ['registar', 'registrar-office'], ['transcirpt', 'examinations'], ['scolarship', 'student-affairs'],
      ['bus ka pass kahan milega', 'student-affairs'], ['where is the mosque', 'mosque'], ['mujhe library card banwana hai', 'library-circulation']]) expect(first(q), q).toBe(id);
  });
  test('the canteens are found by the names students use', () => {
    const first = (q: string) => search(index, q).results[0]?.placeId, all = (q: string) => search(index, q).results.map(r => r.placeId);
    for (const q of ['SFC', 'sfc canteen', 'Students Facilities Centre']) expect(first(q), q).toBe('food-centre');
    for (const q of ['GCR canteen', 'G.C.R canteen', 'Girls Common Room canteen']) expect(first(q), q).toBe('canteen-gcr');
    expect(first('mech corner')).toBe('canteen-mech-corner');
    expect(all('GCR').sort()).toEqual(['canteen-gcr', 'girls-common-room']);
    const food = places.places.filter(p => p.type === 'food').map(p => p.id);
    for (const q of ['canteen', 'food', 'khana', 'cafeteria', 'lunch']) expect(all(q), q).toEqual(expect.arrayContaining(food));
  });
  test('it is quick', () => {
    const start = performance.now();
    for (const p of places.places) search(index, p.name + 'x');
    expect((performance.now() - start) / places.places.length).toBeLessThan(20);
  });
});

test('M3.6 every building with a place can be reached from the main gate', () => {
  for (const p of located) validRoute(best(gate.node, p.buildingId!).nodes, p.buildingId!);
});

test('M1 the search box: keyboard, mouse, nothing found, unknown code', async ({ browser, baseURL }) => {
  const { page, context, problems } = await phone(browser, baseURL), input = page.getByTestId('search-input'), results = page.getByTestId('search-result');
  await input.tap();
  await expect(results.first()).toHaveAttribute('data-kind', 'task');
  await shot(page, 'phone-suggestions');
  const slow = await page.evaluate(async () => {
    const i = document.querySelector<HTMLInputElement>('[data-testid=search-input]')!, t = performance.now();
    i.value = 'library';
    i.dispatchEvent(new Event('input'));
    await new Promise(requestAnimationFrame);
    return performance.now() - t;
  });
  expect(slow).toBeLessThan(200);
  await expect(results.first()).toHaveAttribute('data-place-id', /library/);
  await input.fill('zzzzqq');
  await expect(page.getByTestId('search-message')).toContainText('Nothing found');
  expect(await page.locator('[data-testid=search-result][data-kind=task]').count()).toBeGreaterThanOrEqual(3);
  await shot(page, 'phone-nothing');
  await input.fill('J9');
  await expect(page.getByTestId('search-message')).toContainText("We don't know this code yet");
  await expect(results).toHaveCount(0);
  // The old hostels are not class rooms: the entry says what became of them.
  if (!usingFixture) {
    await input.fill('J-1');
    await expect(results.first()).toHaveAttribute('data-place-id', 'old-hostels-j');
    await expect(results.first()).not.toHaveAttribute('data-kind', 'class');
  }
  await input.fill('documents');
  await shot(page, 'phone-documents');
  await input.press('Enter');
  expect((await state(page)).selectedPlaceId).toBeNull();
  await input.fill('canteen');
  await input.press('ArrowDown');
  await input.press('ArrowDown');
  const active = await input.getAttribute('aria-activedescendant'), id = await page.locator(`#${active}`).getAttribute('data-place-id');
  await expect(results.nth(1)).toHaveAttribute('aria-selected', 'true');
  await input.press('Enter');
  expect((await state(page)).selectedPlaceId).toBe(id);
  expect(problems).toEqual([]);
  await context.close();
});

test('M6 every card is honest and complete', async ({ browser, baseURL }) => {
  const { page, context, problems } = await phone(browser, baseURL), rank = ['approximate', 'likely', 'confirmed'];
  await expect(page.getByTestId('attribution')).toContainText('Unofficial');
  await expect(page.getByTestId('attribution')).toContainText('OpenStreetMap');
  for (const p of places.places) {
    await select(page, p.id);
    const card = page.getByTestId('place-card'), b = building(p.buildingId);
    const level = b ? rank[Math.min(rank.indexOf(p.confidence), rank.indexOf(b.confidence.position))] : p.confidence;
    const got = await card.evaluate(c => ({
      id: c.getAttribute('data-place-id'), text: (c as HTMLElement).innerText, accuracy: c.querySelector('[data-testid=accuracy]')!.textContent!,
      links: [...c.querySelectorAll('a')].map(a => a.getAttribute('href')), route: !!c.querySelector('[data-testid=route-button]'),
    }));
    expect(got.id).toBe(p.id);
    expect(got.text).toContain(p.name);
    expect(got.accuracy).toContain(level);
    expect(got.text).not.toMatch(/null|undefined/);
    expect(got.text).toContain(p.checked);
    expect(got.links).toEqual(expect.arrayContaining(p.sources.map(s => (s.startsWith('osm:') ? s.replace('osm:', 'https://www.openstreetmap.org/') : s))));
    if (p.floor === null || p.room === null) expect(got.text).toContain('not confirmed');
    expect(got.route).toBe(!!b);
    if (b) expect(got.text).toContain({ confirmed: 'modelled from campus videos', likely: 'probably this building', approximate: 'typical campus style' }[b.confidence.look]!);
    if (!b) expect(got.text).toContain('Location not confirmed');
    await expect(page.locator('[aria-current=true]')).toHaveCount(b ? 1 : 0);
  }
  await select(page, places.places.find(p => !p.buildingId)!.id);
  await shot(page, 'phone-unlocated');
  expect(problems).toEqual([]);
  await context.close();
});

test('M2 and M5 a phone tap lists every place in a building, Escape clears it', async ({ browser, baseURL }) => {
  const { page, context } = await phone(browser, baseURL);
  await shot(page, 'phone-start');
  const inside = located.filter(p => p.buildingId === crowded);
  await select(page, inside[0].id);
  await page.waitForTimeout(400);
  await page.locator(`[data-building-id="${crowded}"]`).tap();
  await expect(page.getByTestId('building-place')).toHaveCount(inside.length);
  expect(await state(page)).toMatchObject({ selectedBuildingId: crowded, selectedPlaceId: null });
  await shot(page, 'phone-building');
  await page.keyboard.press('Escape');
  await expect(page.getByTestId('place-card')).toHaveCount(0);
  expect(await state(page)).toMatchObject({ selectedBuildingId: null });
  await expect(page.locator('[aria-current=true]')).toHaveCount(0);
  await context.close();
});

test('M5 the phone app: light, whole journey, no sideways scrolling, big targets', async ({ browser, baseURL }) => {
  const context = await browser.newContext({ ...PHONE, baseURL }), page = await context.newPage(), { problems, urls } = watch(page);
  const client = await context.newCDPSession(page);
  let bytes = 0;
  await client.send('Network.enable');
  client.on('Network.loadingFinished', e => { bytes += e.encodedDataLength; });
  await page.goto('/');
  await expect(page.getByTestId('map-2d')).toBeVisible();
  await page.waitForTimeout(700);
  console.log(`\nPhone first load: ${(bytes / 1e3).toFixed(0)} kB, ${urls.length} requests`);
  expect(bytes).toBeGreaterThan(0);
  expect(bytes).toBeLessThan(1e6);
  expect(urls.filter(u => /engine|three|\.glb|draco/.test(u))).toEqual([]);
  expect(urls.filter(u => !u.startsWith(baseURL!) && !/^(blob|data):/.test(u))).toEqual([]);

  const small = () => page.evaluate(() => [...document.querySelectorAll('button, select, input, a, summary, [role=option]')].flatMap(e => {
    const r = e.getBoundingClientRect(), quiet = e.closest('.tour-credit');
    return r.width && !quiet && (r.width < 43.5 || r.height < 43.5) ? [`${e.tagName} ${e.textContent} ${r.width}x${r.height}`] : [];
  }));
  const input = page.getByTestId('search-input');
  await input.fill('bus pass');
  await page.getByTestId('search-result').first().tap();
  await expect(page.getByTestId('place-card')).toHaveAttribute('data-place-id', 'student-affairs');
  await page.waitForTimeout(400);
  await shot(page, 'phone-card');
  for (const p of located.filter((_, i) => i % 4 === 0)) {
    await select(page, p.id);
    await page.waitForTimeout(330);
    const [x, y] = centre(building(p.buildingId)!.footprint);
    const at = await page.locator('.tour-pin').evaluate(e => { const m = (e as SVGGraphicsElement).getScreenCTM()!; return { x: m.e, y: m.f }; });
    const seen = await page.evaluate(a => !!document.elementFromPoint(a.x, a.y)?.closest('[data-testid=map-2d]'), at);
    expect(seen, `${p.id} at ${x}, ${y}`).toBe(true);
  }
  await select(page, 'library');
  await page.getByTestId('route-button').tap();
  validRoute((await state(page)).route, 'library');
  near(routeLength(graph, (await state(page)).route), best(gate.node, 'library').length, 1);
  await page.waitForTimeout(400);
  await shot(page, 'phone-route');
  await page.getByTestId('route-from').selectOption('mosque');
  expect((await state(page)).route[0]).toBe(building('mosque')!.entrances[0].node);
  validRoute((await state(page)).route, 'library');
  await page.locator('.tour-card summary').tap();
  expect(await small()).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  expect(await page.locator('.tour-sheet').evaluate(e => e.scrollWidth - e.clientWidth)).toBe(0);
  expect(problems).toEqual([]);
  await context.close();
});

test('the canteens on the map: sign, name, card and route', async ({ browser, baseURL }) => {
  const { page, context, problems } = await phone(browser, baseURL), eat = [...canteens(layout.buildings, places.places)];
  expect(eat).toEqual(expect.arrayContaining(['food-centre', 'girls-common-room-2', 'students-cafeteria', 'sports-cafeteria']));
  await expect(page.locator('.tour-canteen')).toHaveCount(eat.length);
  for (const [query, id, label] of [['SFC', 'food-centre', 'SFC & Canteen'], ['GCR canteen', 'girls-common-room-2', 'GCR Canteen']]) {
    await page.getByLabel('Show the whole campus').tap();
    await page.waitForTimeout(350);
    await page.getByLabel('Zoom in').tap();
    await page.waitForTimeout(350);
    // Seen without choosing it first.
    await expect(page.locator(`[data-label="${id}"]`)).toHaveText(label);
    await expect(page.locator(`[data-eat="${id}"]`)).toHaveCount(1);
    await page.getByTestId('search-input').fill(query);
    await expect(page.getByTestId('search-result').first()).toContainText('Food');
    await page.getByTestId('search-result').first().tap();
    await expect(page.getByTestId('food')).toHaveText('Place to eat');
    await page.waitForTimeout(400);
    await expect(page.locator(`[data-eat="${id}"]`)).toHaveCount(1);
    await page.locator(`[data-building-id="${id}"]`).tap();
    expect(await state(page)).toMatchObject({ selectedBuildingId: id, selectedPlaceId: id === 'food-centre' ? null : 'canteen-gcr' });
    await expect(page.getByTestId('food')).toBeVisible();
    await page.getByTestId('route-button').tap();
    const { route } = await state(page);
    validRoute(route, id);
    near(routeLength(graph, route), best(gate.node, id).length, 1);
    await page.waitForTimeout(400);
    await shot(page, `phone-${id}`);
    await page.keyboard.press('Escape');
  }
  expect(problems).toEqual([]);
  await context.close();
});

test('M7 links open the same place, and an unknown one still gives a working app', async ({ browser, baseURL }) => {
  const first = await phone(browser, baseURL, '?place=mosque');
  await expect(first.page.getByTestId('place-card')).toHaveAttribute('data-place-id', 'mosque');
  await first.context.grantPermissions(['clipboard-read', 'clipboard-write']);
  await first.page.getByTestId('copy-link').tap();
  await expect(first.page.getByTestId('copy-link')).toHaveText('Link copied');
  const link = new URL(await first.page.evaluate(() => navigator.clipboard.readText()));
  expect([...link.searchParams]).toEqual([['place', 'mosque']]);
  await first.context.close();
  const second = await phone(browser, baseURL, link.search);
  expect((await state(second.page)).selectedPlaceId).toBe('mosque');
  await second.context.close();
  const lost = await phone(browser, baseURL, '?place=nope');
  await expect(lost.page.getByTestId('missing-place')).toBeVisible();
  await shot(lost.page, 'phone-missing');
  await lost.page.getByTestId('search-input').fill('library');
  await lost.page.getByTestId('search-result').first().tap();
  await expect(lost.page.getByTestId('missing-place')).toBeHidden();
  await expect(lost.page.getByTestId('place-card')).toBeVisible();
  expect(lost.problems).toEqual([]);
  await lost.context.close();
});

test('U1.2 choosing a task shows what to bring', async ({ browser, baseURL }) => {
  const { page, context } = await phone(browser, baseURL);
  for (const t of places.tasks) {
    await page.getByTestId('search-input').fill(t.title);
    await page.locator(`[data-testid=search-result][data-task-id="${t.id}"]`).tap();
    await expect(page.getByTestId('place-card')).toHaveAttribute('data-place-id', t.placeId);
    await expect(page.getByTestId('bring').locator('li')).toHaveCount(t.bring.length);
    if (t.id === 'submit-admission-documents') await shot(page, 'phone-task');
  }
  await context.close();
});

test('U3 first-day route', async ({ browser, baseURL }) => {
  const { page, context, problems } = await phone(browser, baseURL), step = page.getByTestId('first-day-step'), next = page.getByTestId('first-day-next');
  await page.getByTestId('first-day-start').tap();
  const stops = places.firstDay.map(place).filter(p => p.buildingId);
  await expect(step).toContainText(`Step 1 of ${stops.length + 1}`);
  await expect(step).toContainText(gate.name);
  await shot(page, 'phone-first-day-1');
  let before = gate.node, skipped = '';
  const follow = async (list: Place[]) => {
    for (const [i, p] of list.entries()) {
      await next.tap();
      await expect(step).toContainText(`Step ${i + 2} of ${list.length + 1}`);
      await expect(page.getByTestId('place-card')).toHaveAttribute('data-place-id', p.id);
      const { route } = await state(page);
      expect(route[0]).toBe(before);
      validRoute(route, p.buildingId!);
      near(routeLength(graph, route), best(before, p.buildingId!).length, 1);
      before = route.at(-1)!;
      skipped += await page.getByTestId('first-day-skipped').allTextContents();
      if (i === 2) {
        await page.waitForTimeout(400);
        await shot(page, 'phone-first-day-4');
        const was = await state(page);
        await page.reload();
        await expect(step).toContainText(`Step ${i + 2} of`);
        expect(await state(page)).toMatchObject({ selectedPlaceId: p.id, route: was.route });
      }
    }
  };
  await follow(stops);
  for (const p of places.firstDay.map(place).filter(p => !p.buildingId)) expect(skipped).toContain(p.name);
  await page.getByTestId('first-day-back').tap();
  await expect(step).toContainText(`Step ${stops.length} of`);
  await page.getByTestId('first-day-exit').tap();
  expect((await state(page)).route).toEqual([]);
  await expect(step).toHaveCount(0);
  await page.keyboard.press('Escape');
  await page.getByTestId('first-day-start').tap();
  await page.getByTestId('first-day-department').selectOption('dept-civil');
  before = gate.node;
  await follow([stops[0], place('dept-civil'), ...stops.slice(1)]);
  expect(problems).toEqual([]);
  await context.close();
});

test('desktop: U1.5 bus pass, M3 route, M4 in step, M1.6 typing', async ({ page }) => {
  const { problems } = watch(page);
  await desktop(page);
  await shot(page, 'desktop-start');
  const began = Date.now(), input = page.getByTestId('search-input'), before = await state(page);
  await input.click();
  await page.keyboard.type('mwe');
  await page.waitForTimeout(300);
  expect(await state(page)).toEqual(before);
  await input.fill('');
  await page.keyboard.type('bus pass');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Enter');
  await page.getByTestId('route-button').click();
  const goal = place('student-affairs').buildingId!, want = best(gate.node, goal), s = await state(page);
  validRoute(s.route, goal);
  expect(Date.now() - began).toBeLessThan(30_000);
  near(routeLength(graph, s.route), want.length, 1);
  const info = await page.getByTestId('route-info').innerText();
  near(Number(/\d+/.exec(info)![0]), want.length, want.length * 0.05);
  expect(info).toMatch(/min.*approximate/);
  await page.waitForTimeout(600);
  await shot(page, 'desktop-route-3d');

  await expect(page.getByTestId('map-2d')).toBeHidden();
  await page.keyboard.press('m');
  await expect(page.getByTestId('map-2d')).toBeVisible();
  await expect(page.getByTestId('attribution')).toContainText('Unofficial');
  expect((await page.getByTestId('map-route').getAttribute('data-nodes'))!.split(' ')).toEqual(s.route);
  await page.waitForTimeout(300);
  await shot(page, 'desktop-map-route');
  await page.keyboard.press('m');
  await expect(page.getByTestId('map-2d')).toBeHidden();
  await page.getByTestId('map-button').click();
  await expect(page.getByTestId('map-2d')).toBeVisible();
  for (const n of [s.route[0], s.route[Math.floor(s.route.length / 3)], s.route[Math.floor(s.route.length / 2)]].map(id => graph.get(id)!)) {
    await page.evaluate(p => (window as unknown as { __tour: Tour }).__tour.teleport(p[0], p[1]), [n.x, n.y]);
    const { player } = await state(page), mark = page.getByTestId('map-player');
    near(Number(await mark.getAttribute('data-x')), player.x, 2);
    near(Number(await mark.getAttribute('data-y')), player.y, 2);
  }
  await page.getByTestId('map-button').click();
  await expect(page.getByTestId('map-2d')).toBeHidden();
  expect(problems).toEqual([]);
});

test('desktop: M2.1 the same building everywhere, M4.4 kept after closing', async ({ page }) => {
  await desktop(page);
  const p = place('library'), id = p.buildingId!, e = building(id)!.entrances[0], [cx, cy] = centre(building(id)!.footprint), l = Math.hypot(e.x - cx, e.y - cy);
  await page.evaluate(q => (window as unknown as { __tour: Tour }).__tour.teleport(q[0], q[1]), [e.x + ((e.x - cx) / l) * 12, e.y + ((e.y - cy) / l) * 12]);
  expect(await page.evaluate(b => (window as unknown as { __tour: Tour }).__tour.clickBuilding(b), id)).toBe(true);
  expect((await state(page)).selectedBuildingId).toBe(id);
  await expect(page.getByTestId('building-place')).toHaveCount(located.filter(q => q.buildingId === id).length);
  await page.keyboard.press('Escape');
  expect((await state(page)).selectedBuildingId).toBeNull();
  await page.keyboard.press('m');
  await page.waitForTimeout(300);
  await shot(page, 'desktop-map');
  await page.locator(`[data-building-id="${id}"]`).click();
  expect((await state(page)).selectedBuildingId).toBe(id);
  await page.getByTestId('search-input').fill(p.name);
  await page.getByTestId('search-result').first().click();
  expect(await state(page)).toMatchObject({ selectedBuildingId: id, selectedPlaceId: p.id });
  await page.getByTestId('route-button').click();
  const { route } = await state(page);
  await page.keyboard.press('m');
  await expect(page.getByTestId('map-2d')).toBeHidden();
  expect(await state(page)).toMatchObject({ selectedBuildingId: id, route });
  await expect(page.getByTestId('place-card')).toBeVisible();
});

test('desktop: M3.5 arriving and M3.7 leaving the route', async ({ page }) => {
  await desktop(page, '?place=library');
  await page.getByTestId('route-button').click();
  const { route } = await state(page), e = building('library')!.entrances[0];
  const away = layout.graph.nodes.find(n => route.every(id => { const r = graph.get(id)!; return Math.hypot(r.x - n.x, r.y - n.y) > 120; }))!;
  await page.evaluate(p => (window as unknown as { __tour: Tour }).__tour.teleport(p[0], p[1]), [away.x, away.y]);
  await expect.poll(async () => (await state(page)).route[0] !== route[0], { timeout: 2000 }).toBe(true);
  validRoute((await state(page)).route, 'library');
  const { player } = await state(page), start = graph.get((await state(page)).route[0])!;
  expect(Math.hypot(player.x - start.x, player.y - start.y)).toBeLessThan(15);
  await page.evaluate(p => (window as unknown as { __tour: Tour }).__tour.teleport(p[0], p[1]), [e.x, e.y]);
  await expect(page.getByTestId('arrived')).toBeVisible({ timeout: 1000 });
  await expect(page.getByTestId('arrived')).toContainText('not confirmed');
  expect((await state(page)).route).toEqual([]);
  await shot(page, 'desktop-arrived');
});

test('desktop: U3 stays on the chosen step, and arriving does not skip ahead', async ({ page }) => {
  const { problems } = watch(page);
  await desktop(page);
  const step = page.getByTestId('first-day-step'), next = page.getByTestId('first-day-next'), stops = places.firstDay.map(place).filter(p => p.buildingId);
  await page.getByTestId('first-day-start').click();
  await next.click();
  await next.click();
  await page.waitForTimeout(800);
  const { route } = await state(page), e = building(stops[1].buildingId)!.entrances[0];
  expect(route).toEqual(best(building(stops[0].buildingId)!.entrances[0].node, stops[1].buildingId!).nodes);
  await page.evaluate(p => (window as unknown as { __tour: Tour }).__tour.teleport(p[0], p[1]), [e.x, e.y]);
  await expect(page.getByTestId('arrived')).toBeVisible();
  await page.waitForTimeout(500);
  await expect(step).toContainText('Step 3 of');
  await expect(next).toBeEnabled();
  await shot(page, 'desktop-first-day');
  expect(problems).toEqual([]);
});

test('M4 the map drags, zooms with the wheel and pinches, without selecting anything', async ({ browser, baseURL }) => {
  const { page, context } = await phone(browser, baseURL), client = await context.newCDPSession(page);
  const matrix = () => page.locator('.tour-svg > g').first().evaluate(g => { const m = (g as SVGGraphicsElement).getCTM()!; return { s: m.a, x: m.e, y: m.f }; });
  const a = await matrix();
  await page.mouse.move(180, 400);
  await page.mouse.wheel(0, -300);
  await expect.poll(async () => (await matrix()).s).toBeGreaterThan(a.s);
  const b = await matrix();
  await page.mouse.down();
  await page.mouse.move(230, 440, { steps: 4 });
  await page.mouse.up();
  const c = await matrix();
  near(c.x - b.x, 50, 2);
  near(c.y - b.y, 40, 2);
  const touch = (type: 'touchStart' | 'touchMove' | 'touchEnd', gap: number) => client.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x: 187 - gap, y: 400, id: 1 }, { x: 187 + gap, y: 400, id: 2 }] });
  await touch('touchStart', 30);
  for (const gap of [40, 50, 60]) await touch('touchMove', gap);
  await touch('touchEnd', 0);
  const d = await matrix();
  near(d.s / c.s, 2, 0.15);
  expect((await state(page)).selectedBuildingId).toBeNull();
  await context.close();
});

test('the 2D map takes over on a wide screen when 3D cannot start', async ({ page }) => {
  await page.route('**/assets/engine-*.js', r => r.abort());
  await page.goto('/?place=library');
  await page.getByRole('button', { name: 'Use the 2D map' }).click();
  await expect(page.getByTestId('map-2d')).toHaveCount(1);
  await expect(page.getByTestId('map-2d')).toBeVisible();
  await page.getByTestId('route-button').click();
  validRoute((await state(page)).route, 'library');
  await page.waitForTimeout(400);
  await shot(page, 'desktop-2d-only');
});
