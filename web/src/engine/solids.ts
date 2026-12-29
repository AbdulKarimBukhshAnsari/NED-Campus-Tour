/** Collisions and rays against footprints and the boundary, in campus metres. No three.js. */
import type { Vec2 } from '../types';

export interface Prism { id: string; footprint: Vec2[]; height: number }
interface Solid extends Prism { x0: number; y0: number; x1: number; y1: number }
export interface Hit { id: string; distance: number }

export const signedArea = (p: Vec2[]) => p.reduce((s, [x, y], i) => {
  const [u, v] = p[(i + 1) % p.length];
  return s + (x * v - u * y) / 2;
}, 0);
export const counterClockwise = (p: Vec2[]): Vec2[] => (signedArea(p) < 0 ? [...p].reverse() : p);

export function inside(p: Vec2[], x: number, y: number): boolean {
  let odd = false;
  for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
    const [ax, ay] = p[i], [bx, by] = p[j];
    if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) odd = !odd;
  }
  return odd;
}

/** Closest point on the outline, with that edge's outward normal (for a counter-clockwise polygon). */
export function closestEdge(p: Vec2[], x: number, y: number) {
  let best = { x: 0, y: 0, nx: 0, ny: 1, edge: 0, distance: Infinity };
  for (let i = 0; i < p.length; i++) {
    const [ax, ay] = p[i], [bx, by] = p[(i + 1) % p.length];
    const dx = bx - ax, dy = by - ay, length = Math.hypot(dx, dy);
    if (!length) continue;
    const t = Math.min(1, Math.max(0, ((x - ax) * dx + (y - ay) * dy) / length ** 2));
    const cx = ax + dx * t, cy = ay + dy * t, distance = Math.hypot(x - cx, y - cy);
    if (distance < best.distance) best = { x: cx, y: cy, nx: dy / length, ny: -dx / length, edge: i, distance };
  }
  return best;
}

/** Height of the campus wall in metres. */
const WALL = 2.6;

export class Solids {
  private solids: Solid[];
  private boundary: Vec2[];

  constructor(prisms: Prism[], boundary: Vec2[]) {
    this.boundary = boundary.length > 2 ? counterClockwise(boundary) : [];
    this.solids = prisms.filter(p => p.footprint.length > 2).map(p => {
      const footprint = counterClockwise(p.footprint);
      const xs = footprint.map(v => v[0]), ys = footprint.map(v => v[1]);
      return { ...p, footprint, x0: Math.min(...xs), y0: Math.min(...ys), x1: Math.max(...xs), y1: Math.max(...ys) };
    });
  }

  /** Pushes a circle out of one polygon; `sign` is 1 to stay outside it and -1 to stay inside. Null if it already is. */
  private static push(p: Vec2[], x: number, y: number, r: number, sign: 1 | -1): Vec2 | null {
    const c = closestEdge(p, x, y), wrong = inside(p, x, y) === (sign === 1);
    if (!wrong && c.distance >= r) return null;
    const out = r + 1e-4;
    if (c.distance < 1e-6) return [c.x + c.nx * sign * out, c.y + c.ny * sign * out];
    const k = ((wrong ? -1 : 1) * out) / c.distance;
    return [c.x + (x - c.x) * k, c.y + (y - c.y) * k];
  }

  private near = (s: Solid, x: number, y: number, r: number) => x > s.x0 - r && x < s.x1 + r && y > s.y0 - r && y < s.y1 + r;

  /** Pushes a circle out of everything it touches. Null when it is wedged and no free spot was found. */
  resolve(x: number, y: number, r: number, above = 0): Vec2 | null {
    for (let pass = 0; pass < 8; pass++) {
      let moved = false;
      for (const s of this.solids) {
        if (s.height <= above || !this.near(s, x, y, r)) continue;
        const p = Solids.push(s.footprint, x, y, r, 1);
        if (p) { [x, y] = p; moved = true; }
      }
      // The campus wall has a thickness, which matters to a camera that slides along it.
      if (above < WALL && this.boundary.length) {
        const p = Solids.push(this.boundary, x, y, above ? r + 0.3 : r, -1);
        if (p) { [x, y] = p; moved = true; }
      }
      if (!moved) return [x, y];
    }
    return null;
  }

  /** Moves a circle, sliding along walls. Short steps keep fast movement from passing through thin ones. */
  move(x: number, y: number, dx: number, dy: number, r: number): Vec2 {
    const steps = Math.max(1, Math.ceil(Math.hypot(dx, dy) / (r * 0.5)));
    for (let i = 0; i < steps; i++) {
      const p = this.resolve(x + dx / steps, y + dy / steps, r);
      if (!p) break;
      [x, y] = p;
    }
    return [x, y];
  }

  /** The closest free spot found around a point, for starting positions and teleports. */
  freeSpot(x: number, y: number, r: number): Vec2 {
    for (let ring = 0; ring < 60; ring++) {
      for (let a = 0; a < (ring ? 12 : 1); a++) {
        const p = this.resolve(x + Math.cos((a * Math.PI) / 6) * ring, y + Math.sin((a * Math.PI) / 6) * ring, r);
        if (p) return p;
      }
    }
    return [x, y];
  }

  /** Metres along a level direction to the campus wall, or `max` if it is further away. */
  fence(x: number, y: number, dx: number, dy: number, max: number): number {
    let near = max;
    this.boundary.forEach(([ax, ay], i) => {
      const [bx, by] = this.boundary[(i + 1) % this.boundary.length], wx = bx - ax, wy = by - ay, det = dx * wy - dy * wx;
      if (Math.abs(det) < 1e-9) return;
      const t = ((ax - x) * wy - (ay - y) * wx) / det, u = ((ax - x) * dy - (ay - y) * dx) / det;
      if (t >= 0 && t < near && u >= 0 && u <= 1) near = t;
    });
    return near;
  }

  /** First building hit by a ray. `z` is height; the direction must be a unit vector for `distance` to be in metres. */
  cast(o: readonly [number, number, number], d: readonly [number, number, number], max: number): Hit | null {
    let hit: Hit | null = null;
    const ex = o[0] + d[0] * max, ey = o[1] + d[1] * max;
    for (const s of this.solids) {
      if (Math.max(o[0], ex) < s.x0 || Math.min(o[0], ex) > s.x1 || Math.max(o[1], ey) < s.y0 || Math.min(o[1], ey) > s.y1) continue;
      const test = (t: number) => { if (t >= 0 && t < (hit?.distance ?? max)) hit = { id: s.id, distance: t }; };
      if (d[2] < 0 && o[2] > s.height) {
        const t = (s.height - o[2]) / d[2];
        if (inside(s.footprint, o[0] + d[0] * t, o[1] + d[1] * t)) test(t);
      }
      s.footprint.forEach(([ax, ay], i) => {
        const [bx, by] = s.footprint[(i + 1) % s.footprint.length];
        const wx = bx - ax, wy = by - ay, det = d[0] * wy - d[1] * wx;
        if (Math.abs(det) < 1e-9) return;
        const t = ((ax - o[0]) * wy - (ay - o[1]) * wx) / det;
        const u = ((ax - o[0]) * d[1] - (ay - o[1]) * d[0]) / det;
        const z = o[2] + d[2] * t;
        if (u >= 0 && u <= 1 && z >= 0 && z <= s.height) test(t);
      });
    }
    return hit;
  }
}
