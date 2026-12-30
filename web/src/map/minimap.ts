/** The small corner map in the 3D view. A canvas, so that it can follow the player on every frame. */
import type { Building, Layout, Vec2 } from '../types';
import { h } from './dom';
import { isUnnamed } from './names';
import type { Point } from './view';

const SIZE = 168, SCALE = 0.62, SHARP = 2;

export class Minimap {
  readonly element = h('canvas', { class: 'tour-mini', width: SIZE * SHARP, height: SIZE * SHARP, 'aria-hidden': 'true' });
  private base: HTMLCanvasElement | null = null;
  private left = 0;
  private top = 0;
  private frame = 0;
  private route: Point[] = [];
  private building: Building | null = null;
  private player = { x: 0, y: 0, heading: 0 };

  constructor(private layout: Layout) {}

  private colour(name: string) { return getComputedStyle(this.element).getPropertyValue(name).trim(); }
  private trace(c: CanvasRenderingContext2D, points: Vec2[]) {
    c.beginPath();
    for (const [x, y] of points) c.lineTo(x, y);
  }

  private paint(): HTMLCanvasElement {
    const { layout } = this, every = [...layout.boundary, ...layout.buildings.flatMap(b => b.footprint), ...layout.gates.map((g): Vec2 => [g.x, g.y])], k = SCALE * SHARP;
    const xs = every.map(p => p[0]), ys = every.map(p => p[1]);
    this.left = Math.min(...xs) - 20;
    this.top = Math.max(...ys) + 20;
    const canvas = h('canvas', { width: Math.ceil((Math.max(...xs) + 20 - this.left) * k), height: Math.ceil((this.top - Math.min(...ys) + 20) * k) });
    const c = canvas.getContext('2d')!;
    c.setTransform(k, 0, 0, -k, -this.left * k, this.top * k);
    c.lineJoin = c.lineCap = 'round';
    const fill = (points: Vec2[], colour: string) => { this.trace(c, points); c.fillStyle = this.colour(colour); c.fill(); };
    if (layout.boundary.length > 2) fill(layout.boundary, '--land');
    for (const a of layout.areas) fill(a.polygon, a.kind === 'grass' || a.kind === 'sports' ? '--green' : '--paved');
    for (const kind of ['path', 'road']) for (const r of layout.roads) {
      if (r.kind !== kind) continue;
      this.trace(c, r.points);
      c.strokeStyle = this.colour(kind === 'path' ? '--walk' : '--road');
      c.lineWidth = kind === 'path' ? 1.4 : Math.max(5, r.width);
      c.stroke();
    }
    for (const b of layout.buildings) fill(b.footprint, isUnnamed(b) ? '--plain' : '--building');
    return canvas;
  }

  set(patch: { route?: Point[]; building?: Building | null; player?: { x: number; y: number; heading: number } }) {
    Object.assign(this, patch);
    if (!this.frame) this.frame = requestAnimationFrame(() => { this.frame = 0; this.draw(); });
  }

  private draw() {
    if (!this.element.clientWidth) return;
    this.base ??= this.paint();
    const c = this.element.getContext('2d')!, k = SCALE * SHARP, half = (SIZE * SHARP) / 2, { x, y, heading } = this.player;
    c.setTransform(1, 0, 0, 1, 0, 0);
    c.fillStyle = this.colour('--outside');
    c.fillRect(0, 0, half * 2, half * 2);
    c.drawImage(this.base, half - (x - this.left) * k, half - (this.top - y) * k);
    c.setTransform(k, 0, 0, -k, half - x * k, half + y * k);
    if (this.building) { this.trace(c, this.building.footprint); c.fillStyle = this.colour('--accent'); c.fill(); }
    if (this.route.length > 1) {
      this.trace(c, this.route.map(p => [p.x, p.y]));
      c.lineJoin = c.lineCap = 'round';
      c.strokeStyle = '#fff'; c.lineWidth = 9; c.stroke();
      c.strokeStyle = this.colour('--accent'); c.lineWidth = 5; c.stroke();
    }
    c.setTransform(SHARP, 0, 0, SHARP, half, half);
    c.rotate(heading);
    c.beginPath();
    c.moveTo(0, -10); c.lineTo(7, 7); c.lineTo(0, 3); c.lineTo(-7, 7); c.closePath();
    c.fillStyle = this.colour('--ink'); c.strokeStyle = '#fff'; c.lineWidth = 3;
    c.stroke(); c.fill();
  }

  dispose() { cancelAnimationFrame(this.frame); }
}
