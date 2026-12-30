import { expect, test } from '@playwright/test';
import { DROP, Floors, STEP } from '../src/engine/floors';
import { mover, Props, round } from '../src/engine/props';
import { Solids } from '../src/engine/solids';
import { buildGraph } from '../src/graph';
import { layout, usingFixture } from './data';
import { campus, ready } from './glb';

test.setTimeout(100_000);
const graph = buildGraph(layout.graph);

/** Triangles of an upright box, as in a model: x, height, -y. */
function block(x0: number, y0: number, x1: number, y1: number, z0: number, z1: number): number[] {
  const p = (x: number, y: number, z: number) => [x, z, -y], quad = (a: number[], b: number[], c: number[], d: number[]) => [...a, ...b, ...c, ...a, ...c, ...d];
  return [quad(p(x0, y0, z1), p(x1, y0, z1), p(x1, y1, z1), p(x0, y1, z1)), quad(p(x0, y0, z0), p(x1, y0, z0), p(x1, y0, z1), p(x0, y0, z1)), quad(p(x1, y0, z0), p(x1, y1, z0), p(x1, y1, z1), p(x1, y0, z1)),
    quad(p(x1, y1, z0), p(x0, y1, z0), p(x0, y1, z1), p(x1, y1, z1)), quad(p(x0, y1, z0), p(x0, y0, z0), p(x0, y0, z1), p(x0, y1, z1))].flat();
}
const world = (...blocks: number[][]) => { const props = new Props(new Solids([], [])); props.put('model', props.floors.add('model', blocks.flat())); return props; };
const walker = (x: number, y: number, step?: number) => { const m = mover(x, y, 0.4); Object.assign(m.shape, { z: 0, free: true, step }); return m; };
/** Walks in one direction and notes the height, the longest pause and the largest jump. */
function go(props: Props, m: ReturnType<typeof walker>, dx: number, dy: number, metres: number, speed = 3) {
  const heights: number[] = [], n = Math.round((metres / speed) * 60), l = Math.hypot(dx, dy);
  let jump = 0, slow = 0, pause = 0;
  for (let i = 0; i < n; i++) {
    const { x, y } = m;
    props.slide(m, (dx / l) * speed / 60, (dy / l) * speed / 60, 1 / 60);
    m.shape.x = m.x; m.shape.y = m.y;
    const went = Math.hypot(m.x - x, m.y - y);
    jump = Math.max(jump, went);
    pause = went < (speed / 60) * 0.3 ? pause + 1 : 0;
    slow = Math.max(slow, pause);
    heights.push(m.shape.z!);
  }
  return { heights, jump, slow };
}

test('stairs go up and down, a high edge blocks from both sides', () => {
  const stair = Array.from({ length: 6 }, (_, k) => block(-2, k * 0.3, 2, (k + 1) * 0.3, 0, (k + 1) * 0.17));
  const props = world(...stair, block(-2, 1.8, 2, 6, 0, 1.02)), m = walker(0, -1.5), up = go(props, m, 0, 1, 5);
  expect(m.shape.z).toBeCloseTo(1.02);
  expect(up.slow, 'pause').toBe(0);
  for (const [i, h] of up.heights.entries()) if (i) expect(Math.abs(h - up.heights[i - 1])).toBeLessThan(STEP + 0.01);
  // Off the side of the platform: nobody falls down.
  go(props, m, 1, 0, 5);
  expect(m.shape.z).toBeCloseTo(1.02);
  expect(m.x).toBeLessThan(2);
  expect(m.x).toBeGreaterThan(1.6);
  go(props, m, -1, 0, m.x);
  const down = go(props, m, 0, -1, 6);
  expect(m.shape.z).toBe(0);
  expect(down.slow).toBe(0);
  // Straight at the platform from the ground: not up, and not under it.
  const b = walker(5, 4);
  go(props, b, -1, 0, 5);
  expect(b.shape.z).toBe(0);
  expect(b.x).toBeGreaterThan(2.39);
});

test('posts, low walls and head-high beams block, high beams do not', () => {
  const props = world(block(-3, 3, 3, 3.2, 0, 0.6), block(17, 3, 23, 3.2, 1.2, 1.6), block(37, 3, 43, 3.2, 2.2, 2.6), block(57, 3, 63, 3.2, 0, 0.3), block(79.85, 3, 80.15, 3.3, 0, 3));
  for (const [x, past] of [[0, false], [20, false], [40, true], [60, true], [80, true]] as const) { const m = walker(x, 0); go(props, m, 0, 1, 6); expect(m.y > 4, `at ${x}`).toBe(past); if (x === 80) expect(Math.abs(m.x - 80)).toBeGreaterThan(0.3); }
  // A wheel cannot climb what a foot can.
  const m = walker(60, 0, 0.23);
  go(props, m, 0, 1, 6);
  expect(m.y).toBeLessThan(3);
});

test('a step is refused just above the limit and taken just below it', () => {
  for (const [h, up] of [[STEP - 0.02, true], [STEP + 0.05, false]] as const) { const m = walker(0, 0); go(world(block(-2, 2, 2, 6, 0, h)), m, 0, 1, 4); expect(m.shape.z! > 0).toBe(up); }
  expect(DROP).toBeGreaterThan(STEP);
  const f = new Floors();
  f.add('table', block(0, 0, 1, 1, 2.4, 2.5));
  expect(f.stand(0.5, 0.5)).toBe(0);
  expect(f.cast([0.5, -2, 2.45], [0, 1, 0], 9)).toBeGreaterThan(1.9);
});

test('the real campus: fountain, letters and columns are solid, and the auditorium steps carry the visitor', async () => {
  test.skip(usingFixture, 'The sample campus has no models');
  await ready;
  const props = campus(['auditorium', 'environment']), middle = [-69.5, -104], F = [0.545, -0.839];
  // Into the fountain from sixteen sides: nobody gets over the rim, which is 7.5 m from the middle.
  for (let i = 0; i < 16; i++) {
    const a = (i * Math.PI) / 8, p = props.freeSpot(middle[0] + Math.cos(a) * 11, middle[1] + Math.sin(a) * 11, 0.4), m = walker(...p);
    go(props, m, middle[0] - m.x, middle[1] - m.y, 9);
    expect(Math.hypot(m.x - middle[0], m.y - middle[1]), `side ${i}`).toBeGreaterThan(7.3);
  }
  // Whoever is put into the water stands beside the fountain.
  for (const [x, y] of [[-69.5, -103], [-66, -100], [-72, -109]]) { const p = props.freeSpot(x, y, 0.4); expect(Math.hypot(p[0] - middle[0], p[1] - middle[1])).toBeGreaterThan(7.1); expect(props.floors.stand(p[0], p[1])).toBeLessThan(0.1); }
  // From the plaza up the middle steps to the glass front.
  const front = [-78.2, -88], side = [0.839, 0.545], m = walker(front[0] + F[0] * 6, front[1] + F[1] * 6), up = go(props, m, -F[0], -F[1], 9);
  expect(m.shape.z).toBeCloseTo(0.42, 1);
  expect(up.slow).toBeLessThan(80); // the glass at the end
  // Along the terrace, and down again.
  go(props, m, side[0], side[1], 4);
  expect(m.shape.z).toBeCloseTo(0.42, 1);
});

test('the real campus: the way to Civil, the stairs of the facilities centre and the Textile recess can be walked', async () => {
  test.skip(usingFixture, 'The sample campus has no models');
  await ready;
  const props = campus(), lead = (m: ReturnType<typeof walker>, spots: number[][]) => {
    for (const [x, y] of spots) {
      let best = Infinity, idle = 0, l = Infinity;
      while ((l = Math.hypot(x - m.x, y - m.y)) > 0.45) {
        if (l < best - 0.02) { best = l; idle = 0; } else if (++idle > 120) throw new Error(`stopped at ${m.x.toFixed(1)}, ${m.y.toFixed(1)}, height ${m.shape.z?.toFixed(2)}, on the way to ${x.toFixed(1)}, ${y.toFixed(1)}`);
        props.slide(m, ((x - m.x) / l) * 0.05, ((y - m.y) / l) * 0.05, 1 / 60);
        m.shape.x = m.x; m.shape.y = m.y;
      }
    }
    return m.shape.z!;
  };
  // From the avenue up the steps, along the covered walk and down at its far end.
  const from = [-81, -156.8], u = [0.848, 0.53], way = (along: number, left = 0) => [from[0] + u[0] * along - u[1] * left, from[1] + u[1] * along + u[0] * left];
  const m = walker(way(-22, 1.5)[0], way(-22, 1.5)[1]);
  expect(lead(m, [way(-12, 1.5)])).toBeCloseTo(0.4, 1);
  expect(lead(m, [way(-3, 1), way(3), way(30), way(66)])).toBeCloseTo(0.64, 1);
  expect(lead(m, [way(74)])).toBeLessThan(0.05);
  // Into the court of the SFC, up the right-hand stair and onto the gallery.
  const mid = [-133.53, -241.44], e = [0.848, 0.531], court = (s: number, d: number) => [mid[0] + e[0] * s + e[1] * d, mid[1] + e[1] * s - e[0] * d];
  const v = walker(court(3, 5)[0], court(3, 5)[1]);
  expect(lead(v, [court(3, 0.8)])).toBeCloseTo(0.6, 1);
  expect(lead(v, [court(3, -1.6), court(8, -2.6), court(7.7, -5.1), court(4.5, -5.1), court(1.2, -5.1)])).toBeGreaterThan(3);
  expect(lead(v, [court(1, -7.4)])).toBeGreaterThan(3);
  // To the door in the recess of Textile.
  const door = layout.buildings.find(b => b.id === 'textile')!.entrances[0], [x, y] = props.freeSpot(door.x + 0, door.y, 0.4), at = graph.get(door.node)!;
  expect(Math.hypot(x - door.x, y - door.y)).toBeLessThan(2.5);
  expect(at).toBeDefined();
});

test('a person ahead and a bench beside do not hold the visitor', async () => {
  test.skip(usingFixture, 'The sample campus has no models');
  await ready;
  const props = campus(), a = Math.atan2(-46, 28), held: string[] = [];
  let tried = 0;
  for (const [x, y] of [[-20, 118], [-50, -130], [-168, -128], [130, -140]]) for (let ahead = 0.62; ahead < 1.1; ahead += 0.08) for (let off = -0.45; off <= 0.45; off += 0.09) {
    const px = x + Math.sin(a) * ahead + Math.cos(a) * off, py = y + Math.cos(a) * ahead - Math.sin(a) * off;
    if (Math.hypot(px - x, py - y) < 0.66) continue;
    const m = walker(x, y), person = { ...round(px, py, 0.25), z: m.shape.z };
    m.shape.z = props.floors.stand(x, y);
    props.movers.push(person);
    let far = 0;
    for (let i = 0; i < 180; i++) { props.slide(m, Math.sin(a) * 0.05, Math.cos(a) * 0.05, 1 / 60); m.shape.x = m.x; m.shape.y = m.y; far = Math.max(far, Math.hypot(m.x - x, m.y - y)); }
    props.movers.splice(props.movers.indexOf(person), 1);
    tried++;
    if (far < 1) held.push(`${x},${y} person ${px.toFixed(2)},${py.toFixed(2)} got ${far.toFixed(2)} m`);
  }
  console.log(`${tried} people in the way, ${held.length} held the visitor`);
  expect(held).toEqual([]);
});

/** Kept here so that a slower answer is noticed: the visitor asks this several times in every frame. */
test('one step costs little', async () => {
  test.skip(usingFixture, 'The sample campus has no models');
  await ready;
  const props = campus(['auditorium', 'environment']), m = walker(-68, -92), t = performance.now();
  for (let i = 0; i < 2000; i++) { const a = i / 40; props.slide(m, Math.cos(a) * 0.1, Math.sin(a) * 0.1, 1 / 60); }
  console.log(`one step takes ${((performance.now() - t) / 2000).toFixed(3)} ms`);
  expect((performance.now() - t) / 2000).toBeLessThan(1.5);
});
