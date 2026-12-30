import { expect, test, type Page } from '@playwright/test';
import type { EngineStats } from '../src/engine';
import { Atmosphere, KARACHI, moonAt, PRESETS, presetTime, sunAt, VIEW } from '../src/engine/atmosphere';
import { avenue } from '../src/engine/avenue';
import { layout } from './data';
import { Quality } from '../src/engine/quality';

const RAD = Math.PI / 180, DAY = Date.UTC(2026, 11, 26, 9);
type Tour = { stats(): EngineStats | null; teleport(x: number, y: number): void; state(): { player: { x: number; y: number }; mapOpen: boolean } };
const stats = (page: Page) => page.evaluate(() => (window as unknown as { __tour: Tour }).__tour.stats()!);
const control = (page: Page) => page.getByTestId('time-of-day');

function watch(page: Page) {
  const problems: string[] = [], outside: string[] = [];
  page.on('pageerror', e => problems.push(e.message));
  page.on('console', m => { if (m.type() === 'error') problems.push(m.text()); });
  page.on('request', r => { if (!/^(blob|data):|^http:\/\/127\.0\.0\.1/.test(r.url())) outside.push(r.url()); });
  return { problems, outside };
}
async function open(page: Page, query = '') {
  await page.goto(`/${query}`);
  await page.waitForFunction(() => (window as unknown as { __tour?: Tour }).__tour?.stats(), null, { timeout: 25_000 });
  await expect(page.getByTestId('loading')).toHaveCount(0);
}
const settled = (page: Page) => expect.poll(async () => (await stats(page)).sky.changing, { timeout: 15_000 }).toBe(false);
/** Average brightness (0 to 255) of a part of the picture. */
async function brightness(page: Page, clip: { x: number; y: number; width: number; height: number }) {
  const png = (await page.screenshot({ clip })).toString('base64');
  return page.evaluate(async data => {
    const image = new Image();
    image.src = `data:image/png;base64,${data}`;
    await image.decode();
    const c = document.createElement('canvas'), g = c.getContext('2d')!;
    c.width = image.width; c.height = image.height;
    g.drawImage(image, 0, 0);
    const p = g.getImageData(0, 0, c.width, c.height).data;
    let sum = 0;
    for (let i = 0; i < p.length; i += 4) sum += 0.2126 * p[i] + 0.7152 * p[i + 1] + 0.0722 * p[i + 2];
    return sum / (p.length / 4);
  }, png);
}

test.describe('sun and moon over Karachi', () => {
  test('the noon sun has the right height and stands in the south in winter', () => {
    // Height at noon is 90 degrees minus latitude plus the tilt of the sun: about -23.4 in December, +23.4 in June.
    for (const [time, tilt] of [[Date.UTC(2026, 11, 21, 9), -23.44], [Date.UTC(2026, 5, 21, 9), 23.44], [Date.UTC(2026, 2, 20, 14, 46), 0]] as const) {
      expect(Math.abs(sunAt(presetTime('noon', time)).elevation / RAD - (90 - KARACHI.lat + tilt))).toBeLessThan(0.4);
    }
    expect(Math.abs(sunAt(presetTime('noon', DAY)).azimuth / RAD - 180)).toBeLessThan(1);
  });

  test('presets fall on the same Karachi day, in order', () => {
    // 23:30 in Karachi, when the date in UTC and the date in Karachi agree, and 02:00, when they do not.
    for (const now of [Date.UTC(2026, 11, 26, 18, 30), Date.UTC(2026, 11, 26, 21)]) {
      const times = PRESETS.map(p => presetTime(p, now)), day = (t: number) => Math.floor((t + KARACHI.offset) / 86400e3);
      expect(times).toEqual([...times].sort((a, b) => a - b));
      expect(new Set([now, ...times].map(day)).size).toBe(1);
    }
  });

  test('the full moon of 24 December 2026 stands opposite the sun', () => {
    const at = Date.UTC(2026, 11, 24, 1, 28), s = sunAt(at), m = moonAt(at);
    const cos = Math.sin(s.elevation) * Math.sin(m.elevation) + Math.cos(s.elevation) * Math.cos(m.elevation) * Math.cos(s.azimuth - m.azimuth);
    expect(Math.acos(cos) / RAD).toBeGreaterThan(172);
  });

  test('the sky is blue above, bright at the horizon, red in the evening and black at night', () => {
    const air = new Atmosphere(), view = new Float32Array(VIEW * VIEW * 3), at = (row: number, column: number) => [...view.slice((row * VIEW + column) * 3, (row * VIEW + column) * 3 + 3)];
    air.skyView(40 * RAD, view);
    const top = at(VIEW - 1, 0), low = at(2, VIEW - 1);
    expect(top[2]).toBeGreaterThan(top[0] * 2);
    expect(low[1]).toBeGreaterThan(top[1] * 2);
    const noon = air.sunColor(40 * RAD), evening = air.sunColor(3 * RAD);
    expect(evening[0] / evening[2]).toBeGreaterThan((noon[0] / noon[2]) * 4);
    air.skyView(-40 * RAD, view);
    expect(Math.max(...view)).toBeLessThan(1e-4);
    expect(view.every(Number.isFinite)).toBe(true);
  });
});

test('quality steps down when frames are slow, and back up when that does not help', () => {
  const log: string[] = [], step = (n: string) => ({ down: () => { log.push(`${n} down`); }, up: () => { log.push(`${n} up`); } });
  const run = (q: Quality, gap: () => number, seconds: number) => { for (let t = 0; t < seconds * 1000; t += gap()) q.frame(gap()); };
  const fast = new Quality([step('a')]);
  run(fast, () => 17, 60);
  expect(log).toEqual([]);
  const slow = new Quality([step('a'), step('b')]);
  run(slow, () => 34 - slow.level * 8, 30); // each step helps, and two are enough
  expect(log).toEqual(['a down', 'b down']);
  log.length = 0;
  const capped = new Quality([step('a'), step('b')]);
  run(capped, () => 33.3, 25); // a power-saving mode holds the rate at 30
  expect(log).toEqual(['a down', 'b down', 'b up', 'a up']);
  log.length = 0;
  let busy = true;
  const spell = new Quality([step('a')]);
  run(spell, () => busy && !spell.level ? 30 : 16.7, 5); // something else kept the machine busy for a while
  busy = false;
  run(spell, () => 16.7, 60);
  expect(log).toEqual(['a down', 'a up']);
  log.length = 0;
  const edge = new Quality([step('a')]);
  run(edge, () => edge.level ? 16.7 : 30, 600); // fast enough only when lowered: tried again more and more rarely
  expect(log.filter(l => l === 'a up').length).toBeLessThan(5);
});

test('only the main avenue is drawn lighter, and its edge does not flicker', () => {
  const on = avenue(layout), lane = layout.roads.find(r => r.id === 'osm-1042968598');
  test.skip(!lane, 'The sample campus has no main avenue');
  for (const r of layout.roads.filter(r => /^osm-104296859[89]$/.test(r.id))) for (const [x, y] of r.points) expect(on(x, y)).toBe(true);
  for (const [x, y] of [[-50, -130], [-168, -128], [-240, 60], [-20, 118], [-30, -62]]) expect(on(x, y)).toBe(false); // plaza, west avenue, library, departments, parking street
  // Walking away sideways, step by step, switches once.
  const [a, b] = lane!.points, l = Math.hypot(b[0] - a[0], b[1] - a[1]), nx = -(b[1] - a[1]) / l, ny = (b[0] - a[0]) / l, m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  let was = on(m[0], m[1]), changes = 0;
  for (let i = 0; i < 400; i++) { const d = i * 0.15 + Math.sin(i) * 1.5, now = on(m[0] - nx * d, m[1] - ny * d); if (now !== was) changes++; was = now; }
  expect(changes).toBe(1);
});

for (const query of ['', '?renderer=webgl']) {
  test(`every time of day works ${query ? 'with WebGL 2' : 'with WebGPU'}`, async ({ page }) => {
    test.setTimeout(120_000); // seven skies, on a machine that may be busy
    const { problems, outside } = watch(page);
    await open(page, query);
    expect((await stats(page)).backend).toBe(query ? 'webgl2' : 'webgpu');
    expect((await stats(page)).sky.mode).toBe('morning');
    expect((await stats(page)).sky.elevation).toBeGreaterThan(20);
    const sky = { x: 420, y: 10, width: 600, height: 90 }, seen: Record<string, number> = {};
    for (const mode of ['noon', 'golden', 'sunset', 'night', 'live', 'morning']) {
      await control(page).selectOption(mode);
      await settled(page);
      const s = (await stats(page)).sky;
      expect(s.mode).toBe(mode);
      expect(s.night).toBe(mode === 'night' ? 1 : mode === 'live' ? s.night : 0);
      expect(Number.isFinite(s.exposure)).toBe(true);
      seen[mode] = await brightness(page, sky);
    }
    expect(seen.morning).toBeGreaterThan(110);
    expect(seen.night).toBeLessThan(seen.morning * 0.65);
    expect(problems).toEqual([]);
    expect(outside).toEqual([]);
  });
}

test('the choice is remembered, and a broken one is ignored', async ({ page }) => {
  await open(page);
  await control(page).selectOption('golden');
  await open(page);
  await expect(control(page)).toHaveValue('golden');
  expect((await stats(page)).sky.mode).toBe('golden');
  expect(Math.abs((await stats(page)).sky.elevation - 10)).toBeLessThan(0.5);
  await page.evaluate(() => { for (const k of Object.keys(localStorage)) if (k.includes('daytime')) localStorage.setItem(k, 'nonsense'); });
  await open(page);
  await expect(control(page)).toHaveValue('morning');
});

test('the control works with keys, covers nothing and leaves with the map', async ({ page }) => {
  await open(page);
  await page.locator('#hint button').click();
  await page.waitForTimeout(300);
  await control(page).focus();
  const before = (await page.evaluate(() => (window as unknown as { __tour: Tour }).__tour.state())).player;
  await page.keyboard.press('n'); // picks a name by its first letter, or opens the list, but never walks
  await page.keyboard.press('Escape');
  const after = (await page.evaluate(() => (window as unknown as { __tour: Tour }).__tour.state())).player;
  expect(after).toEqual(before);
  await expect(control(page)).toHaveAccessibleName('Time of day');
  const box = (await control(page).boundingBox())!;
  expect(box.height).toBeGreaterThanOrEqual(42);
  for (const id of ['search-input', 'map-button']) {
    const other = (await page.getByTestId(id).boundingBox())!;
    expect(box.x + box.width <= other.x || other.x + other.width <= box.x || box.y + box.height <= other.y || other.y + other.height <= box.y).toBe(true);
  }
  await page.getByTestId('map-button').click();
  await expect(control(page)).toBeHidden();
});

test('street lamps are found in the environment model', async ({ page }) => {
  await open(page);
  await expect.poll(async () => (await stats(page)).lamps, { timeout: 30_000 }).toBeGreaterThan(20);
});
