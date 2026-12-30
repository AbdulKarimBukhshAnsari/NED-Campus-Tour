import { expect, test, type Page } from '@playwright/test';
import type { EngineStats } from '../src/engine';
import type { Life } from '../src/engine/life';
import type { Player } from '../src/engine/player';
import { box, gap, mover, Props, round, type Shape } from '../src/engine/props';
import { inside, Solids } from '../src/engine/solids';
import { buildGraph, shortestPath } from '../src/graph';
import { mainGate } from '../src/state';
import type { Vec2 } from '../src/types';
import { layout, usingFixture } from './data';
import { campus, ready } from './glb';

test.setTimeout(100_000);

type Crowd = Omit<Life, 'x'> & { props: Props; visitor: Player; walkers: any[]; seats: any[]; buses: any[]; track: { length: number; point(s: number): Vec2 }; tick: number };
type Tested = Window & { __crowd: Crowd; __log: { low: number; jump: number; hits: number; speeds: number[] }; __tour: { stats(): EngineStats | null; teleport(x: number, y: number): void; state(): { player: { x: number; y: number; heading: number }; mode: string } } };

const walls = new Solids(layout.buildings.map(b => ({ ...b, height: Math.max(2.5, b.height) })), layout.boundary), graph = buildGraph(layout.graph);

async function open(page: Page) {
  await page.goto('/');
  await page.waitForFunction(() => (window as unknown as Tested).__tour?.stats(), null, { timeout: 30_000 });
  await page.waitForFunction(() => (window as unknown as Tested).__crowd.props.all().length > 500, null, { timeout: 60_000 });
}
const player = (page: Page) => page.evaluate(() => (window as unknown as Tested).__tour.state().player);
const go = (page: Page, x: number, y: number) => page.evaluate(([x, y]) => (window as unknown as Tested).__tour.teleport(x, y), [x, y]);
/** Notes in every frame how deep the visitor is in anything and how far they moved. */
const log = (page: Page) => page.evaluate(() => {
  const w = window as unknown as Tested, c = w.__crowd, log = w.__log = { low: 9, jump: 0, hits: 0, speeds: [] as number[] }, v = c.visitor;
  let [x, y] = [v.x, v.y];
  const look = () => {
    if (w.__log !== log) return;
    c.props.near(v.x, v.y, 1, v.shape, (_, d) => { log.low = Math.min(log.low, d - v.shape.r); });
    log.jump = Math.max(log.jump, Math.hypot(v.x - x, v.y - y));
    if (v.touch) log.hits++;
    log.speeds.push(v.speed);
    [x, y] = [v.x, v.y];
    requestAnimationFrame(look);
  };
  look();
});
const read = (page: Page) => page.evaluate(() => (window as unknown as Tested).__log);
async function hold(page: Page, key: string, ms: number) { await page.keyboard.down(key); await page.waitForTimeout(ms); await page.keyboard.up(key); }

/** Free ground 4 m before and 4 m behind a thing, as seen along the view. */
const free = (props: Props, s: { x: number; y: number }, h: number, skip: Shape | null, wide = 0.9) => [-4, -3, -2, -1, 0, 1, 2, 3, 4].every(k => {
  const x = s.x + Math.sin(h) * k, y = s.y + Math.cos(h) * k, p = walls.resolve(x, y, 1.2);
  return props.clear(x, y, wide, skip, false) && p && Math.hypot(p[0] - x, p[1] - y) < 0.01;
});
async function still(page: Page) {
  const list = await page.evaluate(() => (window as unknown as Tested).__crowd.props.all()), props = new Props(walls);
  props.put('campus', list);
  return { list, props };
}
const clearSpot = (props: Props, h: number) => {
  for (let x = -150; x < 200; x += 5) for (let y = -150; y < 150; y += 5) if (free(props, { x, y }, h, null, 1) && walls.resolve(x, y, 6)?.[0] === x) return { x, y };
  throw new Error('no open ground');
};
/** Walks into something, and checks that it was touched, never entered, and passed in the end. */
async function meet(page: Page, s: { x: number; y: number }, h: number, ms = 4500, beyond = 1) {
  await go(page, s.x - Math.sin(h) * 3.5, s.y - Math.cos(h) * 3.5);
  await log(page);
  await hold(page, 'w', ms);
  const l = await read(page), p = await player(page);
  expect(l.hits, 'touched').toBeGreaterThan(0);
  expect(l.low, 'depth').toBeGreaterThan(-0.02);
  expect((p.x - s.x) * Math.sin(h) + (p.y - s.y) * Math.cos(h), 'metres past it').toBeGreaterThan(beyond);
}

test('circles and turned boxes push out the short way, and a tree is walked round', () => {
  const b = box(10, 0, Math.PI / 2, 2, 0.5);
  expect(gap(b, 12, 0).d).toBeCloseTo(1.5);
  expect(gap(b, 10.3, 0)).toMatchObject({ nx: 1 });
  expect(gap(b, 10.3, 0).d).toBeCloseTo(-0.2);
  const props = new Props(new Solids([], []));
  props.put('campus', [round(0, 5, 0.3), round(20, 5, 0.3), round(20.9, 5, 0.3), box(40, 5, 0, 6, 0.4)]);
  for (const [from, past] of [[0, true], [0.1, true], [20.45, null], [40, false]] as const) {
    const m = mover(from, 0, 0.4);
    let turns = 0, before = 0;
    for (let i = 0; i < 300; i++) {
      const x = m.x, y = m.y;
      props.slide(m, 0, 3 / 60, 1 / 60);
      expect(Math.hypot(m.x - x, m.y - y)).toBeLessThan(0.075);
      props.near(m.x, m.y, 1, null, (_, d) => expect(d).toBeGreaterThan(0.399));
      const side = Math.sign(Math.round((m.x - x) * 1e3));
      if (side && before && side !== before) turns++;
      if (side) before = side;
    }
    expect(turns, `turns from ${from}`).toBeLessThan(3);
    if (past !== null) expect(m.y > 6).toBe(past);
  }
});

test('nobody stays inside anything: start, teleport and things that appear', async ({ page }) => {
  await open(page);
  const { list } = await still(page), inWall = (x: number, y: number) => { const p = walls.resolve(x, y, 0.4); return !p || Math.hypot(p[0] - x, p[1] - y) > 0.01; };
  for (const s of list.filter((_, i) => i % 97 === 0)) {
    await go(page, s.x, s.y);
    const p = await player(page);
    // As the app sees it: a step or a kerb that one can stand beside or on is not in the way.
    const room = await page.evaluate(() => { const c = (window as unknown as Tested).__crowd, v = c.visitor; let d = 9; c.props.near(v.x, v.y, 1, v.shape, (_, m) => { d = Math.min(d, m); }, false); return d; });
    expect(room).toBeGreaterThan(0.39);
    expect(inWall(p.x, p.y)).toBe(false);
    expect(Math.hypot(p.x - s.x, p.y - s.y)).toBeLessThan(9);
  }
  // A tree grows where the visitor stands: they are moved out, but not thrown.
  await log(page);
  await page.evaluate(() => { const c = (window as unknown as Tested).__crowd, v = c.visitor; c.props.put('grown', [{ x: v.x + 0.05, y: v.y, ux: 1, uy: 0, hx: 0, hy: 0, r: 0.3 }]); });
  await page.waitForTimeout(1500);
  const p = await player(page), l = await read(page), t = await page.evaluate(() => { const c = (window as unknown as Tested).__crowd; return c.props.all().at(-1)!; });
  expect(gap(t, p.x, p.y).d).toBeGreaterThan(0.36);
  expect(l.jump).toBeLessThan(0.35);
});

test('a tree and a bench stop the visitor, who can then get past', async ({ page }) => {
  await open(page);
  const { list, props } = await still(page), h = (await player(page)).heading;
  const tree = list.find(s => !s.hx && s.r > 0.15 && s.r < 0.3 && free(props, s, h, s))!, bench = list.find(s => Math.abs(s.hx - 0.82) < 0.01 && Math.abs(s.hy - 0.27) < 0.01 && free(props, s, h, s))!;
  expect(tree && bench).toBeTruthy();
  await meet(page, tree, h);
  await meet(page, bench, h, 5500);
});

test('a person steps aside, looks at the visitor and says something', async ({ page }) => {
  await open(page);
  const { props } = await still(page), h = (await player(page)).heading, at = clearSpot(props, h);
  await go(page, at.x - Math.sin(h) * 3.5, at.y - Math.cos(h) * 3.5);
  await page.waitForTimeout(500);
  await page.evaluate(([x, y, h]) => {
    const c = (window as unknown as Tested).__crowd, s = c.seats[0];
    c.tick = 1; // the next choice of places is some frames away
    s.spot = { x, y, heading: h, sit: 0, seed: 1 };
    Object.assign(s.pose, { x, y, heading: h, sit: 0, fade: 1 });
    (window as any).__said = [];
    new MutationObserver(() => (window as any).__said.push(document.querySelector('.near-say')!.textContent)).observe(document.querySelector('.near-say')!, { childList: true });
    const all = c as any, rest = all.rest.bind(c);
    all.rest = (dt: number, v: Player, n: number) => { if (all.tick % 20 === 0) all.tick++; rest(dt, v, n); };
  }, [at.x, at.y, h]);
  await log(page);
  // The most that was seen in any frame, as this test may run much slower than the page.
  await page.evaluate(([x, y]) => {
    const s = (window as unknown as Tested).__crowd.seats[0], most = (window as any).__most = { aside: 0, look: 0, turned: 0, sway: 0 };
    const look = () => {
      most.aside = Math.max(most.aside, Math.hypot(s.pose.x - x, s.pose.y - y)); most.look = Math.max(most.look, s.look);
      most.turned = Math.max(most.turned, Math.abs(s.pose.nudge?.[2] ?? 0)); most.sway = Math.max(most.sway, Math.hypot(s.sway[0], s.sway[1]));
      requestAnimationFrame(look);
    };
    look();
  }, [at.x, at.y]);
  await page.keyboard.down('w');
  await expect.poll(async () => (await read(page)).hits, { timeout: 15_000 }).toBeGreaterThan(0);
  await page.screenshot({ path: 'test-results/solid-person.png' });
  await page.waitForTimeout(2500);
  await page.keyboard.up('w');
  const l = await read(page), p = await player(page);
  const seen = await page.evaluate(() => ({ ...(window as any).__most, said: (window as any).__said }));
  expect(seen.aside).toBeGreaterThan(0.2);
  expect(seen.sway).toBeGreaterThan(0.02);
  expect(seen.sway).toBeLessThan(0.13);
  expect(seen.look).toBeGreaterThan(0);
  expect(seen.turned).toBeGreaterThan(0.2);
  expect(seen.said.length).toBeGreaterThan(0);
  expect(l.low).toBeGreaterThan(-0.02);
  expect((p.x - at.x) * Math.sin(h) + (p.y - at.y) * Math.cos(h)).toBeGreaterThan(1);
});

test('a cat jumps aside and trots away', async ({ page }) => {
  await open(page);
  const { props } = await still(page), h = (await player(page)).heading, at = clearSpot(props, h);
  await go(page, at.x - Math.sin(h) * 3, at.y - Math.cos(h) * 3);
  await page.waitForTimeout(500);
  await page.evaluate(([x, y]) => { const w: any = (window as unknown as Tested).__crowd.walkers.find(w => w.cat); Object.assign(w, { x, y, gone: false, rest: 60, dodge: [0, 0], aside: [0, 0], look: 9 }); Object.assign(w.shape, { x, y }); Object.assign(w.pose, { x, y, fade: 1 }); w.__cat = 1;
    // It would walk back to its path at once.
    const c = (window as unknown as Tested).__crowd as any, near = c.segments.reduce((a: any, s: any) => (Math.hypot(s.ax - x, s.ay - y) < Math.hypot(a.ax - x, a.ay - y) ? s : a)); w.segment = { ...near, ax: x, ay: y, side: 0 }; w.along = 0; w.cool = 0; }, [at.x, at.y]);
  await log(page);
  await page.keyboard.down('w');
  await expect.poll(async () => (await read(page)).hits, { timeout: 8000 }).toBeGreaterThan(0);
  await page.waitForTimeout(900);
  const cat = await page.evaluate(() => { const c = (window as unknown as Tested).__crowd, w = c.walkers.find(w => w.__cat); return { x: w.x, y: w.y, far: Math.hypot(w.x - c.visitor.x, w.y - c.visitor.y) }; });
  await page.waitForTimeout(1500);
  await page.keyboard.up('w');
  const l = await read(page), p = await player(page);
  expect(Math.hypot(cat.x - at.x, cat.y - at.y)).toBeGreaterThan(0.8);
  expect(l.low).toBeGreaterThan(-0.02);
  expect((p.x - at.x) * Math.sin(h) + (p.y - at.y) * Math.cos(h)).toBeGreaterThan(1);
});

test('a bus stops short of the visitor and cannot be walked through', async ({ page }) => {
  await open(page);
  const start = await page.evaluate(() => {
    const w = window as unknown as Tested, c = w.__crowd, b = c.buses[0], other = c.buses[1];
    b.s = c.track.length * 0.3; b.speed = 6;
    if (other) other.s = c.track.length * 0.8;
    const p = c.track.point(b.s + 20);
    w.__tour.teleport(p[0], p[1]);
    return { s: b.s, x: c.visitor.x, y: c.visitor.y };
  });
  await log(page);
  await page.waitForFunction(s => { const b = (window as unknown as Tested).__crowd.buses[0]; return b.speed < 0.05 && b.s > s + 5; }, start.s, { timeout: 20_000 });
  const p = await player(page), gapNow = () => page.evaluate(() => { const c = (window as unknown as Tested).__crowd, v = c.visitor, b = c.buses[0]; let d = 99; c.props.near(v.x, v.y, 1, v.shape, (s, g) => { if (s === b.shape) d = g; }); return { d, s: b.s, far: Math.hypot(b.x - v.x, b.y - v.y) }; });
  const a = await gapNow();
  await page.waitForTimeout(1200);
  const b = await gapNow();
  expect(Math.abs(b.s - a.s)).toBeLessThan(0.1);
  expect(b.far - 4.3 - 0.4).toBeGreaterThan(0.5);
  expect(b.far).toBeLessThan(9);
  expect(Math.hypot(p.x - start.x, p.y - start.y)).toBeLessThan(0.05);
  // Now the visitor walks at the bus, from every side.
  const low = await page.evaluate(() => {
    const c = (window as unknown as Tested).__crowd, v = c.visitor, bus = c.buses[0];
    let low = 9;
    for (let i = 0; i < 900; i++) {
      v.update(1 / 60, { forward: 1, side: 0, run: i % 300 > 150 } as never, Math.atan2(bus.x - v.x, bus.y - v.y) + (i > 450 ? 0.5 : 0));
      c.props.near(v.x, v.y, 1, v.shape, (s, d) => { if (s === bus.shape) low = Math.min(low, d - v.shape.r); });
    }
    return low;
  });
  expect(low).toBeGreaterThan(-0.02);
  expect((await read(page)).low).toBeGreaterThan(-0.02);
});

test('bumping into a tree slows the bike', async ({ page }) => {
  await open(page);
  const { list, props } = await still(page), r = await page.evaluate(([list]) => {
    const c = (window as unknown as Tested).__crowd, v = c.visitor;
    return { list: list.length, x: v.x, y: v.y };
  }, [list] as const);
  expect(r.list).toBeGreaterThan(500);
  const tree = list.find(s => !s.hx && s.r > 0.2 && s.r < 0.3 && free(props, s, 0, s, 0.95))!;
  const speeds = await page.evaluate(s => {
    const c = (window as unknown as Tested).__crowd, v = c.visitor, out: number[] = [];
    c.props.movers = [];
    v.toggleBike();
    v.place(s.x - 0.2, s.y - 3.8);
    v.heading = 0;
    v.speed = 7;
    let hit = 0;
    for (let i = 0; i < 90; i++) { v.update(1 / 60, { forward: 1, side: 0, run: false } as never, 0); if (v.touch) hit ||= i; out.push(v.speed); }
    return { hit, before: out[hit - 1], after: out[hit] };
  }, tree);
  expect(speeds.hit).toBeGreaterThan(0);
  expect(speeds.after).toBeLessThan(speeds.before * 0.6);
});

/** As `lead`, but whoever is stopped at the side of a stair or a porch may walk round it, at most 5 m beside the way. */
function guide(props: Props, [p, q]: { x: number; y: number }[], r: number): Vec2 | null {
  const at = lead(props, [p, q], r);
  // Some fronts stand up to 1.5 m in front of the outline on which the door is listed: whoever touches them has arrived.
  if (!at || (Math.hypot(at[0] - q.x, at[1] - q.y) < 1.8 && layout.buildings.some(b => b.entrances.some(e => graph.get(e.node) === q)))) return null;
  const l = Math.hypot(q.x - p.x, q.y - p.y), ux = (q.x - p.x) / l, uy = (q.y - p.y) / l, t = (at[0] - p.x) * ux + (at[1] - p.y) * uy;
  for (const off of [2, -2, 3.5, -3.5, 5, -5]) for (const [back, on] of [[2, 3], [4, 6]]) {
    const spot = (d: number, o: number) => { const k = Math.max(0, Math.min(l, d)); return { x: p.x + ux * k - uy * o, y: p.y + uy * k + ux * o }; };
    if (!lead(props, [p, spot(t - back, 0), spot(t - back, off), spot(t + on, off), q], r)) return null;
  }
  return at;
}

/** Leads someone along the graph with the same rules as the visitor. Returns the place where they get stuck. */
function lead(props: Props, nodes: { x: number; y: number }[], r: number): Vec2 | null {
  const p = props.freeSpot(nodes[0].x, nodes[0].y, r), m = mover(p[0], p[1], r);
  Object.assign(m.shape, { z: props.floors.stand(p[0], p[1]), free: true, step: r > 0.5 ? 0.23 : undefined });
  for (const [i, to] of nodes.entries()) {
    if (!i) continue;
    const near = i === nodes.length - 1 ? 1 : 1.2;
    let best = Infinity, idle = 0;
    while (Math.hypot(to.x - m.x, to.y - m.y) > near) {
      const l = Math.hypot(to.x - m.x, to.y - m.y);
      if (l < best - 0.02) { best = l; idle = 0; } else if (++idle > 150) return [m.x, m.y];
      props.slide(m, ((to.x - m.x) / l) * 0.08, ((to.y - m.y) / l) * 0.08, 1 / 40);
      m.shape.x = m.x; m.shape.y = m.y;
    }
  }
  return null;
}

test('every way of the campus graph and every door can still be reached', async () => {
  test.skip(usingFixture, 'The sample campus has no props');
  test.setTimeout(400_000);
  await ready;
  const props = campus(), list = props.all(), bare = new Props(walls), blocked: string[] = [], tight: string[] = [];
  let walled = 0, round = 0;
  // The check itself notices a car across a way.
  const long = layout.graph.edges.map(([a, b]) => [graph.get(a)!, graph.get(b)!]).find(([p, q]) => Math.hypot(p.x - q.x, p.y - q.y) > 20 && !lead(props, [p, q], 0.4))!;
  props.put('car', [box((long[0].x + long[1].x) / 2, (long[0].y + long[1].y) / 2, Math.atan2(long[0].x - long[1].x, long[1].y - long[0].y), 6, 1)]);
  expect(lead(props, long, 0.4)).not.toBeNull();
  props.put('car', []);
  for (const r of [0.4, 0.6]) for (const [a, b] of layout.graph.edges) {
    const p = graph.get(a)!, q = graph.get(b)!;
    const [one, two] = [guide(props, [p, q], r), guide(props, [q, p], r)];
    const l = Math.hypot(q.x - p.x, q.y - p.y);
    if (r < 0.5 && Array.from({ length: Math.ceil(l / 0.3) + 1 }, (_, k) => Math.min(1, (k * 0.3) / l)).some(t => !props.clear(p.x + (q.x - p.x) * t, p.y + (q.y - p.y) * t, r))) round++;
    if (!one && !two) continue;
    if (lead(bare, [p, q], r) || lead(bare, [q, p], r)) walled++;
    else {
      const at = (one ?? two)!, by = list.reduce((s, o) => (gap(o, at[0], at[1]).d < gap(s, at[0], at[1]).d ? o : s));
      (r < 0.5 && one && two ? blocked : tight).push(`${a}-${b} (radius ${r}) at ${at.map(v => v.toFixed(1))}, by a thing at ${by.x.toFixed(1)}, ${by.y.toFixed(1)}, size ${(by.hx + by.r).toFixed(2)} x ${(by.hy + by.r).toFixed(2)}`);
    }
  }
  const doors = layout.buildings.flatMap(b => b.entrances).filter(e => {
    const n = graph.get(e.node);
    if (!n) return false;
    const spot = (g: Props) => g.freeSpot(e.x, e.y, 0.4), p = spot(props), q = spot(bare);
    return Math.hypot(p[0] - e.x, p[1] - e.y) > Math.hypot(q[0] - e.x, q[1] - e.y) + 0.6 || (lead(props, [n, { x: q[0], y: q[1] }], 0.4) && !lead(bare, [n, { x: q[0], y: q[1] }], 0.4));
  }).map(e => e.id);
  console.log(`\n${list.length} solid things, ${layout.graph.edges.length} ways.\nBlocked on foot: ${blocked.length}\n${blocked.join('\n')}\nBlocked for a bike or in one direction: ${tight.length}\n${tight.join('\n')}\nNot straight, a prop has to be walked round: ${round}\nBlocked by buildings alone: ${walled}\nDoors behind props: ${doors.join(', ') || 'none'}`);
  // Props are not moved by the app. A new blocked way must be looked at.
  expect(blocked).toEqual([]);
  expect(doors).toEqual([]);
});

test('the visitor can walk and ride out of a gate, is stopped at the road, and gets back in', async ({ page }) => {
  test.skip(usingFixture, 'the fixture campus has no such gates');
  await open(page);
  await page.waitForFunction(() => (window as unknown as Tested).__tour.stats()?.modelsLeft === 0, null, { timeout: 60_000 }); // gates come last
  const campus = (p: { x: number; y: number }) => inside(layout.boundary, p.x, p.y);
  test.setTimeout(150_000);
  // Both roads run the way the view looks at the start. Backwards leads out. Backwards by bike is slow, so that starts near the gate.
  for (const [x, y, u, v] of [[214, -290, 220, -299.5], [-10, -381, -2.5, -393]]) for (const bike of [false, true]) {
    await go(page, bike ? u : x, bike ? v : y);
    if (bike) await page.keyboard.press('e');
    expect(campus(await player(page))).toBe(true);
    await hold(page, 's', bike ? 13_000 : 10_000);
    const out = await player(page), l = walls.resolve(out.x, out.y, 0.38);
    expect(campus(out), `outside, ${out.x}, ${out.y}`).toBe(false);
    expect(l && Math.hypot(l[0] - out.x, l[1] - out.y)).toBeLessThan(0.01);
    await hold(page, 'w', bike ? 5_000 : 9_000);
    const back = await player(page);
    expect(campus(back), `back inside, ${back.x}, ${back.y}`).toBe(true);
    if (bike) await page.keyboard.press('e');
  }
});

test('from the main gate to the library on foot, among people, and at what cost', async ({ page }) => {
  await open(page);
  const doors = layout.buildings.find(b => b.id === (usingFixture ? 'fixture-tower' : 'library'))!.entrances, route = shortestPath(graph, mainGate(layout).node, doors.map(e => e.node))!;
  const nodes = route.nodes.map(id => graph.get(id)!);
  await page.evaluate(() => {
    const c = (window as unknown as Tested).__crowd as any, update = c.update.bind(c);
    c.update = (dt: number, v: Player, camera: unknown, night: number) => { c.args = [camera, night]; update(dt, v, camera, night); };
  });
  await go(page, nodes[0].x, nodes[0].y);
  await page.waitForTimeout(300);
  const end = await page.evaluate(nodes => {
    const c = (window as unknown as Tested).__crowd as any, v = c.visitor as Player;
    let low = 9, deep = 0, seen = 0, i = 1, t = 0, idle = 0, best = Infinity, walk = 0, life = 0, slow = 0;
    for (; i < nodes.length && t < 40_000; t++) {
      const l = Math.hypot(nodes[i].x - v.x, nodes[i].y - v.y);
      if (l < 1.3) { i++; best = Infinity; idle = 0; continue; }
      if (l < best - 0.02) { best = l; idle = 0; } else if (++idle > 900) break;
      const a = performance.now();
      v.update(1 / 60, { forward: 1, side: 0, run: false } as never, Math.atan2(nodes[i].x - v.x, nodes[i].y - v.y));
      const b = performance.now();
      c.update(1 / 60, v, ...c.args);
      const e = performance.now();
      walk += b - a; life += e - b; slow = Math.max(slow, b - a);
      c.props.near(v.x, v.y, 1, v.shape, (_: Shape, d: number) => { low = Math.min(low, d - v.shape.r); });
      // The others do not walk through things either.
      if (t % 20 === 0) for (const w of c.walkers) if (!w.gone && w.pose.fade > 0.3) { seen++; if (!c.props.clear(w.x, w.y, w.shape.r - 0.05, w.shape)) deep++; }
    }
    return { reached: i, of: nodes.length, at: [v.x, v.y], low, others: { seen, deep }, seconds: t / 60, walk: walk / t, life: life / t, slow };
  }, nodes.map(n => ({ x: n.x, y: n.y })));
  console.log(`\n${route.length.toFixed(0)} m: ${JSON.stringify(end)}`);
  expect(end.reached).toBe(end.of);
  expect(end.low).toBeGreaterThan(-0.02);
  expect(end.others.deep / end.others.seen).toBeLessThan(0.01);
  expect(end.walk).toBeLessThan(0.5);
  await page.waitForTimeout(800);
  await page.screenshot({ path: 'test-results/solid-library.png' });
});
