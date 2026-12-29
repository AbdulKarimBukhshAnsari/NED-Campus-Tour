import {
  BufferAttribute, type BufferGeometry, DataTexture, Group, InstancedBufferAttribute, InstancedBufferGeometry, LinearFilter, Mesh,
  MeshStandardNodeMaterial, type Node, RedFormat, ShapeUtils, Vector2,
} from 'three/webgpu';
import {
  attribute, cameraViewMatrix, cos, float, floor, Fn, normalize, positionGeometry, sin, smoothstep, texture, time, uniform, varying, vec3, vec4,
} from 'three/tsl';
import type { Area, Building, Gate, Layout, Road, Vec2 } from '../types';
import { Mesher, paint, type P3, type P4 } from './mesher';
import { closestEdge, counterClockwise, inside } from './solids';
import { KIND, type Kind, makeGround, noiseMap, turf } from './surfaces';
import paving from '../../../blender/environment/paving.json';

const WALLS: Record<string, string[]> = {
  landmark: ['#e8d6b4', '#e3cfae'], department: ['#dcc7a2', '#d6c3a6', '#e0ceb0'], lecture: ['#d9bd98', '#d4b892'],
  food: ['#dca274', '#d99a78'], mosque: ['#f3f0e6'], service: ['#cfc9b8', '#c8c6bd'], hostel: ['#cfb596', '#c9ae93'],
  other: ['#d4ccbb', '#cdc4b4'],
};
const AREAS: Record<string, [string, Kind]> = {
  grass: ['#5f7a34', KIND.lawn], sports: ['#9c8263', KIND.court], parking: ['#77766f', KIND.asphalt], plaza: ['#aaa294', KIND.path],
};
/** Areas that the walking films show clearly. They replace what their kind would give. */
const KNOWN: Record<string, [string, Kind]> = {
  'auditorium-plaza': ['#d2c7ae', KIND.slabs], 'football-ground': ['#8f8d86', KIND.track], 'sports-court': ['#c9bda4', KIND.hoops], 'cricket-ground': ['#5f7a34', KIND.cricket],
  'west-car-park': ['#b29a74', KIND.sand], 'parking-library': ['#b29a74', KIND.sand], 'parking-civil-labs': ['#ad9671', KIND.sand],
};
/** The fountain stands here; a drain runs to it from the door of the auditorium. */
const FOUNTAIN: Vec2 = [-69.5, -104];
/** Open asphalt where roads meet, with a small kerbed island (half sizes) in the middle. */
const JUNCTIONS: { x: number; y: number; r: number; island: Vec2 }[] = [{ x: 47, y: -24, r: 11, island: [2.3, 1.5] }];
const circle = (x: number, y: number, a: number, b: number, n: number): Vec2[] => Array.from({ length: n }, (_, i) => [x + a * Math.cos((i / n) * 2 * Math.PI), y + b * Math.sin((i / n) * 2 * Math.PI)]);

const pick = (list: string[], id: string) => list[[...id].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7) % list.length];

/** Plain blocks with windows, for buildings that have no model yet. */
export function buildBlocks(buildings: Building[]): BufferGeometry {
  const m = new Mesher();
  for (const b of buildings) {
    if (b.footprint.length < 3) continue;
    const p = counterClockwise(b.footprint), top = Math.max(2.5, b.height), roof = top - 0.6;
    const levels = Math.max(1, Math.round(b.levels) || 1), floor = roof / levels;
    const wall = pick(WALLS[b.kind] ?? WALLS.other, b.id);
    const doors = b.entrances.map(e => closestEdge(p, e.x, e.y));
    m.kind = KIND.roof;
    m.polygon(p, roof, '#b9b2a3');
    m.kind = KIND.plaster;
    p.forEach(([ax, ay], i) => {
      const [bx, by] = p[(i + 1) % p.length], length = Math.hypot(bx - ax, by - ay);
      if (length < 0.05) return;
      const ux = (bx - ax) / length, uy = (by - ay) / length;
      // A rectangle on this wall: from s0 to s1 along it, z0 to z1 up, `out` metres in front.
      const panel = (s0: number, s1: number, z0: number, z1: number, out: number, hex: string, kind: Kind = KIND.plaster) => {
        m.kind = kind;
        const v = (s: number, z: number): P3 => [ax + ux * s + uy * out, ay + uy * s - ux * out, z];
        m.face([v(s0, z0), v(s1, z0), v(s1, z1), v(s0, z1)], hex);
        m.kind = KIND.plaster;
      };
      panel(0, length, 0, top, 0, wall);
      m.face([[bx, by, roof], [ax, ay, roof], [ax, ay, top], [bx, by, top]], wall);
      panel(0, length, 0, Math.min(0.5, floor * 0.2), 0.05, '#8f8271');
      panel(0, length, top - 0.35, top, 0.06, '#f0e6d2');
      const own = doors.filter(d => d.edge === i).map(d => ({ ...d, s: (d.x - ax) * ux + (d.y - ay) * uy }));
      const count = Math.floor((length - 1.2) / 3.2), step = length / Math.max(1, count);
      for (let l = 0; l < levels; l++) {
        if (l) panel(0, length, l * floor - 0.12, l * floor + 0.12, 0.05, '#efe3cb');
        for (let w = 0; w < count; w++) {
          const s = (w + 0.5) * step;
          if (!l && own.some(d => Math.abs(d.s - s) < 3)) continue;
          panel(s - 0.95, s + 0.95, l * floor + floor * 0.32, l * floor + floor * 0.8, 0.07, '#f2ead9');
          panel(s - 0.8, s + 0.8, l * floor + floor * 0.35, l * floor + floor * 0.77, 0.11, '#2c3e48', KIND.glass);
        }
      }
      for (const d of own) {
        const h = Math.min(2.7, roof * 0.8), angle = Math.atan2(uy, ux);
        // Round outlines have short sides: the door must not stick out past the corner.
        const half = Math.min(1.5, length / 2), s = Math.min(length - half, Math.max(half, d.s)), x = ax + ux * s, y = ay + uy * s;
        panel(s - half, s + half, 0, h + 0.15, 0.09, '#f2ead9');
        panel(s - half * 0.83, s + half * 0.83, 0, h, 0.14, '#5b3a2b', KIND.wood);
        m.box(x + d.nx * 0.9, y + d.ny * 0.9, h + 0.3, Math.min(4.2, half * 2 + 1.2), 1.8, 0.2, '#a5523a', angle);
      }
    });
  }
  return m.build();
}

const GATE_HALF = 6;

export function buildGate(gate: Gate, boundary: Vec2[]): BufferGeometry {
  const m = new Mesher(), e = boundary.length > 2 ? closestEdge(counterClockwise(boundary), gate.x, gate.y) : { nx: 0, ny: -1 };
  const ux = -e.ny, uy = e.nx, angle = Math.atan2(uy, ux);
  for (const s of [-1, 1]) {
    m.box(gate.x + ux * s * GATE_HALF, gate.y + uy * s * GATE_HALF, 2.75, 1.3, 1.3, 5.5, '#e3cfae', angle);
    m.box(gate.x + ux * s * GATE_HALF, gate.y + uy * s * GATE_HALF, 0.35, 1.6, 1.6, 0.7, '#8f8271', angle);
  }
  m.box(gate.x, gate.y, 5.9, GATE_HALF * 2 + 2.4, 1.6, 0.9, '#a5523a', angle);
  return m.build();
}

function buildWall({ boundary, gates }: Layout): BufferGeometry {
  const m = new Mesher();
  boundary.forEach(([ax, ay], i) => {
    const [bx, by] = boundary[(i + 1) % boundary.length], length = Math.hypot(bx - ax, by - ay);
    if (!length) return;
    const ux = (bx - ax) / length, uy = (by - ay) / length;
    const gaps = gates.map(g => ({ s: (g.x - ax) * ux + (g.y - ay) * uy, d: Math.abs((g.x - ax) * uy - (g.y - ay) * ux) }))
      .filter(g => g.d < 12 && g.s > -GATE_HALF && g.s < length + GATE_HALF).sort((a, b) => a.s - b.s);
    let from = 0;
    for (const end of [...gaps.map(g => g.s), Infinity]) {
      const to = Math.min(length, end - GATE_HALF);
      if (to - from > 0.3) {
        const s = (from + to) / 2, angle = Math.atan2(uy, ux);
        m.box(ax + ux * s, ay + uy * s, 0.6, to - from, 0.3, 1.2, '#d8c6a4', angle);
        m.box(ax + ux * s, ay + uy * s, 1.26, to - from, 0.45, 0.12, '#a08f76', angle);
      }
      from = Math.max(from, end + GATE_HALF);
    }
  });
  return m.build();
}

/** Distance from a point to a line of points. */
function away(p: Vec2[], x: number, y: number): number {
  let best = Infinity;
  for (let i = 1; i < p.length; i++) {
    const [ax, ay] = p[i - 1], dx = p[i][0] - ax, dy = p[i][1] - ay, l2 = dx * dx + dy * dy;
    const t = l2 ? Math.min(1, Math.max(0, ((x - ax) * dx + (y - ay) * dy) / l2)) : 0;
    best = Math.min(best, Math.hypot(ax + dx * t - x, ay + dy * t - y));
  }
  return best;
}

/** Roads and paths with a box around each, so that most of them can be skipped. */
function ways(roads: Road[]) {
  const list = roads.filter(r => r.points.length > 1).map(r => {
    const xs = r.points.map(p => p[0]), ys = r.points.map(p => p[1]);
    return { r, x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) };
  });
  /** Distance to the edge of the nearest road except `skip`; negative on it. Not looked for beyond `max`. */
  return (x: number, y: number, max: number, skip?: Road) => {
    let best = max;
    for (const { r, x0, x1, y0, y1 } of list) {
      const m = best + r.width / 2;
      if (r === skip || x < x0 - m || x > x1 + m || y < y0 - m || y > y1 + m) continue;
      best = Math.min(best, away(r.points, x, y) - r.width / 2);
    }
    return best;
  };
}

/** The smallest box round an outline: its middle, the direction of its long side, and half its width and length. */
function frame(p: Vec2[]) {
  let best = { x: 0, y: 0, c: 1, s: 0, w: 0, h: 0, size: Infinity };
  for (let k = 0; k < 360; k++) {
    const c = Math.cos((k * Math.PI) / 360), s = Math.sin((k * Math.PI) / 360), u = p.map(([x, y]) => x * c + y * s), v = p.map(([x, y]) => y * c - x * s);
    const [u0, u1, v0, v1] = [Math.min(...u), Math.max(...u), Math.min(...v), Math.max(...v)], w = (u1 - u0) / 2, h = (v1 - v0) / 2, mu = (u0 + u1) / 2, mv = (v0 + v1) / 2;
    if (w <= h && w * h < best.size) best = { x: mu * c - mv * s, y: mu * s + mv * c, c, s, w, h, size: w * h };
  }
  return best;
}
/** Middle of an area by weight. */
function middle(p: Vec2[]): Vec2 {
  let a = 0, x = 0, y = 0;
  p.forEach(([ax, ay], i) => { const [bx, by] = p[(i + 1) % p.length], k = ax * by - bx * ay; a += k; x += (ax + bx) * k; y += (ay + by) * k; });
  return [x / (3 * a), y / (3 * a)];
}
/** Coordinates that the shader of a court, field or square needs at a point (see `makeGround`). */
function local(kind: Kind, p: Vec2[], buildings: Building[]): ((v: Vec2) => P4) | undefined {
  if (kind === KIND.track || kind === KIND.hoops) {
    const f = frame(p);
    return ([x, y]) => [(x - f.x) * f.c + (y - f.y) * f.s, (y - f.y) * f.c - (x - f.x) * f.s, f.w, f.h];
  }
  if (kind === KIND.cricket) {
    // The pitch runs north to south.
    const [mx, my] = middle(p), w = Math.max(...p.map(v => Math.abs(v[0] - mx))), h = Math.max(...p.map(v => Math.abs(v[1] - my)));
    return ([x, y]) => [x - mx, y - my, w, h];
  }
  const door = kind === KIND.slabs ? buildings.find(b => b.id === 'auditorium')?.entrances[0] : undefined;
  if (!door) return undefined;
  const dx = FOUNTAIN[0] - door.x, dy = FOUNTAIN[1] - door.y, l = Math.hypot(dx, dy);
  return ([x, y]) => [((x - door.x) * dy - (y - door.y) * dx) / l, ((x - door.x) * dx + (y - door.y) * dy) / l, l, 0];
}

/** The visible ground from top to bottom. Pieces of one entry never cover each other. */
function buildGround({ boundary, areas, roads, buildings }: Layout): { kind: Kind; below: number; geometry: BufferGeometry }[] {
  const layers: { kind: Kind; below: number; mesher: Mesher }[] = [];
  const on = (below: number, kind: Kind) => {
    let l = layers.find(l => l.below === below && l.kind === kind);
    if (!l) { l = { kind, below, mesher: new Mesher() }; l.mesher.kind = kind; layers.push(l); }
    return l.mesher;
  };
  const paths = roads.filter(r => r.kind === 'path'), streets = roads.filter(r => r.kind !== 'path'), near = ways(streets);
  // Ways of one kind cross each other. A tenth of a millimetre between them keeps the crossing from flickering.
  const lift = (i: number) => (i % 25) * 0.0001, height = (below: number) => (below < 4 ? below * -0.003 : -0.007 - below * 0.001);
  // Lane paint stops before junctions.
  for (const [i, r] of streets.entries()) on(0, KIND.asphalt).strip(r.points, r.width, lift(i), '#5c5c5b', (x, y) => Math.min(1, Math.max(0, (near(x, y, 8, r) - 2) / 4)));
  for (const [i, r] of paths.entries()) on(2, KIND.path).strip(r.points, Math.max(1.5, r.width), height(2) + lift(i), '#9f978a');
  for (const [i, r] of streets.entries()) on(3, KIND.soil).strip(r.points, r.width + 1.9, height(3) + lift(i), '#8d7d62');
  for (const j of JUNCTIONS.filter(j => near(j.x, j.y, 9) < 9)) {
    // Above the roads, so that no lane marks, kerb dust or repairs of the separate roads show on it.
    const p = circle(j.x, j.y, j.r, j.r, 40);
    on(0, KIND.asphalt).face(p.map(([x, y]): P3 => [x, y, 0.004]), '#5c5c5b', undefined, p.map((): P4 => [0, 0, 50, 0]));
    on(0, KIND.lawn).polygon(circle(j.x, j.y, j.island[0], j.island[1], 20), 0.09, '#5f7a34');
    on(3, KIND.soil).polygon(circle(j.x, j.y, j.r + 0.95, j.r + 0.95, 40), height(3) + 0.0026, '#8d7d62');
  }
  // An area inside a bigger one, such as a lawn in a plaza, lies on top of it.
  const size = (a: Area) => { const xs = a.polygon.map(p => p[0]), ys = a.polygon.map(p => p[1]); return (Math.max(...xs) - Math.min(...xs)) * (Math.max(...ys) - Math.min(...ys)); };
  const placed: { p: Vec2[]; level: number }[] = [];
  for (const a of areas.filter(a => a.polygon.length > 2).sort((a, b) => size(b) - size(a))) {
    const [hex, kind] = KNOWN[a.id] ?? AREAS[a.kind] ?? ['#a5936c', KIND.soil], p = counterClockwise(a.polygon);
    const level = 1 + Math.max(-1, ...placed.filter(o => p.some(q => inside(o.p, q[0], q[1])) || o.p.some(q => inside(p, q[0], q[1]))).map(o => o.level));
    placed.push({ p, level });
    // Footpaths of the map run on across the plaza, courts and track, which have a floor of their own.
    const below = kind === KIND.slabs || kind === KIND.hoops || kind === KIND.track ? 1 : 10 - Math.min(6, level);
    const at = local(kind, p, buildings);
    if (at) on(below, kind).face(p.map(([x, y]): P3 => [x, y, height(below)]), hex, ShapeUtils.triangulateShape(p.map(v => new Vector2(...v)), []), p.map(at));
    else on(below, kind).polygon(p, height(below), hex);
  }
  if (boundary.length > 2) on(11, KIND.turf).polygon(counterClockwise(boundary), height(11), '#66783a');
  on(12, KIND.soil).polygon([[-2000, -2000], [2000, -2000], [2000, 2000], [-2000, 2000]], height(12), '#958768');
  return layers.sort((a, b) => a.below - b.below).map(({ kind, below, mesher }) => ({ kind, below, geometry: mesher.build(true) }));
}

type Bands = [string, string];
const YELLOW: Bands = ['#a88d42', '#35342f'], GREEN: Bands = ['#c4c0b2', '#2f4738'];
/** Where kerb stones are painted: around buildings of these kinds, and how far (metres). Others stay bare. */
const PAINTED_KERBS: { kind: Building['kind']; reach: number }[] = [{ kind: 'mosque', reach: 110 }];
/** Roads with painted kerbs in the films: both sides of the avenue from the main gate, the west avenue, and the drive of the admin block. */
const PAINTED_ROADS: Record<string, Bands> = { 'osm-1042968598': YELLOW, 'osm-1042968599': YELLOW, 'osm-182032320': YELLOW, 'osm-272741287': GREEN };

/** Raised kerb stones along the roads, with gaps where another road or a path joins. */
function buildKerbs({ roads, areas, buildings }: Layout): BufferGeometry {
  const m = new Mesher(), near = ways(roads), parking = areas.filter(a => a.kind === 'parking' && a.polygon.length > 2);
  const painted = PAINTED_KERBS.flatMap(({ kind, reach }) => buildings.filter(b => b.kind === kind && b.footprint.length > 2).map(b => ({ x: b.footprint.reduce((s, p) => s + p[0], 0) / b.footprint.length, y: b.footprint.reduce((s, p) => s + p[1], 0) / b.footprint.length, reach })));
  /** One kerb stone, `a` is half its length. */
  const stone = (x: number, y: number, ux: number, uy: number, a: number, hex: string, kind: Kind) => {
    const h = 0.15, v = (i: number, j: number, z: number): P3 => [x + ux * i * a - uy * j, y + uy * i * a + ux * j, z];
    m.kind = kind;
    m.face([v(-1, -0.1, h), v(1, -0.1, h), v(1, 0.1, h), v(-1, 0.1, h)], hex);
    m.face([v(-1, -0.15, 0), v(1, -0.15, 0), v(1, -0.1, h), v(-1, -0.1, h)], hex);
    m.face([v(1, 0.15, 0), v(-1, 0.15, 0), v(-1, 0.1, h), v(1, 0.1, h)], hex);
  };
  const open = JUNCTIONS.filter(j => near(j.x, j.y, 9) < 9);
  for (const j of open) for (const [a, b, gaps] of [[j.r + 0.13, j.r + 0.13, true], [j.island[0], j.island[1], false]] as const) {
    const n = Math.round((Math.PI * (a + b)) / (gaps ? 1 : 0.6) / 2) * 2, p = circle(j.x, j.y, a, b, n);
    p.forEach(([x0, y0], i) => {
      const [x1, y1] = p[(i + 1) % n], l = Math.hypot(x1 - x0, y1 - y0), x = (x0 + x1) / 2, y = (y0 + y1) / 2;
      if (!gaps || near(x, y, 0.6) >= 0.45) stone(x, y, (x1 - x0) / l, (y1 - y0) / l, l / 2 + 0.01, YELLOW[i % 2], KIND.kerb);
    });
  }
  for (const r of roads) {
    if (r.kind === 'path' || r.width < 3.9) continue;
    let count = 0;
    r.points.slice(1).forEach(([bx, by], i) => {
      const [ax, ay] = r.points[i], length = Math.hypot(bx - ax, by - ay), n = Math.max(1, Math.round(length)), step = length / n;
      if (length < 0.2) return;
      const ux = (bx - ax) / length, uy = (by - ay) / length;
      for (let k = 0; k < n; k++, count++) for (const s of [-1, 1]) {
        const d = r.width / 2 + 0.13, x = ax + ux * (k + 0.5) * step - uy * s * d, y = ay + uy * (k + 0.5) * step + ux * s * d;
        // The road's own other pieces count too, at bends.
        if (near(x, y, 0.6, r) < 0.45 || away(r.points, x, y) < d - 0.1 || open.some(j => Math.hypot(x - j.x, y - j.y) < j.r + 0.3) || parking.some(a => closestEdge(a.polygon, x, y).distance < 1)) continue;
        const bands = PAINTED_ROADS[r.id] ?? (painted.some(o => Math.hypot(o.x - x, o.y - y) < o.reach) ? YELLOW : null);
        stone(x, y, ux, uy, step / 2 + 0.004, bands ? bands[count % 2] : ['#9d998f', '#a5a197', '#938f86', '#a09b8f'][(count * 7 + (s > 0 ? 3 : 0)) % 4], bands ? KIND.kerb : KIND.concrete);
      }
    });
  }
  return m.build();
}

const MASK = 2048;
/** Where grass can grow, seen from above: white on lawns, grey on other grass, black on roads, paths and buildings. */
function grassMask({ boundary, areas, roads, buildings }: Layout) {
  const far = Math.max(50, ...boundary.flat().map(Math.abs)) + 4, canvas = document.createElement('canvas');
  canvas.width = canvas.height = MASK;
  const g = canvas.getContext('2d', { willReadFrequently: true })!, k = MASK / (far * 2);
  g.fillRect(0, 0, MASK, MASK);
  g.setTransform(k, 0, 0, -k, MASK / 2, MASK / 2);
  g.lineCap = g.lineJoin = 'round';
  const trace = (p: Vec2[]) => { g.beginPath(); p.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); };
  const fill = (p: Vec2[], c: string, margin = 0) => { trace(p); g.closePath(); g.fillStyle = g.strokeStyle = c; g.fill(); if (margin) { g.lineWidth = margin * 2; g.stroke(); } };
  if (boundary.length > 2) fill(boundary, '#c0c0c0');
  for (const a of areas) fill(a.polygon, a.kind === 'grass' ? '#fff' : '#000', a.kind === 'grass' ? 0 : 0.4);
  for (const a of areas) if (KNOWN[a.id]?.[1] === KIND.cricket) {
    const [x, y] = middle(a.polygon);
    fill(a.polygon.map(v => [x + (v[0] - x) * 0.58, y + (v[1] - y) * 0.58]), '#c0c0c0');
    fill(circle(x, y, 9, 17, 24), '#000');
  }
  for (const b of buildings) fill(b.footprint, '#000', 1.1);
  g.strokeStyle = '#000';
  for (const r of roads) { trace(r.points); g.lineWidth = (r.kind === 'path' ? Math.max(1.5, r.width) : r.width + 1) + 0.5; g.stroke(); }
  for (const j of JUNCTIONS) if (roads.some(r => r.points.length > 1 && away(r.points, j.x, j.y) < 9)) fill(circle(j.x, j.y, j.r + 0.3, j.r + 0.3, 40), '#000');
  // Footpaths and garden paving that come with the environment model.
  for (const p of paving as Vec2[][]) fill(p, '#000', 0.12);
  const from = g.getImageData(0, 0, MASK, MASK).data, data = new Uint8Array(MASK * MASK);
  for (let i = 0; i < data.length; i++) data[i] = from[i * 4];
  const t = new DataTexture(data, MASK, MASK, RedFormat);
  t.minFilter = t.magFilter = LinearFilter;
  t.needsUpdate = true;
  return { map: t, size: far * 2 };
}

const PATCH = 34, TUFTS = 26000;
/** Short grass around the player only. The tufts stay where they are on the ground: those left behind reappear in front. */
function buildGrass(layout: Layout) {
  const mask = grassMask(layout), g = new InstancedBufferGeometry(), position: number[] = [];
  let seed = 5;
  const random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * 6.28 + random(), x = Math.cos(a) * 0.05 * (i % 3), z = Math.sin(a) * 0.05 * (i % 3), w = 0.009 + random() * 0.005, h = 0.65 + random() * 0.5, lean = 0.045 + random() * 0.05;
    const cx = Math.cos(a + 1.6) * w, cz = Math.sin(a + 1.6) * w;
    position.push(x - cx, 0, z - cz, x + cx, 0, z + cz, x + Math.cos(a) * lean, h, z + Math.sin(a) * lean);
  }
  g.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
  g.setAttribute('spot', new InstancedBufferAttribute(Float32Array.from({ length: TUFTS * 4 }, () => random()), 4));
  g.instanceCount = TUFTS;
  const m = new MeshStandardNodeMaterial({ roughness: 0.9, side: 2 }), middle = uniform(new Vector2()), sway = uniform(1);
  const spot = attribute<'vec4'>('spot', 'vec4'), base = spot.xy.mul(PATCH);
  const at = base.add(floor(middle.sub(base).div(PATCH).add(0.5)).mul(PATCH)) as unknown as Node<'vec2'>;
  const allowed = texture(mask.map, at.div(mask.size).add(0.5) as unknown as Node<'vec2'>).level(float(0)).r;
  const ground = turf(at, vec3(0.115, 0.19, 0.042) as unknown as Node<'vec3'>, smoothstep(0.82, 0.95, allowed) as unknown as Node<'float'>);
  const near = smoothstep(PATCH / 2, PATCH / 2 - 7, at.sub(middle).length());
  const grown = near.mul(smoothstep(0.4, 0.72, allowed)).mul(ground.bare.oneMinus());
  m.positionNode = Fn(() => {
    const size = grown.mul(spot.z.mul(0.13).add(0.08)).toVar(), turn = spot.w.mul(6.283);
    const p = positionGeometry, x = p.x.mul(cos(turn)).sub(p.z.mul(sin(turn))), z = p.x.mul(sin(turn)).add(p.z.mul(cos(turn)));
    const wind = sin(time.mul(1.7).add(at.x.mul(0.45)).add(at.y.mul(0.3))).mul(0.02).mul(p.y).mul(sway);
    const wide = smoothstep(0, 0.01, size);
    return vec3(at.x.add(x.mul(wide)).add(wind), p.y.mul(size), at.y.add(z.mul(wide)).add(wind));
  })();
  m.colorNode = vec4(varying(ground.color.mul(spot.w.mul(0.35).add(0.85))).mul(float(varying(positionGeometry.y)).mul(1.1).add(0.55)), 1);
  // Lit like the ground below, otherwise each blade would flash as it turns.
  m.normalNode = normalize((cameraViewMatrix as unknown as { mul(v: unknown): Node<'vec4'> }).mul(vec4(0, 1, 0, 0)).xyz);
  m.roughnessNode = float(1);
  const mesh = new Mesh(g, m);
  mesh.frustumCulled = false;
  mesh.receiveShadow = true;
  return { mesh, mask: mask.map, follow(x: number, y: number) { middle.value.set(x, -y); }, still() { sway.value = 0; } };
}

/** `campus` holds what an environment model replaces (the boundary wall); ground, roads and paths always stay. */
export function buildWorld(layout: Layout) {
  const group = new Group(), campus = new Group();
  const grass = buildGrass(layout);
  const add = (to: Group, g: BufferGeometry, mat: Mesh['material'], order: number) => {
    const mesh = new Mesh(g, mat);
    mesh.renderOrder = order;
    mesh.receiveShadow = true;
    mesh.matrixAutoUpdate = false;
    to.add(mesh);
    return mesh;
  };
  // After the buildings, so that ground behind them costs nothing.
  for (const { kind, below, geometry } of buildGround(layout)) add(group, geometry, makeGround(kind, below), 1 + below);
  add(group, buildKerbs(layout), paint, 0);
  add(campus, buildWall(layout), paint, 0).castShadow = true;
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) grass.still();
  group.add(campus, grass.mesh);
  return { group, campus, noise: { dispose() { noiseMap.dispose(); grass.mask.dispose(); } }, follow: grass.follow };
}
