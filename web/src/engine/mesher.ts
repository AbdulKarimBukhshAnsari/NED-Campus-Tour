import { BufferAttribute, BufferGeometry, Color, DoubleSide, MeshLambertNodeMaterial, ShapeUtils, Vector2 } from 'three/webgpu';
import type { Vec2 } from '../types';
import { facade, KIND, type Kind, measure } from './surfaces';

export type P3 = [number, number, number];
/** Metres along a road, metres from its middle, half its width, and how fresh its paint is (0 to 1). */
export type P4 = [number, number, number, number];

/** Collects coloured faces into one geometry. Input is campus space (x east, y north, z up); output is three.js space. */
export class Mesher {
  private position: number[] = [];
  private normal: number[] = [];
  private color: number[] = [];
  private index: number[] = [];
  private lane: number[] = [];
  private tint = new Color();
  /** What the next faces are made of. */
  kind: Kind = KIND.plaster;

  /** Corners go counter-clockwise seen from the front. */
  face(corners: P3[], hex: string, triangles?: number[][], lane?: P4[]) {
    const [a, b, c] = corners, start = this.position.length / 3;
    const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    // Triangulated outlines are always flat roofs or ground, and their first corner may be concave.
    if (triangles) n = [0, 0, 1];
    const l = Math.hypot(n[0], n[1], n[2]) || 1;
    this.tint.set(hex);
    corners.forEach((p, i) => {
      this.position.push(p[0], p[2], -p[1]);
      this.normal.push(n[0] / l, n[2] / l, -n[1] / l);
      this.color.push(this.tint.r, this.tint.g, this.tint.b, this.kind + 0.5);
      this.lane.push(...(lane?.[i] ?? [0, 0, 0, 0]));
    });
    for (const t of triangles ?? corners.slice(2).map((_, i) => [0, i + 1, i + 2])) this.index.push(...t.map(i => i + start));
  }

  /** A flat counter-clockwise polygon facing up. */
  polygon(p: Vec2[], z: number, hex: string) {
    this.face(p.map(([x, y]) => [x, y, z]), hex, ShapeUtils.triangulateShape(p.map(v => new Vector2(...v)), []));
  }

  /** A box centred on (x, y, z), turned by `angle` radians counter-clockwise. */
  box(x: number, y: number, z: number, w: number, d: number, h: number, hex: string, angle = 0) {
    const c = Math.cos(angle), s = Math.sin(angle);
    const v = (i: number, j: number, k: number): P3 => {
      const a = (i * w) / 2, b = (j * d) / 2;
      return [x + a * c - b * s, y + a * s + b * c, z + (k * h) / 2];
    };
    this.face([v(-1, -1, 1), v(1, -1, 1), v(1, 1, 1), v(-1, 1, 1)], hex);
    this.face([v(-1, 1, -1), v(1, 1, -1), v(1, -1, -1), v(-1, -1, -1)], hex);
    this.face([v(-1, -1, -1), v(1, -1, -1), v(1, -1, 1), v(-1, -1, 1)], hex);
    this.face([v(1, -1, -1), v(1, 1, -1), v(1, 1, 1), v(1, -1, 1)], hex);
    this.face([v(1, 1, -1), v(-1, 1, -1), v(-1, 1, 1), v(1, 1, 1)], hex);
    this.face([v(-1, 1, -1), v(-1, -1, -1), v(-1, -1, 1), v(-1, 1, 1)], hex);
  }

  /**
   * A flat strip along a line, with round ends so that joining roads leave no gaps. `mark` says how visible the lane
   * paint is at a point; long pieces are divided so that it can change along the way.
   */
  strip(points: Vec2[], width: number, z: number, hex: string, mark?: (x: number, y: number) => number) {
    const r = width / 2, p = points.filter((v, i) => !i || Math.hypot(v[0] - points[i - 1][0], v[1] - points[i - 1][1]) > 0.01);
    const way = (i: number): Vec2 => { const a = p[Math.max(0, i)], b = p[Math.min(p.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
    const starts = p.map(() => 0);
    for (let i = 1; i < p.length; i++) starts[i] = starts[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]);
    p.forEach(([x, y], i) => {
      const [ux, uy] = way(Math.min(i, p.length - 2)), ring = Array.from({ length: 12 }, (_, k): Vec2 => [r * Math.cos((k * Math.PI) / 6), r * Math.sin((k * Math.PI) / 6)]);
      this.face(ring.map(([a, b]): P3 => [x + a, y + b, z - 0.0003]), hex, undefined, ring.map(([a, b]): P4 => [starts[i] + a * ux + b * uy, b * ux - a * uy, r, 0]));
    });
    // Mitred corners, so that lane paint bends with the road.
    const side = (i: number): Vec2 => {
      const a = way(i - 1), b = way(Math.min(i, p.length - 2)), from = i ? a : b, nx = -(from[1] + b[1]), ny = from[0] + b[0], l = Math.hypot(nx, ny);
      if (l < 0.4) return [-b[1] * r, b[0] * r];
      const k = Math.min(1.6, 1 / Math.max(0.3, (nx * -b[1] + ny * b[0]) / l)) * (r / l);
      return [nx * k, ny * k];
    };
    for (let i = 0; i < p.length - 1; i++) {
      const [a, b, m, n] = [p[i], p[i + 1], side(i), side(i + 1)], length = starts[i + 1] - starts[i], pieces = mark ? Math.max(1, Math.ceil(length / 5)) : 1;
      for (let k = 0; k < pieces; k++) {
        const [q0, q1] = [k / pieces, (k + 1) / pieces].map(t => {
          const x = a[0] + (b[0] - a[0]) * t, y = a[1] + (b[1] - a[1]) * t, w = [m[0] + (n[0] - m[0]) * t, m[1] + (n[1] - m[1]) * t];
          return { x, y, w, s: starts[i] + length * t, f: mark?.(x, y) ?? 0 };
        });
        const v = (q: typeof q0, s: number): P3 => [q.x + q.w[0] * s, q.y + q.w[1] * s, z], l = (q: typeof q0, s: number): P4 => [q.s, r * s, r, q.f];
        this.face([v(q0, -1), v(q1, -1), v(q1, 1), v(q0, 1)], hex, undefined, [l(q0, -1), l(q1, -1), l(q1, 1), l(q0, 1)]);
      }
    }
  }

  /** `ground` keeps the road coordinates instead of the wall measurements. */
  build(ground = false): BufferGeometry {
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(new Float32Array(this.position), 3));
    g.setAttribute('normal', new BufferAttribute(new Float32Array(this.normal), 3));
    g.setAttribute('color', new BufferAttribute(new Float32Array(this.color), 4));
    g.setIndex(this.index);
    if (ground) g.setAttribute('lane', new BufferAttribute(new Float32Array(this.lane), 4));
    else measure(g);
    return g;
  }
}

/** For small moving things without surface detail, such as the player. */
export const plainPaint = new MeshLambertNodeMaterial({ vertexColors: true, shadowSide: DoubleSide });
/** Shared by everything else built in code and by the building models. */
export const paint = facade;
