import { BufferAttribute, BufferGeometry, Color, DoubleSide, MeshLambertNodeMaterial, ShapeUtils, Vector2 } from 'three/webgpu';
import type { Vec2 } from '../types';

export type P3 = [number, number, number];

/** Collects coloured faces into one geometry. Input is campus space (x east, y north, z up); output is three.js space. */
export class Mesher {
  private position: number[] = [];
  private normal: number[] = [];
  private color: number[] = [];
  private index: number[] = [];
  private tint = new Color();

  /** Corners go counter-clockwise seen from the front. */
  face(corners: P3[], hex: string, triangles?: number[][]) {
    const [a, b, c] = corners, start = this.position.length / 3;
    const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    // Triangulated outlines are always flat roofs or ground, and their first corner may be concave.
    if (triangles) n = [0, 0, 1];
    const l = Math.hypot(n[0], n[1], n[2]) || 1;
    this.tint.set(hex);
    for (const p of corners) {
      this.position.push(p[0], p[2], -p[1]);
      this.normal.push(n[0] / l, n[2] / l, -n[1] / l);
      this.color.push(this.tint.r, this.tint.g, this.tint.b);
    }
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

  /** A flat strip along a line, with round ends so that joining roads leave no gaps. */
  strip(points: Vec2[], width: number, z: number, hex: string) {
    const r = width / 2;
    points.forEach(([x, y], i) => {
      this.polygon(Array.from({ length: 12 }, (_, k): Vec2 => [x + r * Math.cos((k * Math.PI) / 6), y + r * Math.sin((k * Math.PI) / 6)]), z, hex);
      const next = points[i + 1];
      if (!next) return;
      const l = Math.hypot(next[0] - x, next[1] - y);
      if (!l) return;
      const nx = (-(next[1] - y) / l) * r, ny = ((next[0] - x) / l) * r;
      this.face([[x - nx, y - ny, z], [next[0] - nx, next[1] - ny, z], [next[0] + nx, next[1] + ny, z], [x + nx, y + ny, z]], hex);
    });
  }

  build(): BufferGeometry {
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(new Float32Array(this.position), 3));
    g.setAttribute('normal', new BufferAttribute(new Float32Array(this.normal), 3));
    g.setAttribute('color', new BufferAttribute(new Float32Array(this.color), 3));
    g.setIndex(this.index);
    return g;
  }
}

/** Shared by everything built in code, so it compiles once and merges well. */
export const paint = new MeshLambertNodeMaterial({ vertexColors: true, shadowSide: DoubleSide });
