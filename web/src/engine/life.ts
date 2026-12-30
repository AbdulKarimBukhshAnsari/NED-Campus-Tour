/**
 * A living campus: students on the footpaths, small groups, two buses, parked motorbikes, birds and cats.
 * Only what is near the player exists. People far behind are used again ahead, so a few dozen fill the whole campus.
 * Everybody is invented: no person, bus or timetable here is real.
 */
import { type BufferGeometry, Group, InstancedMesh, Matrix4, Mesh, type Object3D, type PerspectiveCamera, Vector3 } from 'three/webgpu';
import type { Graph } from '../graph';
import type { Building, Layout, Vec2 } from '../types';
import { buildBody, WEARS } from './body';
import { bicycle, BUS, type Look, makeBirds, makeBus, makeCats, makePeople, motorbike, parked, type Pose } from './figures';
import type { Player } from './player';
import { basin, box, detailed, gap, type Props, round, type Shape, shapesOf } from './props';
import { closestEdge, counterClockwise, inside, type Solids } from './solids';
import trunks from '../../../blender/environment/trunks.json';

const WALKERS = 30, SEATED = 22, CATS = 2, NEAR = 9, FAR = 105, GONE = 125, FINE = 4, FINE_REACH = 9, KEEP = 0.62;
const PERSON = 0.27, CAT = 0.17, FLEE = 3.6;

// Cotton that has been washed many times: nothing bright.
const TOPS = ['#c9c6bd', '#3a4350', '#7c8794', '#5c3b38', '#575c4b', '#a89d86', '#7f8284', '#2a2d32', '#8a6b56', '#aeb4b6', '#4d5560', '#4a5a58'];
const JEANS = ['#2b313b', '#3d4756', '#25262a', '#5d5648', '#46474a', '#6f6552'];
const SUITS = ['#cfcbc0', '#b3ac9c', '#666c70', '#474e55', '#837b69', '#33363b', '#9aa2a8', '#6a7064'];
const PRINTS = ['#7d5257', '#4b6166', '#a08a68', '#5a5166', '#bdb3a4', '#4f5d74', '#76806c', '#94777a', '#30383f', '#85644f'];
const SCARVES = ['#cbc6bb', '#2c2d31', '#9f917f', '#5f434b', '#5d6b76', '#a8958f', '#54594d', '#a5a1a8'];
const SKINS = ['#94674a', '#a5765a', '#80573d', '#b38766', '#6d4833', '#9c6f52'];
const BAGS = ['#25272b', '#3b4350', '#4b3a36', '#474a3e', '#5f564a'];
const SHOES = ['#2a2522', '#1d1d1f', '#54483c', '#8d8a83', '#3b322b'];

interface Segment { a: string; b: string; ax: number; ay: number; ux: number; uy: number; length: number; side: number }
/** How someone reacts to a bump: steps aside, sways, and looks at the visitor for a while. `flee` is for cats. */
interface Nerves { shape: Shape; aside: Vec2; sway: Vec2; swing: Vec2; look: number; cool: number; flee: number }
interface Walker extends Nerves { cat: boolean; segment: Segment; along: number; speed: number; x: number; y: number; dodge: Vec2; keep: number; pose: Pose; rest: number; gone: boolean; lag: number; held: number }
interface Seat extends Nerves { spot: Spot | null; pose: Pose }
interface Bus { mesh: Mesh; s: number; speed: number; x: number; y: number; heading: number; shape: Shape; waited: number }
interface Spot { x: number; y: number; heading: number; sit: number; seed: number }

function dress(random: () => number): Look {
  const pick = (list: string[]) => list[Math.floor(random() * list.length)], W = WEARS;
  const look = { top: pick(TOPS), bottom: pick(JEANS), skin: pick(SKINS), scarf: pick(SCARVES), bag: pick(BAGS), shoes: pick(SHOES), wears: random() < 0.55 ? W.bag : 0 };
  if (random() < 0.46) {
    // A long shirt with a dupatta or a hijab.
    look.top = pick(PRINTS);
    look.bottom = random() < 0.5 ? look.top : pick(['#c6c1b5', '#2a2c31', '#aca290']);
    look.wears |= W.kameez | W.shalwar | W.sleeves | (random() < 0.5 ? W.hijab : W.long | W.dupatta);
  } else if (random() < 0.42) {
    look.top = look.bottom = pick(SUITS);
    look.wears |= W.kameez | W.shalwar | W.sleeves | W.short | (random() < 0.5 ? W.beard : 0);
  } else look.wears |= W.trousers | W.short | (random() < 0.5 ? W.sleeves : W.shirt) | (random() < 0.3 ? W.beard : 0);
  return look;
}

/** Repeatable, so that the same campus appears on every visit. */
const dice = (seed: number) => () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
const turn = (from: number, to: number, share: number) => from + Math.atan2(Math.sin(to - from), Math.cos(to - from)) * share;

const nerves = (r: number): Nerves => ({ shape: round(0, 0, r), aside: [0, 0], sway: [0, 0], swing: [0, 0], look: 0, cool: 0, flee: 0 });
const SAY = { person: ['Careful!', 'Sorry!', 'Oh, excuse me!', 'No problem!', 'After you.'], ride: ['Careful with the bike!', 'Slow down a little, please!'], cat: ['Meow!'] };

/** Corners of all triangles of a mesh. */
function triangles(g: BufferGeometry): number[] {
  const p = g.getAttribute('position'), out: number[] = [];
  for (let i = 0; i < (g.index?.count ?? p.count); i++) { const k = g.index ? g.index.getX(i) : i; out.push(p.getX(k), p.getY(k), p.getZ(k)); }
  return out;
}

/** A line that can be followed by distance. */
class Track {
  readonly length: number;
  private at: number[] = [0];
  constructor(readonly points: Vec2[]) {
    for (let i = 1; i < points.length; i++) this.at.push(this.at[i - 1] + Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]));
    this.length = this.at.at(-1) ?? 0;
  }
  point(s: number): Vec2 {
    let i = 1;
    while (i < this.at.length - 1 && this.at[i] < s) i++;
    const [a, b] = [this.points[i - 1], this.points[i]], t = (s - this.at[i - 1]) / (this.at[i] - this.at[i - 1] || 1);
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
  }
}

/**
 * The way of the buses: in from the public road through the main gate, up one side of the avenue, round the
 * roundabout and out on the other side. Null if the data has no such pair of roads.
 */
function busTrack(layout: Layout): Track | null {
  const road = (id: string) => layout.roads.find(r => r.id === `osm-${id}`)?.points;
  const up = road('1042968598'), round = road('1293261452'), down = road('1042968599'), main = road('551898329');
  if (!up || !round || !down || !main) return null;
  const line = new Track([...main].reverse()), gate = up[0], far = down.at(-1)!;
  const near = (p: Vec2) => { let best = 0; for (let s = 0; s < line.length; s += 2) if (Math.hypot(line.point(s)[0] - p[0], line.point(s)[1] - p[1]) < Math.hypot(line.point(best)[0] - p[0], line.point(best)[1] - p[1])) best = s; return best; };
  const a = near(gate), b = near(far), middle = round.reduce((s, p) => [s[0] + p[0] / round.length, s[1] + p[1] / round.length], [0, 0]);
  const wide = round.slice(1, 9).map((p): Vec2 => [middle[0] + (p[0] - middle[0]) * 1.25, middle[1] + (p[1] - middle[1]) * 1.25]);
  let points: Vec2[] = [...[110, 60, 28].map(d => line.point(Math.max(0, a - d))), ...up.slice(0, -1), ...wide, ...down.slice(2), ...[24, 60, 110].map(d => line.point(Math.min(line.length, b + d)))];
  // Cut the corners a few times for a drivable curve.
  for (let k = 0; k < 3; k++) points = points.flatMap((p, i): Vec2[] => {
    const q = points[i + 1];
    if (!q) return [p];
    const l = Math.hypot(q[0] - p[0], q[1] - p[1]), t = Math.min(0.25, 5 / (l || 1)), cut = (t: number): Vec2 => [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t];
    return i ? [cut(t), cut(1 - t)] : [p, cut(1 - t)];
  });
  return new Track(points);
}

export interface LifeState {
  people: { x: number; y: number; fade: number; sit: number; heading: number; look: number }[];
  buses: { x: number; y: number; heading: number; speed: number }[]; cats: { x: number; y: number; flee: number }[];
}

export class Life {
  readonly group = new Group();
  /** The few people near the visitor get a finer body than those far away. */
  private close = makePeople(FINE, buildBody(0.034, 0.0165));
  private people = makePeople(WALKERS + SEATED, buildBody(0.07, 0.042));
  private looks: Float32Array[] = [];
  private cats = makeCats(CATS, ['#8f6a48', '#6b6661']);
  private walkers: Walker[] = [];
  private segments: Segment[] = [];
  private from = new Map<string, Segment[]>();
  private spots: Spot[] = [];
  private seats: Seat[] = [];
  private buses: Bus[] = [];
  private track: Track | null;
  private bikes: Mesh | null = null;
  private birds: Mesh;
  private random = dice(2024);
  private boxes: { b: Building; p: Vec2[]; x0: number; y0: number; x1: number; y1: number }[];
  private last: Vec2 = [NaN, NaN];
  private calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  private tick = 0;
  private settle = true;
  private line: string | null = null;
  private silent = 0;
  private since = 0;
  private visitor!: Player;

  constructor(private layout: Layout, private graph: Graph, private solids: Solids, private props: Props) {
    this.boxes = layout.buildings.filter(b => b.footprint.length > 2).map(b => {
      const xs = b.footprint.map(p => p[0]), ys = b.footprint.map(p => p[1]);
      return { b, p: counterClockwise(b.footprint), x0: Math.min(...xs), y0: Math.min(...ys), x1: Math.max(...xs), y1: Math.max(...ys) };
    });
    this.findSegments();
    for (let i = 0; i < WALKERS + SEATED; i++) this.looks.push(this.people.colours(dress(this.random), this.random() < 0.7 ? 1 : 0));
    this.findSpots();
    for (let i = 0; i < SEATED; i++) this.seats.push({ ...nerves(PERSON), spot: null, pose: { x: 0, y: 0, heading: 0, height: 0.93 + this.random() * 0.13, phase: this.random() * 40, pace: 0, sit: 0, fade: 0 } });
    this.track = busTrack(layout);
    if (this.track) for (const [i, stripe] of ['#4c625a', '#4b5868'].entries()) {
      const mesh = makeBus(stripe);
      this.buses.push({ mesh, s: this.track.length * (0.2 + i * 0.5), speed: 0, x: 0, y: 0, heading: 0, shape: box(0, 0, 0, BUS.width / 2, BUS.length / 2, 0.1), waited: 0 });
      this.group.add(mesh);
    }
    this.birds = makeBirds(this.flocks(), this.calm);
    this.group.add(this.close.mesh, this.people.mesh, this.cats.mesh, this.birds);
    this.park();
    // For tests only; removed from normal builds.
    if (import.meta.env.DEV || import.meta.env.MODE === 'test') Object.assign(window, { __life: () => this.state(), __crowd: this });
  }

  // ---- Places --------------------------------------------------------------------------------------------------------

  /** Metres to the nearest building, negative inside one, up to `max`. */
  private clearance(x: number, y: number, max: number): number {
    let best = max;
    for (const o of this.boxes) {
      if (x < o.x0 - best || x > o.x1 + best || y < o.y0 - best || y > o.y1 + best) continue;
      if (inside(o.p, x, y)) return -1;
      best = Math.min(best, closestEdge(o.p, x, y).distance);
    }
    return best;
  }
  private within(x: number, y: number, margin: number) {
    const p = this.layout.boundary;
    return p.length < 3 || (inside(p, x, y) && closestEdge(p, x, y).distance > margin);
  }

  /** Pieces of footpath that stay well clear of walls, in both directions. People keep to the left of each. */
  private findSegments() {
    const streets = this.layout.roads.filter(r => r.kind !== 'path');
    for (const a of this.graph.values()) for (const { to, length } of a.links) {
      const b = this.graph.get(to)!;
      if (length < 0.3) continue;
      const ux = (b.x - a.x) / length, uy = (b.y - a.y) / length;
      let room = 4, open = true;
      for (let s = 0; s <= length; s += Math.min(1, length / 2)) {
        const x = a.x + ux * s, y = a.y + uy * s;
        room = Math.min(room, this.clearance(x, y, 4));
        if (!this.within(x, y, 1.5)) open = false;
      }
      if (!open || room < KEEP + 0.15) continue;
      const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      let width = 0;
      for (const r of streets) for (let i = 1; i < r.points.length; i++) {
        const [p, q] = [r.points[i - 1], r.points[i]], dx = q[0] - p[0], dy = q[1] - p[1], l2 = dx * dx + dy * dy;
        const t = l2 ? Math.min(1, Math.max(0, ((mx - p[0]) * dx + (my - p[1]) * dy) / l2)) : 0;
        if (Math.hypot(p[0] + dx * t - mx, p[1] + dy * t - my) < 0.6 && Math.abs(dx * uy - dy * ux) < Math.sqrt(l2) * 0.3) width = Math.max(width, r.width);
      }
      const s: Segment = { a: a.id, b: b.id, ax: a.x, ay: a.y, ux, uy, length, side: Math.min(room - KEEP, width ? width / 2 - 0.5 : 0.3) };
      this.segments.push(s);
      this.from.set(a.id, [...(this.from.get(a.id) ?? []), s]);
    }
  }

  /** Free ground for people to stand on: off the ways, away from walls, trees and lamps. */
  private free(x: number, y: number, room: number, off: number): boolean {
    if (!this.within(x, y, 3) || this.clearance(x, y, room) < room) return false;
    for (const r of this.layout.roads) for (let i = 1; i < r.points.length; i++) {
      const [ax, ay] = r.points[i - 1], dx = r.points[i][0] - ax, dy = r.points[i][1] - ay, l2 = dx * dx + dy * dy;
      const t = l2 ? Math.min(1, Math.max(0, ((x - ax) * dx + (y - ay) * dy) / l2)) : 0;
      if (Math.hypot(ax + dx * t - x, ay + dy * t - y) < r.width / 2 + off) return false;
    }
    return this.props.clear(x, y, 0.95, null, false);
  }

  private findSpots() {
    const random = dice(77), sites: Vec2[] = [];
    this.spots = [];
    for (const n of this.graph.values()) {
      if (sites.some(s => Math.hypot(s[0] - n.x, s[1] - n.y) < 48) || this.clearance(n.x, n.y, 30) > 28) continue;
      for (let k = 0; k < 8; k++) {
        const a = random() * 6.28, d = 2.6 + random() * 2.5, x = n.x + Math.cos(a) * d, y = n.y + Math.sin(a) * d;
        if (!this.free(x, y, 1.7, 1.1)) continue;
        sites.push([x, y]);
        const size = 2 + Math.floor(random() * 3), round = 0.42 + size * 0.085, start = random() * 6.28;
        for (let i = 0; i < size; i++) {
          const t = start + (i / size) * 6.28 + (random() - 0.5) * 0.3;
          this.spots.push({ x: x + Math.sin(t) * round, y: y + Math.cos(t) * round, heading: t + Math.PI + (random() - 0.5) * 0.5, sit: 0, seed: random() * 40 });
        }
        break;
      }
    }
  }

  private flocks() {
    const random = dice(9), birds = [];
    for (const [x, y] of [[190, -230], [40, 10], [-230, 130], [-120, -160]]) for (let i = 0; i < 6; i++) {
      const crow = i > 3;
      birds.push({ x: x + (random() - 0.5) * 50, y: y + (random() - 0.5) * 50, z: crow ? 15 + random() * 8 : 34 + random() * 32, radius: crow ? 16 + random() * 16 : 12 + random() * 26,
        speed: (random() < 0.5 ? -1 : 1) * (crow ? 0.3 : 0.24) * (0.8 + random() * 0.4), phase: random() * 6.28, span: crow ? 0.85 : 1.5, flap: crow ? 1 : 0.25 });
    }
    return birds;
  }

  /** Motorbikes and bicycles in short rows beside entrances. */
  private park() {
    this.props.put('parked', []);
    const random = dice(31), items: Parameters<typeof parked>[0] = [], rows: Vec2[] = [];
    const shapes = [motorbike('#5a2523'), motorbike('#1d2126'), motorbike('#2f3f52'), bicycle('#3c4a43'), bicycle('#4d3432')];
    for (const { b, p } of this.boxes) for (const e of b.entrances) {
      const w = closestEdge(p, e.x, e.y), [tx, ty] = [-w.ny, w.nx];
      for (const side of random() < 0.5 ? [1, -1] : [-1, 1]) {
        const at = (i: number): Vec2 => [w.x + w.nx * 2.1 + tx * side * (4 + i * 0.85), w.y + w.ny * 2.1 + ty * side * (4 + i * 0.85)], n = 2 + Math.floor(random() * 4);
        if (rows.length > 15 || rows.some(r => Math.hypot(r[0] - e.x, r[1] - e.y) < 55)) break;
        if (!Array.from({ length: n }, (_, i) => at(i)).every(q => this.free(q[0], q[1], 1.05, 1.2))) continue;
        rows.push([e.x, e.y]);
        for (let i = 0; i < n; i++) items.push({ shape: shapes[Math.floor(random() ** 1.5 * shapes.length)], x: at(i)[0], y: at(i)[1], heading: Math.atan2(-w.nx, -w.ny) + (random() - 0.5) * 0.16 });
        break;
      }
    }
    if (this.bikes) { this.bikes.removeFromParent(); this.bikes.geometry.dispose(); }
    this.bikes = items.length ? parked(items) : null;
    if (this.bikes) this.group.add(this.bikes);
    this.props.put('parked', items.map(i => box(i.x, i.y, -i.heading, 0.3, 0.92)));
    shapes.forEach(s => s.dispose());
  }

  /** Trees, lamps and benches come with a model, which must still have all its copies. From then on they are solid, and people sit on the benches. */
  learn(root: Object3D) {
    const benches: Spot[] = [], solid = [...trunks.map(t => round(t.x, t.y, t.r)), ...this.scenery(root, benches)];
    this.props.put('campus', solid);
    this.park();
    this.findSpots();
    this.spots.push(...benches.filter(b => this.clearance(b.x, b.y, 1) > 0.3));
    for (const s of this.seats) s.spot = null;
    this.settle = true;
    this.since = this.tick;
  }

  /** What is solid in a file of scenery. Footpaths and steps in it can be walked on from then on; places to sit are added to `benches`. */
  scenery(root: Object3D, benches: Spot[] = []): Shape[] {
    const m = new Matrix4(), at = new Vector3(), ahead = new Vector3(), random = dice(5), solid: Shape[] = [];
    root.updateMatrixWorld(true);
    root.traverse(o => {
      if (!(o instanceof InstancedMesh)) return;
      const name = o.name || o.parent?.name || '', points = o.geometry.getAttribute('position'), low: number[] = [];
      for (let i = 0; i < points.count; i++) low.push(points.getX(i), points.getY(i), points.getZ(i));
      const open = detailed(name, low), shapes = open ? () => [] : shapesOf(name, low), faces = open || /^flat-/.test(name) ? triangles(o.geometry) : [];
      if (faces.length) {
        const all: number[] = [], up = this.props.floors;
        for (let i = 0; i < o.count; i++) {
          o.getMatrixAt(i, m);
          m.premultiply(o.matrixWorld);
          for (let k = 0; k < faces.length; k += 3) all.push(...at.set(faces[k], faces[k + 1], faces[k + 2]).applyMatrix4(m).toArray());
        }
        // Kerbs and slabs carry whoever walks over them; only wide things also stop someone.
        const upright = up.add(name, all);
        if (open) solid.push(...upright, ...basin(name, all));
      }
      for (let i = 0; i < o.count; i++) {
        o.getMatrixAt(i, m);
        m.premultiply(o.matrixWorld);
        solid.push(...shapes(m.elements));
        if (!/bench/.test(name) || random() < 0.35) continue;
        at.setFromMatrixPosition(m);
        ahead.set(0, 0, -1).transformDirection(m);
        const heading = Math.atan2(ahead.x, -ahead.z), both = random() < 0.6;
        for (const s of both ? [-0.4, 0.4] : [random() - 0.5]) benches.push({ x: at.x + Math.cos(heading) * s, y: -at.z - Math.sin(heading) * s, heading: heading - s * 0.4, sit: 1, seed: random() * 40 });
      }
    });
    return solid;
  }

  // ---- Movement ------------------------------------------------------------------------------------------------------

  /** Puts a walker on a footpath at a suitable distance from the player. */
  private send(w: Walker, x: number, y: number, close: number, far: number, view: Vec2 | null) {
    const near = this.segments.filter(s => { const d = Math.hypot(s.ax + (s.ux * s.length) / 2 - x, s.ay + (s.uy * s.length) / 2 - y); return d > close - 10 && d < far + 10; });
    w.gone = true;
    if (!near.length) return;
    const total = near.reduce((n, s) => n + s.length, 0);
    for (let k = 0; k < 24; k++) {
      let r = this.random() * total, i = 0;
      while (i < near.length - 1 && r > near[i].length) r -= near[i++].length;
      const s = near[i], along = Math.min(s.length, r), px = s.ax + s.ux * along, py = s.ay + s.uy * along, d = Math.hypot(px - x, py - y);
      if (d < close || d > far) continue;
      // Nobody appears in front of the visitor's eyes.
      if (view && d < 60 && (px - x) * view[0] + (py - y) * view[1] > 0) continue;
      const free = this.props.resolve(px - s.uy * s.side * w.keep, py + s.ux * s.side * w.keep, w.shape.r, w.shape);
      if (!free || Math.hypot(free[0] - px, free[1] - py) > 3) continue;
      Object.assign(w, { segment: s, along, x: free[0], y: free[1], dodge: [0, 0], aside: [0, 0], sway: [0, 0], swing: [0, 0], look: 0, flee: 0, lag: 0, held: 0, gone: false, rest: 0 });
      [w.shape.x, w.shape.y] = free;
      w.pose.z = w.shape.z = this.props.floors.stand(free[0], free[1]);
      w.pose.heading = Math.atan2(s.ux, s.uy);
      w.pose.fade = 0;
      return;
    }
  }

  /** Where a walker should be: beside the middle of the path. */
  private goal(w: Walker): Vec2 {
    const s = w.segment;
    return [s.ax + s.ux * w.along - s.uy * s.side * w.keep, s.ay + s.uy * w.along + s.ux * s.side * w.keep];
  }

  /** The nearest path for a cat that ran off. */
  private rejoin(w: Walker) {
    let best = Infinity;
    for (const s of this.segments) {
      const t = Math.min(s.length, Math.max(0, (w.x - s.ax) * s.ux + (w.y - s.ay) * s.uy)), d = Math.hypot(s.ax + s.ux * t - w.x, s.ay + s.uy * t - w.y);
      if (d < best) { best = d; w.segment = s; w.along = t; }
    }
  }

  /** Moves someone to a point as far as there is room, at `most` metres. Never into the visitor. */
  private shift(o: { x: number; y: number }, shape: Shape, x: number, y: number, most: number) {
    const p = this.props.resolve(x, y, shape.r, shape);
    if (!p) return;
    const dx = p[0] - o.x, dy = p[1] - o.y, k = Math.min(1, most / (Math.hypot(dx, dy) || 1)), nx = o.x + dx * k, ny = o.y + dy * k, v = this.visitor;
    const now = Math.hypot(nx - v.x, ny - v.y);
    if (now < v.shape.r + shape.r && now < Math.hypot(o.x - v.x, o.y - v.y)) return;
    // Cut short, the step may end in a wall.
    const q = k < 1 ? this.solids.resolve(nx, ny, shape.r) : p;
    if (q) { [o.x, o.y] = [shape.x, shape.y] = q; shape.z = this.props.floors.at(q[0], q[1], shape.z ?? 0); }
  }

  private walk(w: Walker, dt: number, player: Player, show: boolean) {
    const p = w.pose, d = Math.hypot(w.x - player.x, w.y - player.y), x0 = w.x, y0 = w.y;
    w.rest -= dt;
    if (w.flee > 0) {
      if ((w.flee -= dt) <= 0) this.rejoin(w);
      const l = Math.hypot(...w.aside) || 1, step = FLEE * dt;
      this.shift(w, w.shape, w.x + (w.aside[0] / l) * step, w.y + (w.aside[1] / l) * step, step * 1.2);
      // Blocked: try another way, still away from the visitor.
      if (Math.hypot(w.x - x0, w.y - y0) < step * 0.4) {
        const a = Math.atan2(w.x - player.x, w.y - player.y) + (this.random() - 0.5) * 3;
        w.aside = [Math.sin(a), Math.cos(a)];
      }
      if (w.flee <= 0) w.aside = [0, 0];
    } else {
      const moving = !this.calm && w.rest <= 0;
      // Someone who is held up does not leave their place on the path behind.
      if (moving && w.lag < 1.7) w.along += w.speed * dt;
      while (w.along > w.segment.length) {
        w.along -= w.segment.length;
        const all = this.from.get(w.segment.b) ?? [], on = all.filter(s => s.b !== w.segment.a);
        // Mostly straight on; back only at the end of a path.
        const list = on.length ? on : all;
        if (!list.length) { w.gone = true; return; }
        const straight = list.reduce((a, b) => (b.ux * w.segment.ux + b.uy * w.segment.uy > a.ux * w.segment.ux + a.uy * w.segment.uy ? b : a));
        w.segment = this.random() < 0.6 ? straight : list[Math.floor(this.random() * list.length)];
      }
      const s = w.segment, [tx, ty] = this.goal(w);
      // Step aside for the visitor, trees, lamps, buses and each other.
      let ox = 0, oy = 0;
      if (d < 70) this.props.near(w.x, w.y, 0.9, w.shape, (o, gap, nx, ny) => {
        const push = (o === player.shape ? 0.9 : 0.62) + (w.cat ? 0 : 0.1) - gap;
        if (push <= 0) return;
        const sideways = nx * -s.uy + ny * s.ux >= 0 ? 1 : -1;
        ox += nx * push * 0.5 - s.uy * sideways * push;
        oy += ny * push * 0.5 + s.ux * sideways * push;
      });
      const long = Math.max(1, Math.hypot(ox, oy) / 1.1), quick = Math.min(1, dt * 4);
      w.dodge[0] += (ox / long - w.dodge[0]) * quick;
      w.dodge[1] += (oy / long - w.dodge[1]) * quick;
      const follow = Math.min(1, dt * 3.2), most = (w.look > 0 ? 1.9 : w.speed * 1.5 + 0.2) * dt;
      if (!this.calm) this.shift(w, w.shape, w.x + (tx + w.dodge[0] + w.aside[0] - w.x) * follow, w.y + (ty + w.dodge[1] + w.aside[1] - w.y) * follow, most);
      w.lag = Math.hypot(tx - w.x, ty - w.y);
      // Held up for long: turn round, and if that does not help either, start somewhere else.
      w.held = moving && w.lag > 1.6 && Math.hypot(w.x - x0, w.y - y0) < 0.25 * dt ? w.held + dt : Math.max(0, w.held - dt * 0.5);
      if (w.held > 3 && w.held < 3 + dt) {
        const back = this.segments.find(o => o.a === s.b && o.b === s.a);
        if (back) { w.along = Math.min(back.length, Math.max(0, (w.x - back.ax) * back.ux + (w.y - back.ay) * back.uy)); w.segment = back; }
      }
    }
    const went = Math.hypot(w.x - x0, w.y - y0), speed = went / Math.max(dt, 1e-3);
    if (w.look > 0 && !w.cat) p.heading = turn(p.heading, Math.atan2(player.x - w.x, player.y - w.y), Math.min(1, dt * 5));
    else if (speed > 0.25) p.heading = turn(p.heading, Math.atan2(w.x - x0, w.y - y0), Math.min(1, dt * (w.flee > 0 ? 12 : 6)));
    p.pace += (Math.min(1, speed / 1.1) - p.pace) * Math.min(1, dt * 7);
    p.phase += (went * 5.1) / p.height + (1 - p.pace) * dt * 0.9 * (this.calm ? 0 : 1);
    p.x = w.x; p.y = w.y;
    const goal = show && d < GONE - 8 && w.held < 9 ? 1 : 0;
    p.fade += Math.sign(goal - p.fade) * Math.min(Math.abs(goal - p.fade), dt * 1.6);
    if (w.held >= 9 && p.fade <= 0) w.gone = true;
  }

  /** The visitor touched someone. */
  private bump(o: Nerves, player: Player, who: 'person' | 'cat', at: { x: number; y: number }, seated = false) {
    if (o.cool > 0) return;
    const away = Math.atan2(at.x - player.x, at.y - player.y), way = player.speed < 0 ? player.heading + Math.PI : player.heading, ux = Math.sin(way), uy = Math.cos(way);
    // To the other side than the visitor, who can then go on.
    const side = -player.round.side || (Math.sin(away - way) >= 0 ? 1 : -1), hard = Math.min(1, Math.abs(player.speed) / 6);
    o.cool = 0.9;
    o.look = 1.8;
    if (!this.calm) {
      if (who === 'cat') { o.flee = 1.5; o.aside = [Math.sin(away) + uy * side * 0.8, Math.cos(away) - ux * side * 0.8]; }
      else {
        o.swing = [o.swing[0] + Math.sin(away) * (0.6 + hard * 0.7), o.swing[1] + Math.cos(away) * (0.6 + hard * 0.7)];
        if (!seated) o.aside = [uy * side * 0.8 + ux * 0.15, -ux * side * 0.8 + uy * 0.15];
      }
    }
    if (this.silent > 0) return;
    this.silent = 9;
    const lines = who === 'cat' ? SAY.cat : player.mode === 'bike' ? SAY.ride : SAY.person;
    this.line = lines[Math.floor(this.random() * lines.length)];
  }
  /** What someone just said, once. */
  heard(): string | null { const line = this.line; this.line = null; return line; }

  /** Lets a bump die away, and turns the head to the visitor meanwhile. */
  private calmDown(o: Nerves, pose: Pose, player: Player, dt: number) {
    o.cool -= dt;
    o.look -= dt;
    for (const k of [0, 1] as const) {
      o.swing[k] += (-o.sway[k] * 70 - o.swing[k] * 7) * Math.min(dt, 0.03);
      o.sway[k] = Math.min(0.12, Math.max(-0.12, o.sway[k] + o.swing[k] * Math.min(dt, 0.03)));
    }
    if (o.look <= 0 && Math.hypot(pose.x - player.x, pose.y - player.y) > 1.3) { const k = Math.min(1, dt * 1.5); o.aside[0] -= o.aside[0] * k; o.aside[1] -= o.aside[1] * k; }
    pose.z = (pose.z ?? 0) + ((o.shape.z ?? 0) - (pose.z ?? 0)) * Math.min(1, dt * 12);
    const off = o.look > 0 ? turn(0, Math.atan2(player.x - pose.x, player.y - pose.y) - pose.heading, 1) : 0, s = Math.sin(pose.heading), c = Math.cos(pose.heading), old = pose.nudge?.[2] ?? 0;
    pose.nudge = [o.sway[0] * c - o.sway[1] * s, -(o.sway[0] * s + o.sway[1] * c), old + (Math.max(-1.15, Math.min(1.15, off)) - old) * Math.min(1, dt * 7)];
  }

  /** Where a bus is when it has gone `s` metres: its two axles are on the way. */
  private axles(s: number) {
    const track = this.track!, f = track.point(Math.min(track.length, s - BUS.front)), r = track.point(Math.max(0, s - BUS.rear)), span = BUS.rear - BUS.front, heading = Math.atan2(f[0] - r[0], f[1] - r[1]);
    const k = BUS.rear * (Math.hypot(f[0] - r[0], f[1] - r[1]) / span);
    return { x: r[0] + Math.sin(heading) * k, y: r[1] + Math.cos(heading) * k, heading };
  }

  private drive(dt: number, player: Player) {
    const track = this.track;
    if (!track) return;
    const crowd = [...this.walkers.filter(w => !w.gone), ...this.seats.filter(s => s.spot && !s.pose.sit)].map(w => w.shape);
    this.buses.forEach((b, i) => {
      const other = this.buses[1 - i], space = other ? (other.s - b.s + track.length) % track.length : Infinity;
      // Slower in bends; stops for the visitor, for anyone on the road, and behind the other bus.
      const bend = Math.abs(turn(0, Math.atan2(track.point(b.s + 9)[0] - b.x, track.point(b.s + 9)[1] - b.y) - b.heading, 1));
      let goal = Math.max(2.2, 6.2 - bend * 9), left = Infinity;
      const near = (o: { x: number; y: number }) => Math.hypot(o.x - b.x, o.y - b.y) < 18, front = b.s + BUS.length / 2;
      const way = near(player) || crowd.some(near) ? Array.from({ length: 13 }, (_, k) => track.point(Math.min(track.length, front - 1 + k))) : [];
      const room = (o: Shape, side: number) => way.forEach(([x, y], k) => { if (Math.hypot(o.x - x, o.y - y) < BUS.width / 2 + o.r + side) left = Math.min(left, k - 1); });
      if (way.length) {
        room(player.shape, 0.35);
        // Someone who does not move on is passed at walking pace after a while; they are pushed to the side.
        if (b.waited < 7) for (const o of crowd) if (near(o)) room(o, 0.05);
      }
      goal = Math.min(goal, Math.sqrt(5 * Math.max(0, left - 1.6)));
      if (space < 16 || this.calm) goal = 0;
      b.waited = goal < 0.3 && b.speed < 0.3 ? b.waited + dt : Math.max(0, b.waited - dt * 2);
      if (b.waited >= 7) goal = Math.min(goal, 1);
      b.speed += Math.max(-(left < 3 ? 12 : 5) * dt, Math.min(1.1 * dt, goal - b.speed));
      const next = (b.s + Math.max(0, b.speed) * dt) % track.length, at = this.axles(next), to = { ...b.shape, x: at.x, y: at.y, ux: Math.cos(at.heading), uy: -Math.sin(at.heading) };
      const v = player.shape, close = gap(to, v.x, v.y).d;
      // Whatever happens, never into the visitor.
      if (b.x && close < v.r + 0.05 && close < gap(b.shape, v.x, v.y).d) b.speed = 0;
      else { b.s = next; Object.assign(b, at); Object.assign(b.shape, to); }
      b.mesh.position.set(b.x, 0, -b.y);
      b.mesh.rotation.y = -b.heading;
      // The ends of the way lie on the public road, more than 100 m from the gate.
      b.mesh.visible = b.s > 6 && b.s < track.length - 6;
    });
  }

  private rest(dt: number, player: Player, share: number) {
    const { x, y } = player;
    if (this.tick % 20 === 0) {
      const count = Math.round(SEATED * share), wanted = this.spots.map(s => ({ s, d: Math.hypot(s.x - x, s.y - y) })).filter(e => e.d < FAR).sort((a, b) => a.d - b.d).slice(0, count);
      const free = new Set(wanted.map(e => e.s));
      for (const seat of this.seats) if (seat.spot && !free.delete(seat.spot)) seat.spot = null;
      for (const seat of this.seats) {
        if (seat.spot || seat.pose.fade > 0) continue;
        // Nobody appears on top of the visitor, nor beside them except on arrival.
        const next = [...free].find(s => Math.hypot(s.x - x, s.y - y) > (this.settle ? 1.6 : 9));
        if (!next) break;
        free.delete(next);
        seat.spot = next;
        Object.assign(seat, nerves(PERSON));
        seat.pose.z = seat.shape.z = this.props.floors.stand(next.x, next.y);
        Object.assign(seat.pose, { x: next.x, y: next.y, heading: next.heading, sit: next.sit, phase: next.seed });
      }
      // A new place is taken once the person has faded away from the old one.
      if (this.seats.every(s => s.spot) || this.tick > this.since + 90) this.settle = false;
    }
    for (const seat of this.seats) {
      const { spot, pose, shape } = seat, goal = spot ? 1 : 0;
      if (spot?.sit) {
        // The knees of a seated person stick out in front of the bench.
        pose.heading = turn(pose.heading, spot.heading + (seat.look > 0 ? turn(0, Math.atan2(x - pose.x, y - pose.y) - spot.heading, 0.2) : 0), Math.min(1, dt * 4));
        shape.x = pose.x + Math.sin(pose.heading) * 0.26;
        shape.y = pose.y + Math.cos(pose.heading) * 0.26;
      } else if (spot) {
        const [x0, y0] = [pose.x, pose.y];
        shape.x = x0; shape.y = y0;
        const tx = spot.x + seat.aside[0], ty = spot.y + seat.aside[1], k = Math.min(1, dt * 4);
        if (!this.calm && Math.hypot(tx - x0, ty - y0) > 0.02) this.shift(pose, shape, x0 + (tx - x0) * k, y0 + (ty - y0) * k, 1.8 * dt);
        const went = Math.hypot(pose.x - x0, pose.y - y0);
        pose.pace += (Math.min(1, went / dt / 1.1) - pose.pace) * Math.min(1, dt * 8);
        pose.phase += went * 5.1;
        pose.heading = turn(pose.heading, seat.look > 0 ? Math.atan2(x - pose.x, y - pose.y) : spot.heading, Math.min(1, dt * 4));
      }
      this.calmDown(seat, pose, player, dt);
      pose.fade += Math.sign(goal - pose.fade) * Math.min(Math.abs(goal - pose.fade), dt * 1.6);
      if (!this.calm) pose.phase += dt * 0.9;
    }
  }

  /** `night` goes from 0 by day to 1 at night, when fewer people are about. */
  update(dt: number, player: Player, camera: PerspectiveCamera, night = 0) {
    const { x, y } = player, first = !(Math.hypot(x - this.last[0], y - this.last[1]) < 40);
    this.visitor = player;
    this.silent -= dt;
    if (first) { this.settle = true; this.since = this.tick; }
    this.last = [x, y];
    const share = 1 - night * 0.72, e = camera.matrixWorld.elements, view: Vec2 = [-e[8], e[10]];
    while (this.walkers.length < WALKERS + CATS && this.segments.length) {
      const cat = this.walkers.length >= WALKERS;
      this.walkers.push({ ...nerves(cat ? CAT : PERSON), cat, lag: 0, held: 0, segment: this.segments[0], along: 0, speed: cat ? 0.75 : 1.05 + this.random() * 0.5, x: 0, y: 0, dodge: [0, 0], keep: cat ? 1 : 0.55 + this.random() * 0.45, rest: 0, gone: true,
        pose: { x: 0, y: 0, heading: 0, height: cat ? 1 + this.random() * 0.15 : 0.92 + this.random() * 0.15, phase: this.random() * 40, pace: 1, sit: 0, fade: 0 } });
    }
    const met = player.touch;
    if (met) {
      const w = this.walkers.find(w => w.shape === met), s = this.seats.find(s => s.shape === met);
      if (w) { this.bump(w, player, w.cat ? 'cat' : 'person', w); if (!w.cat) w.rest = Math.max(w.rest, 1.5); else if (!this.calm) w.rest = 0; }
      else if (s) this.bump(s, player, 'person', s.pose, s.pose.sit > 0.5);
    }
    const drawn: { pose: Pose; look: Float32Array }[] = [];
    this.walkers.forEach((w, i) => {
      const cat = i >= WALKERS, show = cat || i < WALKERS * share, far = Math.hypot(w.x - x, w.y - y) > (cat ? 60 : GONE);
      if (first || (w.gone && this.tick % 15 === i % 15) || (far && !w.gone && (w.pose.fade <= 0 || far))) this.send(w, x, y, first ? (cat ? 5 : NEAR) : cat ? 25 : 45, cat ? 45 : FAR, first ? null : view);
      if (w.gone) { w.pose.fade = 0; w.pose.x = x; w.pose.y = y; } else { this.walk(w, dt, player, show); this.calmDown(w, w.pose, player, dt); }
      if (first && !w.gone && show) w.pose.fade = 1;
      if (cat) {
        // Cats walk a little, then sit down for a while.
        if (w.rest < -5 && this.random() < dt * 0.25) w.rest = 6 + this.random() * 14;
        // A startled one jumps first.
        w.pose.sit = w.flee > 1.15 ? -0.26 * Math.sin(((1.5 - w.flee) / 0.35) * Math.PI) : Math.max(0, w.pose.sit) + ((w.rest > 0.4 || this.calm ? 1 : 0) - Math.max(0, w.pose.sit)) * Math.min(1, dt * 4);
        w.pose.phase += w.pose.pace * dt * 6;
        this.cats.set(i - WALKERS, w.pose);
      } else drawn.push({ pose: w.pose, look: this.looks[i] });
    });
    this.rest(first ? 1 : dt, player, share);
    this.seats.forEach((s, i) => drawn.push({ pose: s.pose, look: this.looks[WALKERS + i] }));
    // Those behind the camera are left out, except near ones, whose shadow may fall into the picture.
    const c = camera.position, ahead = (p: Pose, far: number) => far < 14 || ((p.x - c.x) * view[0] + (p.y + c.z) * view[1]) / Math.hypot(view[0], view[1]) > far * 0.5;
    const order = drawn.map(d => ({ ...d, far: Math.hypot(d.pose.x - c.x, d.pose.y + c.z) })).filter(d => d.pose.fade > 0 && ahead(d.pose, d.far)).sort((a, b) => a.far - b.far);
    let fine = 0;
    while (fine < FINE && order[fine]?.far < FINE_REACH) { this.close.set(fine, order[fine].pose, order[fine].look); fine++; }
    order.slice(fine).forEach((d, i) => this.people.set(i, d.pose, d.look));
    this.close.show(fine);
    this.people.show(order.length - fine);
    this.cats.changed();
    this.drive(dt, player);
    this.props.movers = [player.shape, ...this.walkers.filter(w => !w.gone && w.pose.fade > 0.3).map(w => w.shape), ...this.seats.filter(s => s.pose.fade > 0.3).map(s => s.shape), ...this.buses.filter(b => b.mesh.visible).map(b => b.shape)];
    this.birds.visible = night < 0.5;
    this.tick++;
  }

  state(): LifeState {
    const at = ({ x, y, fade, sit, heading }: Pose, look: number) => ({ x, y, fade, sit, heading, look });
    return {
      people: [...this.walkers.slice(0, WALKERS).filter(w => !w.gone).map(w => at(w.pose, w.look)), ...this.seats.filter(s => s.spot).map(s => at(s.pose, s.look))],
      buses: this.buses.map(({ x, y, heading, speed }) => ({ x, y, heading, speed })), cats: this.walkers.slice(WALKERS).filter(w => !w.gone).map(w => ({ x: w.x, y: w.y, flee: w.flee })),
    };
  }

  dispose() {
    this.group.traverse(o => { if (o instanceof Mesh) o.geometry.dispose(); });
    for (const m of [this.close.mesh, this.people.mesh, this.cats.mesh, this.birds]) (m.material as { dispose(): void }).dispose();
    this.group.removeFromParent();
  }
}
