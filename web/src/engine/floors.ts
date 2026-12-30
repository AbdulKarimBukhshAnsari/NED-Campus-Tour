/**
 * What the loaded models really look like at the height of a person: floors, steps and ramps to stand on, and walls, posts,
 * rails and edges that are in the way. Everything comes from the triangles of the models, so no building needs special rules.
 * Campus metres, height above the ground. No three.js.
 */
import type { Vec2 } from '../types';
import type { Shape } from './props';
import { closestEdge, inside } from './solids';

/** The highest step up and down on foot, and how much room a person needs above the floor. */
export const STEP = 0.35, DROP = 0.46, HEAD = 1.72;
/** Lower than this and nobody notices it. */
const FLAT = 0.03, HIGH = 3.1, WIDE = 0.6, PIECE = 0.5, SIZE = 1, BIN = 2;

interface Upright extends Shape { lo: number; hi: number }
interface Layer { floors: Map<number, number[]>; tris: Float32Array; rays: Map<number, number[]> }
const key = (i: number, j: number) => (i + 4096) * 8192 + j + 4096;
const each = (x0: number, y0: number, x1: number, y1: number, size: number, f: (k: number) => void) => {
  for (let i = Math.floor(x0 / size); i <= Math.floor(x1 / size); i++) for (let j = Math.floor(y0 / size); j <= Math.floor(y1 / size); j++) f(key(i, j));
};

/** Height of a triangle over a point, or null beside it. `t` holds three corners as x, y, z. */
function over(t: ArrayLike<number>, i: number, x: number, y: number): number | null {
  const ax = t[i], ay = t[i + 1], ux = t[i + 3] - ax, uy = t[i + 4] - ay, vx = t[i + 6] - ax, vy = t[i + 7] - ay, det = ux * vy - uy * vx;
  const px = x - ax, py = y - ay, a = (px * vy - py * vx) / det, b = (ux * py - uy * px) / det;
  // A little wider than it is, or one could fall through the joint between two of them.
  if (a < -1e-3 || b < -1e-3 || a + b > 1.001) return null;
  return t[i + 2] + a * (t[i + 5] - t[i + 2]) + b * (t[i + 8] - t[i + 2]);
}

type Point = [number, number];
interface Piece { t0: number; t1: number; a: Point; b: Point; z: Point[] }
/** Part of an upright plane: pieces of half a metre, each with the heights that are filled. */
class Plane {
  private pieces = new Map<number, Piece>();
  constructor(readonly ux: number, readonly uy: number) {}
  fill(p: number[][], ox: number, oy: number) {
    const t = p.map(q => (q[0] - ox) * this.ux + (q[1] - oy) * this.uy), i0 = t.indexOf(Math.min(...t)), i1 = t.indexOf(Math.max(...t)), a = t[i0], b = t[i1];
    if (b - a < 0.004) return;
    const at = (v: number): Point => [p[i0][0] + ((p[i1][0] - p[i0][0]) * (v - a)) / (b - a), p[i0][1] + ((p[i1][1] - p[i0][1]) * (v - a)) / (b - a)];
    for (let k = Math.floor(a / PIECE); k * PIECE < b - 1e-4; k++) {
      const t0 = Math.max(a, k * PIECE), t1 = Math.min(b, (k + 1) * PIECE);
      if (t1 - t0 < 1e-4) continue;
      let lo = Infinity, hi = -Infinity;
      const see = (z: number) => { lo = Math.min(lo, z); hi = Math.max(hi, z); };
      for (let i = 0; i < 3; i++) {
        const j = (i + 1) % 3, d = t[j] - t[i];
        if (t[i] >= t0 - 1e-6 && t[i] <= t1 + 1e-6) see(p[i][2]);
        for (const c of [t0, t1]) if (Math.abs(d) > 1e-9 && (c - t[i]) / d >= 0 && (c - t[i]) / d <= 1) see(p[i][2] + ((c - t[i]) / d) * (p[j][2] - p[i][2]));
      }
      if (hi <= lo) continue;
      const old = this.pieces.get(k);
      if (!old) { this.pieces.set(k, { t0, t1, a: at(t0), b: at(t1), z: [[lo, hi]] }); continue; }
      if (t0 < old.t0) { old.t0 = t0; old.a = at(t0); }
      if (t1 > old.t1) { old.t1 = t1; old.b = at(t1); }
      old.z.push([lo, hi]);
    }
  }
  /** Joined pieces: heights with less than a leg's width between them, and neighbours of the same height. */
  out(emit: (a: Point, b: Point, lo: number, hi: number) => void) {
    let open: { t1: number; a: Point; b: Point; lo: number; hi: number }[] = [];
    for (const [, p] of [...this.pieces].sort((a, b) => a[0] - b[0])) {
      const z: Point[] = [], next: typeof open = [];
      for (const [lo, hi] of p.z.sort((a, b) => a[0] - b[0])) { const top = z.at(-1); if (top && lo < top[1] + 0.25) top[1] = Math.max(top[1], hi); else z.push([lo, hi]); }
      for (const [lo, hi] of z) {
        const from = open.findIndex(o => Math.abs(o.t1 - p.t0) < 0.02 && Math.abs(o.lo - lo) < 0.02 && Math.abs(o.hi - hi) < 0.02);
        next.push({ t1: p.t1, a: from < 0 ? p.a : open.splice(from, 1)[0].a, b: p.b, lo, hi });
      }
      for (const o of open) emit(o.a, o.b, o.lo, o.hi);
      open = next;
    }
    for (const o of open) emit(o.a, o.b, o.lo, o.hi);
  }
}

export class Floors {
  private layers = new Map<string, Layer>();
  /** What the models have in one square, gathered when somebody first gets there. Looking through every model for each step would be slow. */
  private here = new Map<number, [ArrayLike<number>, number[]][]>();

  /**
   * Learns one model from the corners of its triangles, nine numbers each with the height second, as in the models.
   * Returns what stands upright in it. `wanted` leaves out triangles that nobody can get near, and so does `high`: nobody gets above that.
   */
  add(name: string, points: ArrayLike<number>, wanted?: (x0: number, y0: number, x1: number, y1: number) => boolean, high = HIGH): Shape[] {
    const planes = new Map<string, Plane>(), floors = new Map<number, number[]>(), rays = new Map<number, number[]>(), tris: number[] = [], out: Upright[] = [];
    const upright = (ax: number, ay: number, bx: number, by: number, lo: number, hi: number) => {
      const l = Math.hypot(bx - ax, by - ay);
      if (hi > FLAT && l > 0.004) out.push({ x: (ax + bx) / 2, y: (ay + by) / 2, ux: (bx - ax) / l, uy: (by - ay) / l, hx: l / 2, hy: 0, r: 0.01, lo, hi });
    };
    for (let i = 0; i + 8 < points.length; i += 9) {
      const ax = points[i], ay = -points[i + 2], az = points[i + 1], bx = points[i + 3], by = -points[i + 5], bz = points[i + 4], cx = points[i + 6], cy = -points[i + 8], cz = points[i + 7];
      const z0 = Math.min(az, bz, cz), z1 = Math.max(az, bz, cz);
      if (z1 < FLAT) continue;
      const ux3 = bx - ax, uy3 = by - ay, uz3 = bz - az, vx3 = cx - ax, vy3 = cy - ay, vz3 = cz - az;
      const nx = uy3 * vz3 - uz3 * vy3, ny = uz3 * vx3 - ux3 * vz3, nz = ux3 * vy3 - uy3 * vx3, size = Math.sqrt(nx * nx + ny * ny + nz * nz);
      if (size < 1e-6) continue;
      const long = Math.sqrt(Math.max(ux3 * ux3 + uy3 * uy3 + uz3 * uz3, vx3 * vx3 + vy3 * vy3 + vz3 * vz3, (vx3 - ux3) ** 2 + (vy3 - uy3) ** 2 + (vz3 - uz3) ** 2)), seen = size / long >= WIDE;
      if (!seen && z0 > high) continue;
      const x0 = Math.min(ax, bx, cx), x1 = Math.max(ax, bx, cx), y0 = Math.min(ay, by, cy), y1 = Math.max(ay, by, cy);
      if (wanted && !wanted(x0, y0, x1, y1)) continue;
      const n = [nx / size, ny / size, nz / size], at = tris.length;
      tris.push(ax, ay, az, bx, by, bz, cx, cy, cz);
      if (seen) each(x0, y0, x1, y1, BIN, k => { const l = rays.get(k); if (l) l.push(at); else rays.set(k, [at]); });
      if (z0 > high) continue;
      const p = [[ax, ay, az], [bx, by, bz], [cx, cy, cz]], a = p[0];
      if (n[2] > 0.7) { each(x0 - 0.01, y0 - 0.01, x1 + 0.01, y1 + 0.01, SIZE, k => { const l = floors.get(k); if (l) l.push(at); else floors.set(k, [at]); }); continue; }
      if (n[2] < -0.7) continue;
      const level = Math.hypot(n[0], n[1]);
      let ux = -n[1] / level, uy = n[0] / level;
      if (Math.abs(n[2]) < 0.12) {
        // Both sides of a thin plate count as one.
        if (ux < -1e-6 || (Math.abs(ux) <= 1e-6 && uy < 0)) { ux = -ux; uy = -uy; }
        const off = (a[0] - points[0]) * -uy + (a[1] + points[2]) * ux, k = `${Math.round(Math.atan2(uy, ux) * 200)},${Math.round(off * 50)}`;
        let plane = planes.get(k);
        if (!plane) planes.set(k, plane = new Plane(ux, uy));
        plane.fill(p, points[0], -points[2]);
        continue;
      }
      // Leaning: a cut every quarter of a metre.
      for (let z = Math.floor(z0 / 0.25) * 0.25 + 0.125; z < z1 + 0.125; z += 0.25) {
        const lo = Math.max(z0, z - 0.125), hi = Math.min(z1, z + 0.125), level = Math.min(z1 - 1e-4, Math.max(z0 + 1e-4, z)), cut: number[][] = [];
        for (let i = 0; i < 3; i++) {
          const s = p[i], e = p[(i + 1) % 3];
          if (s[2] > level !== e[2] > level) { const t = (level - s[2]) / (e[2] - s[2]); cut.push([s[0] + (e[0] - s[0]) * t, s[1] + (e[1] - s[1]) * t]); }
        }
        if (cut.length === 2) upright(cut[0][0], cut[0][1], cut[1][0], cut[1][1], lo, hi);
      }
    }
    for (const p of planes.values()) p.out((a, b, lo, hi) => upright(a[0], a[1], b[0], b[1], lo, hi));
    this.layers.set(name, { floors, tris: Float32Array.from(tris), rays });
    this.here.clear();
    return whole(out);
  }
  remove(name: string) { this.layers.delete(name); this.here.clear(); }

  private *heights(x: number, y: number) {
    for (const [tris, list] of this.square(x, y)) for (const i of list) {
      const z = over(tris, i, x, y);
      if (z !== null) yield z;
    }
  }
  private square(x: number, y: number) {
    const k = key(Math.floor(x / SIZE), Math.floor(y / SIZE));
    let found = this.here.get(k);
    if (!found) {
      found = [];
      for (const l of this.layers.values()) { const list = l.floors.get(k); if (list) found.push([l.tris, list]); }
      this.here.set(k, found);
    }
    return found;
  }
  /** The floor under someone whose feet are at height `z`: the highest that is no more than a step above. The ground is at 0. */
  at(x: number, y: number, z: number, step = STEP): number {
    let best = 0;
    for (const [tris, list] of this.square(x, y)) for (const i of list) {
      const h = over(tris, i, x, y);
      if (h !== null && h > best && h <= z + step + 1e-3) best = h;
    }
    return best;
  }
  /** Where someone who arrives from elsewhere stands: the lowest floor with room above it. */
  stand(x: number, y: number): number {
    const all = [...this.heights(x, y)].sort((a, b) => a - b);
    let z = 0;
    for (const h of all) if (h < z + HEAD) z = Math.max(z, h);
    return z;
  }
  /** The floor beside something, for someone who walks there from (x, y), step by step. */
  climb(x: number, y: number, z: number, tx: number, ty: number, step: number): number {
    const l = Math.hypot(tx - x, ty - y), n = Math.max(1, Math.ceil(l / 0.12));
    for (let i = 1; i <= n; i++) z = this.at(x + ((tx - x) * i) / n, y + ((ty - y) * i) / n, z, step);
    return z;
  }

  /** Metres along a ray to the first wide thing in its way, or `max`. Posts do not count. The direction is a unit vector; heights come third. */
  cast(o: readonly [number, number, number], d: readonly [number, number, number], max: number): number {
    const seen = new Set<number>(), n = Math.ceil((Math.hypot(d[0], d[1]) * max) / (BIN * 0.45)) + 1;
    let near = max;
    for (let i = 0; i <= n; i++) {
      const k = key(Math.floor((o[0] + (d[0] * max * i) / n) / BIN), Math.floor((o[1] + (d[1] * max * i) / n) / BIN));
      if (seen.has(k)) continue;
      seen.add(k);
      for (const l of this.layers.values()) for (const i of l.rays.get(k) ?? []) {
        const t = l.tris, ux = t[i + 3] - t[i], uy = t[i + 4] - t[i + 1], uz = t[i + 5] - t[i + 2], vx = t[i + 6] - t[i], vy = t[i + 7] - t[i + 1], vz = t[i + 8] - t[i + 2];
        const px = d[1] * vz - d[2] * vy, py = d[2] * vx - d[0] * vz, pz = d[0] * vy - d[1] * vx, det = ux * px + uy * py + uz * pz;
        if (Math.abs(det) < 1e-9) continue;
        const sx = o[0] - t[i], sy = o[1] - t[i + 1], sz = o[2] - t[i + 2], a = (sx * px + sy * py + sz * pz) / det;
        if (a < 0 || a > 1) continue;
        const qx = sy * uz - sz * uy, qy = sz * ux - sx * uz, qz = sx * uy - sy * ux, b = (d[0] * qx + d[1] * qy + d[2] * qz) / det;
        if (b < 0 || a + b > 1) continue;
        const far = (vx * qx + vy * qy + vz * qz) / det;
        if (far > 0.02 && far < near) near = far;
      }
    }
    return near;
  }
}

/** Marks pieces that belong to something wider than about 2.5 m: those are walls, which nobody is led round. */
function whole(list: Upright[]): Shape[] {
  const up = list.map((_, i) => i), top = (i: number): number => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, ends = new Map<string, number>();
  const box = list.map(() => [Infinity, Infinity, -Infinity, -Infinity]);
  list.forEach((s, i) => {
    for (const d of [-1, 1]) {
      const k = `${Math.round((s.x + s.ux * s.hx * d) * 20)},${Math.round((s.y + s.uy * s.hx * d) * 20)}`, other = ends.get(k);
      if (other === undefined) ends.set(k, i); else up[top(i)] = top(other);
    }
  });
  list.forEach((s, i) => {
    const b = box[top(i)];
    for (const d of [-1, 1]) { const x = s.x + s.ux * s.hx * d, y = s.y + s.uy * s.hx * d; b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], y); }
  });
  return list.map((s, i) => { const b = box[top(i)]; return Object.assign(s, { wide: Math.max(b[2] - b[0], b[3] - b[1]) / 2 }); });
}

/** Buildings whose model has gaps through which one would get behind the walls. Their outline stays solid. */
export const CLOSED = new Set<string>([]);
/** Buildings with a stair to an upper gallery, and how high one can get there. */
export const CLIMB: Record<string, number> = { 'food-centre': 6 };
/** Whether a triangle, given by its bounds, reaches out of an outline far enough to be in anyone's way. */
export function sticksOut(ring: Vec2[], x0: number, y0: number, x1: number, y1: number): boolean {
  return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].some(([x, y]) => !inside(ring, x, y) && closestEdge(ring, x, y).distance > 0.12);
}
