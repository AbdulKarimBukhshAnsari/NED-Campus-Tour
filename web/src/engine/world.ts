import {
  BufferAttribute, type BufferGeometry, DataTexture, Group, InstancedBufferAttribute, InstancedBufferGeometry, LinearFilter, Mesh,
  MeshStandardNodeMaterial, type Node, RedFormat, Vector2,
} from 'three/webgpu';
import {
  attribute, cameraViewMatrix, cos, float, floor, Fn, normalize, positionGeometry, sin, smoothstep, texture, time, uniform, varying, vec3, vec4,
} from 'three/tsl';
import type { Area, Building, Gate, Layout, Road, Vec2 } from '../types';
import { Mesher, paint, type P3 } from './mesher';
import { closestEdge, counterClockwise, inside } from './solids';
import { KIND, type Kind, makeGround, noiseMap, turf } from './surfaces';

const WALLS: Record<string, string[]> = {
  landmark: ['#e8d6b4', '#e3cfae'], department: ['#dcc7a2', '#d6c3a6', '#e0ceb0'], lecture: ['#d9bd98', '#d4b892'],
  food: ['#dca274', '#d99a78'], mosque: ['#f3f0e6'], service: ['#cfc9b8', '#c8c6bd'], hostel: ['#cfb596', '#c9ae93'],
  other: ['#d4ccbb', '#cdc4b4'],
};
const AREAS: Record<string, [string, Kind]> = {
  grass: ['#5f7a34', KIND.turf], sports: ['#9c8263', KIND.court], parking: ['#77766f', KIND.asphalt], plaza: ['#aaa294', KIND.path],
};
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
        panel(d.s - 1.5, d.s + 1.5, 0, h + 0.15, 0.09, '#f2ead9');
        panel(d.s - 1.25, d.s + 1.25, 0, h, 0.14, '#5b3a2b', KIND.wood);
        m.box(d.x + d.nx * 0.9, d.y + d.ny * 0.9, h + 0.3, 4.2, 1.8, 0.2, '#a5523a', angle);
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

/** The visible ground from top to bottom. Pieces of one entry never cover each other. */
function buildGround({ boundary, areas, roads }: Layout): { kind: Kind; below: number; geometry: BufferGeometry }[] {
  const layers: { kind: Kind; below: number; mesher: Mesher }[] = [];
  const on = (below: number, kind: Kind) => {
    let l = layers.find(l => l.below === below && l.kind === kind);
    if (!l) { l = { kind, below, mesher: new Mesher() }; l.mesher.kind = kind; layers.push(l); }
    return l.mesher;
  };
  const paths = roads.filter(r => r.kind === 'path'), streets = roads.filter(r => r.kind !== 'path'), near = ways(streets);
  // Ways of one kind cross each other. A tenth of a millimetre between them keeps the crossing from flickering.
  const lift = (i: number) => (i % 25) * 0.0001, height = (below: number) => (below < 3 ? below * -0.003 : -0.006 - below * 0.001);
  // Lane paint stops before junctions.
  for (const [i, r] of streets.entries()) on(0, KIND.asphalt).strip(r.points, r.width, lift(i), '#5c5c5b', (x, y) => Math.min(1, Math.max(0, (near(x, y, 8, r) - 2) / 4)));
  for (const [i, r] of paths.entries()) on(1, KIND.path).strip(r.points, Math.max(1.5, r.width), height(1) + lift(i), '#9f978a');
  for (const [i, r] of streets.entries()) on(2, KIND.soil).strip(r.points, r.width + 1.9, height(2) + lift(i), '#8d7d62');
  // An area inside a bigger one, such as a lawn in a plaza, lies on top of it.
  const size = (a: Area) => { const xs = a.polygon.map(p => p[0]), ys = a.polygon.map(p => p[1]); return (Math.max(...xs) - Math.min(...xs)) * (Math.max(...ys) - Math.min(...ys)); };
  const placed: { p: Vec2[]; level: number }[] = [];
  for (const a of areas.filter(a => a.polygon.length > 2).sort((a, b) => size(b) - size(a))) {
    const [hex, kind] = AREAS[a.kind] ?? ['#a5936c', KIND.soil], p = counterClockwise(a.polygon);
    const level = 1 + Math.max(-1, ...placed.filter(o => p.some(q => inside(o.p, q[0], q[1])) || o.p.some(q => inside(p, q[0], q[1]))).map(o => o.level));
    placed.push({ p, level });
    const below = 9 - Math.min(6, level);
    on(below, kind).polygon(p, height(below), hex);
  }
  if (boundary.length > 2) on(10, KIND.turf).polygon(counterClockwise(boundary), height(10), '#66783a');
  on(11, KIND.soil).polygon([[-2000, -2000], [2000, -2000], [2000, 2000], [-2000, 2000]], height(11), '#958768');
  return layers.sort((a, b) => a.below - b.below).map(({ kind, below, mesher }) => ({ kind, below, geometry: mesher.build(true) }));
}

/** Where kerb stones are painted black and yellow: around buildings of these kinds, and how far (metres). Others stay bare. */
const PAINTED_KERBS: { kind: Building['kind']; reach: number }[] = [{ kind: 'mosque', reach: 110 }];

/** Raised kerb stones along the roads, with gaps where another road or a path joins. */
function buildKerbs({ roads, areas, buildings }: Layout): BufferGeometry {
  const m = new Mesher(), near = ways(roads), parking = areas.filter(a => a.kind === 'parking' && a.polygon.length > 2);
  const painted = PAINTED_KERBS.flatMap(({ kind, reach }) => buildings.filter(b => b.kind === kind && b.footprint.length > 2).map(b => ({ x: b.footprint.reduce((s, p) => s + p[0], 0) / b.footprint.length, y: b.footprint.reduce((s, p) => s + p[1], 0) / b.footprint.length, reach })));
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
        if (near(x, y, 0.6, r) < 0.45 || away(r.points, x, y) < d - 0.1 || parking.some(a => closestEdge(a.polygon, x, y).distance < 1)) continue;
        const a = step / 2 + 0.004, h = 0.15, colour = painted.some(o => Math.hypot(o.x - x, o.y - y) < o.reach);
        const hex = colour ? ['#a88d42', '#35342f'][count % 2] : ['#9d998f', '#a5a197', '#938f86', '#a09b8f'][(count * 7 + (s > 0 ? 3 : 0)) % 4];
        m.kind = colour ? KIND.kerb : KIND.concrete;
        const v = (i: number, j: number, z: number): P3 => [x + ux * i * a - uy * j, y + uy * i * a + ux * j, z];
        m.face([v(-1, -0.1, h), v(1, -0.1, h), v(1, 0.1, h), v(-1, 0.1, h)], hex);
        m.face([v(-1, -0.15, 0), v(1, -0.15, 0), v(1, -0.1, h), v(-1, -0.1, h)], hex);
        m.face([v(1, 0.15, 0), v(-1, 0.15, 0), v(-1, 0.1, h), v(1, 0.1, h)], hex);
      }
    });
  }
  return m.build();
}

const MASK = 2048;
/** Where grass can grow, seen from above: white on lawns, black on roads, paths and buildings. */
function grassMask({ boundary, areas, roads, buildings }: Layout) {
  const far = Math.max(50, ...boundary.flat().map(Math.abs)) + 4, canvas = document.createElement('canvas');
  canvas.width = canvas.height = MASK;
  const g = canvas.getContext('2d', { willReadFrequently: true })!, k = MASK / (far * 2);
  g.fillRect(0, 0, MASK, MASK);
  g.setTransform(k, 0, 0, -k, MASK / 2, MASK / 2);
  g.lineCap = g.lineJoin = 'round';
  const trace = (p: Vec2[]) => { g.beginPath(); p.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); };
  const fill = (p: Vec2[], c: string, margin = 0) => { trace(p); g.closePath(); g.fillStyle = g.strokeStyle = c; g.fill(); if (margin) { g.lineWidth = margin * 2; g.stroke(); } };
  if (boundary.length > 2) fill(boundary, '#fff');
  for (const a of areas) fill(a.polygon, a.kind === 'grass' ? '#fff' : '#000', a.kind === 'grass' ? 0 : 0.4);
  for (const b of buildings) fill(b.footprint, '#000', 1.1);
  g.strokeStyle = '#000';
  for (const r of roads) { trace(r.points); g.lineWidth = (r.kind === 'path' ? Math.max(1.5, r.width) : r.width + 1) + 0.5; g.stroke(); }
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
  const ground = turf(at, vec3(0.115, 0.19, 0.042) as unknown as Node<"vec3">);
  const allowed = texture(mask.map, at.div(mask.size).add(0.5) as unknown as Node<'vec2'>).level(float(0)).r;
  const near = smoothstep(PATCH / 2, PATCH / 2 - 7, at.sub(middle).length());
  const grown = near.mul(smoothstep(0.5, 0.9, allowed)).mul(ground.bare.oneMinus());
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
