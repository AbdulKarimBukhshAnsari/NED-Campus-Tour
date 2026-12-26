import {
  BufferGeometry, DataTexture, Group, LinearFilter, LinearMipmapLinearFilter, Mesh, MeshLambertNodeMaterial, RepeatWrapping,
} from 'three/webgpu';
import { attribute, positionWorld, texture } from 'three/tsl';
import type { Area, Building, Gate, Layout, Vec2 } from '../types';
import { Mesher, paint, type P3 } from './mesher';
import { closestEdge, counterClockwise } from './solids';

const WALLS: Record<string, string[]> = {
  landmark: ['#e8d6b4', '#e3cfae'], department: ['#dcc7a2', '#d6c3a6', '#e0ceb0'], lecture: ['#d9bd98', '#d4b892'],
  food: ['#dca274', '#d99a78'], mosque: ['#f3f0e6'], service: ['#cfc9b8', '#c8c6bd'], hostel: ['#cfb596', '#c9ae93'],
  other: ['#d4ccbb', '#cdc4b4'],
};
const AREAS: Record<string, string> = { grass: '#6d9249', sports: '#b98f5f', parking: '#8d8c88', plaza: '#cdbfa6' };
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
    m.polygon(p, roof, '#b9b2a3');
    p.forEach(([ax, ay], i) => {
      const [bx, by] = p[(i + 1) % p.length], length = Math.hypot(bx - ax, by - ay);
      if (length < 0.05) return;
      const ux = (bx - ax) / length, uy = (by - ay) / length;
      // A rectangle on this wall: from s0 to s1 along it, z0 to z1 up, `out` metres in front.
      const panel = (s0: number, s1: number, z0: number, z1: number, out: number, hex: string) => {
        const v = (s: number, z: number): P3 => [ax + ux * s + uy * out, ay + uy * s - ux * out, z];
        m.face([v(s0, z0), v(s1, z0), v(s1, z1), v(s0, z1)], hex);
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
          panel(s - 0.8, s + 0.8, l * floor + floor * 0.35, l * floor + floor * 0.77, 0.11, '#46626e');
        }
      }
      for (const d of own) {
        const h = Math.min(2.7, roof * 0.8), angle = Math.atan2(uy, ux);
        panel(d.s - 1.5, d.s + 1.5, 0, h + 0.15, 0.09, '#f2ead9');
        panel(d.s - 1.25, d.s + 1.25, 0, h, 0.14, '#5b3a2b');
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

function buildGround({ boundary, areas, roads }: Layout): BufferGeometry {
  const m = new Mesher();
  if (boundary.length > 2) m.polygon(counterClockwise(boundary), 0, '#8f9862');
  // Big areas first, so that a lawn inside a plaza stays visible.
  const size = (a: Area) => { const xs = a.polygon.map(p => p[0]), ys = a.polygon.map(p => p[1]); return (Math.max(...xs) - Math.min(...xs)) * (Math.max(...ys) - Math.min(...ys)); };
  for (const a of areas.filter(a => a.polygon.length > 2).sort((a, b) => size(b) - size(a))) m.polygon(counterClockwise(a.polygon), 0, AREAS[a.kind] ?? '#b3ad86');
  const paths = roads.filter(r => r.kind === 'path'), streets = roads.filter(r => r.kind !== 'path');
  for (const r of streets) m.strip(r.points, r.width + 0.7, 0, '#d9d2c2');
  for (const r of paths) m.strip(r.points, r.width, 0, '#d2bf9c');
  for (const r of streets) m.strip(r.points, r.width, 0, '#6d6f72');
  return m.build();
}

/** A small repeating noise, so that plain ground still shows movement. */
function grain() {
  const n = 128, data = new Uint8Array(n * n * 4);
  let seed = 11;
  const random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const layers = [8, 32, 128].map(c => ({ c, v: Float32Array.from({ length: c * c }, random) }));
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    let sum = 0;
    for (const { c, v } of layers) {
      const fx = (x / n) * c, fy = (y / n) * c, ix = fx | 0, iy = fy | 0, tx = fx - ix, ty = fy - iy;
      const at = (i: number, j: number) => v[((iy + j) % c) * c + ((ix + i) % c)];
      sum += (at(0, 0) * (1 - tx) + at(1, 0) * tx) * (1 - ty) + (at(0, 1) * (1 - tx) + at(1, 1) * tx) * ty;
    }
    data.fill(Math.round((sum / layers.length) * 255), (y * n + x) * 4, (y * n + x) * 4 + 4);
  }
  const t = new DataTexture(data, n, n);
  t.wrapS = t.wrapT = RepeatWrapping;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}

/** `campus` holds what an environment model replaces (the boundary wall); ground, roads and paths always stay. */
export function buildWorld(layout: Layout) {
  const noise = grain(), group = new Group(), campus = new Group();
  const flat = () => {
    // Ground layers share one height. Without depth writes they paint in order and cannot flicker.
    const mat = new MeshLambertNodeMaterial({ depthWrite: false });
    const at = positionWorld.xz;
    mat.colorNode = attribute<'vec3'>('color', 'vec3').mul(texture(noise, at.div(9)).r.mul(0.22).add(texture(noise, at.div(70)).r.mul(0.2)).add(0.79));
    return mat;
  };
  const add = (to: Group, g: BufferGeometry, mat: MeshLambertNodeMaterial, order: number) => {
    const mesh = new Mesh(g, mat);
    mesh.renderOrder = order;
    mesh.receiveShadow = true;
    mesh.matrixAutoUpdate = false;
    to.add(mesh);
    return mesh;
  };
  const sand = new Mesher();
  sand.polygon([[-2000, -2000], [2000, -2000], [2000, 2000], [-2000, 2000]], 0, '#a89b78');
  add(group, sand.build(), flat(), -10);
  add(group, buildGround(layout), flat(), -9);
  add(campus, buildWall(layout), paint, 0).castShadow = true;
  group.add(campus);
  return { group, campus, noise };
}
