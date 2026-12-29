/**
 * Solid things that are not buildings: trees, benches, cars, hedges, and whoever walks about. Campus metres. No three.js.
 * Everything is a box with round corners; a trunk or a person is one whose straight part has no length.
 */
import type { Vec2 } from '../types';
import type { Solids } from './solids';

/** Middle, direction of the long side, half lengths of the straight part, and the radius round it. */
export interface Shape { x: number; y: number; ux: number; uy: number; hx: number; hy: number; r: number }
/** The way round something: which side, in which direction one was going, for how many metres so far, and for how long nothing was touched. */
export interface Detour { side: number; turned: boolean; way: number; led: number; clear: number }
export const detour = (): Detour => ({ side: 0, turned: false, way: 0, led: 0, clear: 0 });
/** Someone who moves among the shapes. `touch` is what they walked into during the last step. */
export interface Mover { x: number; y: number; shape: Shape; touch: Shape | null; /** How straight they ran into it: 1 head-on, 0 brushing past. */ direct: number; round: Detour; stuck: number }

export const round = (x: number, y: number, r: number): Shape => ({ x, y, ux: 1, uy: 0, hx: 0, hy: 0, r });
export const box = (x: number, y: number, angle: number, hx: number, hy: number, r = 0.03): Shape =>
  ({ x, y, ux: Math.cos(angle), uy: Math.sin(angle), hx: Math.max(0, hx - r), hy: Math.max(0, hy - r), r });
export const mover = (x: number, y: number, r: number): Mover => ({ x, y, shape: round(x, y, r), touch: null, direct: 0, round: detour(), stuck: 0 });

/** Metres from a point to a shape, negative inside, and the way out. */
export function gap(s: Shape, x: number, y: number): { d: number; nx: number; ny: number } {
  const dx = x - s.x, dy = y - s.y, a = dx * s.ux + dy * s.uy, b = dy * s.ux - dx * s.uy;
  let p = a - Math.min(s.hx, Math.max(-s.hx, a)), q = b - Math.min(s.hy, Math.max(-s.hy, b)), l = Math.hypot(p, q), d = l - s.r;
  if (l < 1e-9) {
    const left = s.hx - Math.abs(a), up = s.hy - Math.abs(b);
    [p, q] = left < up ? [a < 0 ? -1 : 1, 0] : [0, b < 0 ? -1 : 1];
    d = -Math.min(left, up) - s.r;
    l = 1;
  }
  return { d, nx: (p * s.ux - q * s.uy) / l, ny: (p * s.uy + q * s.ux) / l };
}

const LOW = 1.9, LEAVES = 0.78, FLAT = /^(flat|litter|wall|wires|boundary|tree)|glow/;
/**
 * The solid parts of one kind of object from environment.glb, for a copy with matrix `m`. Only what is below head height
 * counts, so nobody bumps into the arm of a lamp. Trees are left out: their trunks are listed in trunks.json.
 */
export function shapesOf(name: string, points: ArrayLike<number>): (m: ArrayLike<number>) => Shape[] {
  if (FLAT.test(name)) return () => [];
  let x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity;
  for (let i = 0; i < points.length; i += 3) if (points[i + 1] < LOW) {
    x0 = Math.min(x0, points[i]); x1 = Math.max(x1, points[i]); z0 = Math.min(z0, points[i + 2]); z1 = Math.max(z1, points[i + 2]);
  }
  if (x0 > x1) return () => [];
  // Leaves give way a little.
  const soft = /^(shrub|hedge)/.test(name) ? LEAVES : 1, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, hx = ((x1 - x0) / 2) * soft, hz = ((z1 - z0) / 2) * soft;
  // Middle and half sizes. One can walk into a goal and across a cricket pitch.
  const parts = /goal/.test(name) ? [[x0, cz, 0.06, hz], [x1, cz, 0.06, hz], [cx, z1, hx, 0.06]]
    : /cricket/.test(name) ? [[0, -10.06, 0.12, 0.03], [0, 10.06, 0.12, 0.03]] : [[cx, cz, Math.max(0.05, hx), Math.max(0.05, hz)]];
  return m => {
    const sx = Math.hypot(m[0], m[2]), sz = Math.hypot(m[8], m[10]);
    return parts.map(([x, z, a, b]) => {
      const px = m[0] * x + m[8] * z + m[12], py = -(m[2] * x + m[10] * z + m[14]);
      a *= sx; b *= sz;
      return Math.abs(a - b) < 0.24 * Math.max(a, b) ? round(px, py, (a + b) / 2) : box(px, py, Math.atan2(-m[2], m[0]), a, b);
    });
  };
}

/** Posts, railings and open leaves of a gate: a round shape for every quarter metre that has something at leg or chest height. `points` holds the corners of all triangles. */
export function standing(points: ArrayLike<number>): Shape[] {
  const found = new Map<string, Shape>(), SIZE = 0.25;
  for (let i = 0; i < points.length; i += 9) {
    const p = (k: number, c: number) => points[i + k * 3 + c];
    if (Math.min(p(0, 1), p(1, 1), p(2, 1)) > 1.6 || Math.max(p(0, 1), p(1, 1), p(2, 1)) < 0.35) continue;
    const n = Math.min(240, Math.ceil(Math.max(...[0, 1, 2].map(k => Math.hypot(p(k, 0) - p((k + 1) % 3, 0), p(k, 1) - p((k + 1) % 3, 1), p(k, 2) - p((k + 1) % 3, 2)))) / 0.15));
    for (let a = 0; a <= n; a++) for (let b = 0; a + b <= n; b++) {
      const at = (c: number) => p(0, c) + ((p(1, c) - p(0, c)) * a + (p(2, c) - p(0, c)) * b) / n, y = at(1);
      if (y < 0.35 || y > 1.6) continue;
      const x = Math.round(at(0) / SIZE) * SIZE, z = Math.round(at(2) / SIZE) * SIZE;
      if (!found.has(`${x},${z}`)) found.set(`${x},${z}`, round(x, -z, 0.17));
    }
  }
  return [...found.values()];
}

const CELL = 4, REACH = 1, LED = 2.6;
const cell = (i: number, j: number) => (i + 2048) * 4096 + j + 2048;

export class Props {
  private layers = new Map<string, { shapes: Shape[]; grid: Map<number, Shape[]> }>();
  /** People, cats, buses and the visitor. life.ts renews the list in every frame. */
  movers: Shape[] = [];

  constructor(readonly walls: Solids) {}

  /** Replaces one group of still things. Each is listed in every cell from which it can be reached. */
  put(layer: string, shapes: Shape[]) {
    const grid = new Map<number, Shape[]>();
    for (const s of shapes) {
      const w = Math.abs(s.ux) * s.hx + Math.abs(s.uy) * s.hy + s.r + REACH, h = Math.abs(s.uy) * s.hx + Math.abs(s.ux) * s.hy + s.r + REACH;
      for (let i = Math.floor((s.x - w) / CELL); i <= Math.floor((s.x + w) / CELL); i++) for (let j = Math.floor((s.y - h) / CELL); j <= Math.floor((s.y + h) / CELL); j++) {
        const k = cell(i, j), list = grid.get(k);
        if (list) list.push(s); else grid.set(k, [s]);
      }
    }
    this.layers.set(layer, { shapes, grid });
  }
  all(): Shape[] { return [...this.layers.values()].flatMap(l => l.shapes); }

  /** Calls `f` for everything closer than `room`, which is at most 1 m. */
  near(x: number, y: number, room: number, skip: Shape | null, f: (s: Shape, d: number, nx: number, ny: number) => void, moving = true) {
    const k = cell(Math.floor(x / CELL), Math.floor(y / CELL));
    const look = (s: Shape) => {
      const far = s.hx + s.hy + s.r + room;
      if (s === skip || Math.abs(s.x - x) > far || Math.abs(s.y - y) > far) return;
      const g = gap(s, x, y);
      if (g.d < room) f(s, g.d, g.nx, g.ny);
    };
    for (const l of this.layers.values()) l.grid.get(k)?.forEach(look);
    if (moving) this.movers.forEach(look);
  }
  clear(x: number, y: number, room: number, skip: Shape | null = null, moving = true): boolean {
    let free = true;
    this.near(x, y, room, skip, () => { free = false; }, moving);
    return free;
  }
  /** What a circle is deepest in. */
  private hit(x: number, y: number, r: number, skip: Shape | null) {
    let best: { s: Shape; d: number; nx: number; ny: number } | null = null as { s: Shape; d: number; nx: number; ny: number } | null;
    this.near(x, y, r, skip, (s, d, nx, ny) => { if (!best || d < best.d) best = { s, d, nx, ny }; });
    return best;
  }

  /** Pushes a circle out of props, people and walls. Null when no free spot was found. */
  resolve(x: number, y: number, r: number, skip: Shape | null = null): Vec2 | null {
    for (let pass = 0; pass < 12; pass++) {
      const h = this.hit(x, y, r, skip);
      if (h) { x += h.nx * (r - h.d + 1e-4); y += h.ny * (r - h.d + 1e-4); }
      const w = this.walls.resolve(x, y, r);
      if (!w) return null;
      if (!h && w[0] === x && w[1] === y) return w;
      [x, y] = w;
    }
    return null;
  }

  /** The closest free spot found around a point. */
  freeSpot(x: number, y: number, r: number, skip: Shape | null = null): Vec2 {
    for (let ring = 0; ring < 60; ring += ring < 6 ? 0.5 : 1) for (let a = 0; a < (ring ? 12 : 1); a++) {
      const p = this.resolve(x + Math.cos((a * Math.PI) / 6) * ring, y + Math.sin((a * Math.PI) / 6) * ring, r, skip);
      if (p) return p;
    }
    return this.walls.freeSpot(x, y, r);
  }

  /** Moves someone by dx, dy. They slide along what is in the way, and are led round things of up to about 2.5 m. */
  slide(b: Mover, dx: number, dy: number, dt: number) {
    const r = b.shape.r, inside = this.hit(b.x, b.y, r, b.shape);
    b.touch = null;
    b.direct = 0;
    if (inside && r - inside.d > 0.03) {
      // Something appeared on top of them: out at walking pace, and at once if that does not work.
      b.stuck += dt;
      const [fx, fy] = (b.stuck < 1 ? this.resolve(b.x, b.y, r, b.shape) : null) ?? this.freeSpot(b.x, b.y, r, b.shape), far = Math.hypot(fx - b.x, fy - b.y);
      const k = b.stuck > 2 ? 1 : Math.min(1, (3 * dt) / (far || 1));
      [b.x, b.y] = this.walls.resolve(b.x + (fx - b.x) * k, b.y + (fy - b.y) * k, r) ?? [fx, fy];
      // They can still walk away from it, so that nobody feels stuck.
      if (dx * inside.nx + dy * inside.ny > 0) [b.x, b.y] = this.walls.resolve(b.x + dx, b.y + dy, r) ?? [b.x, b.y];
      return;
    }
    b.stuck = 0;
    const steps = Math.max(1, Math.ceil(Math.hypot(dx, dy) / (r * 0.4))), sx = dx / steps, sy = dy / steps, l = Math.hypot(sx, sy), way = Math.atan2(dx, dy);
    if (!l) return;
    // Someone who turns wants to go another way round.
    if (b.round.clear > 0.3 || Math.cos(way - b.round.way) < 0.94) b.round = { ...detour(), way };
    const o = b.round;
    o.clear += dt;
    for (let i = 0; i < steps; i++) {
      let x = b.x + sx, y = b.y + sy;
      const h = this.hit(x, y, r, b.shape);
      if (h) {
        b.touch ??= h.s;
        b.direct = Math.max(b.direct, -(sx * h.nx + sy * h.ny) / l);
        o.clear = 0;
        if (sx * h.nx + sy * h.ny < 0) {
          const along = sy * h.nx - sx * h.ny, small = h.s.hx + h.s.r < 1.3 && h.s.hy + h.s.r < 1.3;
          // Always to the same side, or one would tremble between two things.
          o.side ||= along < 0 ? -1 : 1;
          const go = Math.max(along * o.side, small && o.led < LED ? l * 0.85 : 0);
          if (small) o.led += go;
          x = b.x - h.ny * go * o.side; y = b.y + h.nx * go * o.side;
        }
      }
      const p = this.resolve(x, y, r, b.shape);
      if (!p || (h && Math.hypot(p[0] - b.x, p[1] - b.y) > l * 1.4)) {
        if (h && !o.turned) { o.side = -o.side; o.turned = true; }
        break;
      }
      [b.x, b.y] = p;
    }
  }
}
