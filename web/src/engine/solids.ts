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

/**
 * A few metres of public ground before a gate, so that its outer face can be seen. `walk` takes the place of the campus
 * outline between its two ends, from one side of the gate to the other, counter-clockwise: round the pier, along the
 * outside of the wall, along an invisible stop at the edge of the public road, and back. `sight` is the same for the
 * camera, which needs more room behind a visitor who looks at the gate. `floor` is the forecourt in world.ts. The north-west
 * gate is at the end of a long walled lane, which is then part of `walk`; `mouth` is where the lane meets the outline. Its
 * numbers come from blender/environment/lane.py.
 */
export const PORCHES: { gate: string; at: Vec2; mouth?: Vec2; walk: Vec2[]; sight: Vec2[]; floor: Vec2[] }[] = [
  {
    gate: 'gate-main', at: [222.54, -303.44],
    walk: [[213.6, -307.4], [214.4, -308.9], [213, -308.6], [207.5, -311.5], [207.5, -326.4], [232, -313.4], [250, -303.8], [250, -292.4], [242.5, -295.6], [241.6, -297.2], [240.7, -295.55]],
    sight: [[213.6, -307.4], [214.4, -308.9], [213, -308.6], [193.5, -319], [193.5, -349], [228, -331], [264, -312], [264, -286.4], [242.5, -295.6], [241.6, -297.2], [240.7, -295.55]],
    floor: [[213.5, -308.8], [207, -314], [204, -331], [232, -316], [243, -309.8], [251, -305.6], [246, -297], [241, -295.6]],
  },
  {
    gate: 'gate-south', at: [-0.35, -396.39],
    walk: [[-13.5, -383.1], [-4.7, -399.2], [-7, -401.1], [-9.2, -404.2], [-12.3, -407.4], [-15.5, -410], [-9, -419], [6, -426], [26, -423.2], [40, -415.8], [41.4, -403.4], [39.2, -402.1], [17.2, -413.7], [16, -413], [3.2, -394.7], [4.2, -393.7], [17.9, -412.3]],
    sight: [[-13.5, -383.1], [-4.7, -399.2], [-7, -401.1], [-9.2, -404.2], [-12.3, -407.4], [-16.6, -411], [-28, -421], [-20, -436], [8, -444], [34, -437], [56, -424], [56, -392.8], [39.2, -402.1], [17.2, -413.7], [16, -413], [3.2, -394.7], [4.2, -393.7], [17.9, -412.3]],
    floor: [[-4.5, -399.4], [-7, -401], [-9.2, -404], [-14.8, -410], [-13, -418], [-2, -428], [4, -437], [22, -428], [40, -418.5], [41, -404.4], [19.7, -415.3], [16.6, -413.2], [3.4, -394.6]],
  },
  {
    gate: 'gate-ku', at: [-727.32, 132.4], mouth: [-343.08, 287.55],
    walk: [[-325.6, 296.4], [-344.3, 292.1], [-355.8, 289], [-375.9, 281.9], [-431.3, 258], [-507.3, 226.5], [-729.1, 136.8], [-729.5, 136.6], [-732.4, 136.4], [-735.3, 136.6], [-738.2, 138.3], [-740.4, 141.6], [-744.4, 151.4], [-748.8, 149.6], [-730.8, 105.1], [-726.4, 106.9], [-730.4, 116.7], [-731, 120.5], [-730.1, 123.8], [-728.2, 126], [-725.8, 127.4], [-725.4, 127.6], [-503.6, 217.3], [-427.4, 248.9], [-372.3, 272.7], [-352.9, 279.6], [-341.7, 282.5], [-341.6, 282], [-352.7, 279.1], [-372.1, 272.2], [-373.2, 271.7]],
    sight: [[-325.6, 296.4], [-344.3, 292.1], [-355.8, 289], [-375.9, 281.9], [-431.3, 258], [-507.3, 226.5], [-729.1, 136.8], [-729.5, 136.6], [-732.4, 136.4], [-735.3, 136.6], [-738.2, 138.3], [-740.4, 141.6], [-746.3, 156], [-757.7, 151.4], [-735.9, 97.6], [-724.5, 102.3], [-730.4, 116.7], [-731, 120.5], [-730.1, 123.8], [-728.2, 126], [-725.8, 127.4], [-725.4, 127.6], [-503.6, 217.3], [-427.4, 248.9], [-372.3, 272.7], [-352.9, 279.6], [-341.7, 282.5], [-341.6, 282], [-352.7, 279.1], [-372.1, 272.2], [-373.2, 271.7]],
    floor: [[-728.7, 137.4], [-729.7, 137], [-732.4, 136.4], [-735.3, 136.6], [-738.2, 138.3], [-740.4, 141.6], [-746.6, 156.9], [-754.3, 153.8], [-731.8, 98.2], [-724.1, 101.3], [-730.4, 116.7], [-731, 120.5], [-730.1, 123.8], [-728.2, 126], [-725.8, 127.4], [-724.8, 127.8]],
  },
];
/** The campus outline with the ground before the gates. A gate that is not where it is expected stays closed. */
function opened(boundary: Vec2[], which: 'walk' | 'sight'): Vec2[] {
  for (const porch of PORCHES) {
    const way = porch[which], n = boundary.length;
    if (n < 3) return boundary;
    const a = closestEdge(boundary, ...way[0]), b = closestEdge(boundary, ...way.at(-1)!);
    if (a.distance > 1.2 || b.distance > 1.2 || closestEdge(boundary, ...(porch.mouth ?? porch.at)).distance > 1.2) continue;
    const kept: Vec2[] = [];
    for (let k = (b.edge + 1) % n; ; k = (k + 1) % n) { kept.push(boundary[k]); if (k === a.edge) break; }
    boundary = [...kept, ...way];
  }
  return boundary;
}

/** Height of the campus wall in metres. */
const WALL = 2.6;

export class Solids {
  private solids: Solid[];
  /** Where one can walk, and where the camera can be. */
  readonly ground: Vec2[];
  private sight: Vec2[];

  constructor(prisms: Prism[], boundary: Vec2[]) {
    const outline = boundary.length > 2 ? counterClockwise(boundary) : [];
    this.ground = opened(outline, 'walk');
    this.sight = opened(outline, 'sight');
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
      if (above < WALL && this.ground.length) {
        const p = Solids.push(above ? this.sight : this.ground, x, y, above ? r + 0.3 : r, -1);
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

  /** Metres that the camera can go along a level direction before the campus wall, or `max` if it is further away. */
  fence(x: number, y: number, dx: number, dy: number, max: number): number {
    let near = max;
    this.sight.forEach(([ax, ay], i) => {
      const [bx, by] = this.sight[(i + 1) % this.sight.length], wx = bx - ax, wy = by - ay, det = dx * wy - dy * wx;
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
