/** Reads the plain parts of our own model files without a browser, the way the app does. */
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { Matrix4, Quaternion, Vector3 } from 'three';
import { CLIMB, CLOSED, sticksOut } from '../src/engine/floors';
import { basin, detailed, Props, round, type Shape, shapesOf, standing } from '../src/engine/props';
import { counterClockwise, Solids } from '../src/engine/solids';
import { layout } from './data';

interface Mesh { name: string; material: string; points: number[]; copies: Matrix4[] }
const DIR = resolve(import.meta.dirname, '../public/models'), PARTS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 } as Record<string, number>;
const ARRAYS = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array } as Record<number, any>;

/** Every mesh of a file as corners of triangles, with the matrix of each copy. */
export function read(name: string): Mesh[] {
  const b = readFileSync(resolve(DIR, `${name}.glb`)), n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n).toString()), bin = b.subarray(28 + n), out: Mesh[] = [];
  const view = (i: number) => {
    const v = j.bufferViews[i], c = v.extensions?.EXT_meshopt_compression;
    if (!c) return { data: bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength), stride: v.byteStride };
    const data = new Uint8Array(c.count * c.byteStride);
    MeshoptDecoder.decodeGltfBuffer(data, c.count, c.byteStride, bin.subarray(c.byteOffset ?? 0, (c.byteOffset ?? 0) + c.byteLength), c.mode, c.filter);
    return { data, stride: c.byteStride };
  };
  const values = (i: number) => {
    const a = j.accessors[i], T = ARRAYS[a.componentType], k = PARTS[a.type], { data, stride } = view(a.bufferView), step = stride ?? k * T.BYTES_PER_ELEMENT, max = a.normalized ? 2 ** (8 * T.BYTES_PER_ELEMENT - (T.name.startsWith('U') ? 0 : 1)) - 1 : 1;
    const from = data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength), at = new DataView(from), get = { 5120: 'getInt8', 5121: 'getUint8', 5122: 'getInt16', 5123: 'getUint16', 5125: 'getUint32', 5126: 'getFloat32' }[a.componentType as 5120] as 'getFloat32';
    const list: number[] = [];
    for (let e = 0; e < a.count; e++) for (let c = 0; c < k; c++) list.push(at[get]((a.byteOffset ?? 0) + e * step + c * T.BYTES_PER_ELEMENT, true) / max);
    return list;
  };
  const visit = (i: number, parent: Matrix4) => {
    const o = j.nodes[i], own = o.matrix ? new Matrix4().fromArray(o.matrix) : new Matrix4().compose(new Vector3(...(o.translation ?? [0, 0, 0])), new Quaternion(...(o.rotation ?? [0, 0, 0, 1])), new Vector3(...(o.scale ?? [1, 1, 1])));
    const m = parent.clone().multiply(own), many = o.extensions?.EXT_mesh_gpu_instancing?.attributes;
    let copies = [m];
    if (many) {
      const t = values(many.TRANSLATION), r = many.ROTATION !== undefined ? values(many.ROTATION) : null, s = many.SCALE !== undefined ? values(many.SCALE) : null;
      copies = Array.from({ length: t.length / 3 }, (_, e) => m.clone().multiply(new Matrix4().compose(new Vector3(...t.slice(e * 3, e * 3 + 3)), r ? new Quaternion(...r.slice(e * 4, e * 4 + 4)) : new Quaternion(), s ? new Vector3(...s.slice(e * 3, e * 3 + 3)) : new Vector3(1, 1, 1))));
    }
    if (o.mesh !== undefined) for (const p of j.meshes[o.mesh].primitives) {
      const pos = values(p.attributes.POSITION), idx = p.indices !== undefined ? values(p.indices) : pos.map((_, k) => k).slice(0, pos.length / 3), points: number[] = [];
      for (const k of idx) points.push(pos[k * 3], pos[k * 3 + 1], pos[k * 3 + 2]);
      out.push({ name: o.name ?? '', material: j.materials?.[p.material]?.name ?? '', points, copies });
    }
    for (const c of o.children ?? []) visit(c, m);
  };
  for (const i of j.scenes[j.scene ?? 0].nodes) visit(i, new Matrix4());
  return out;
}
const placed = (m: Mesh) => { const v = new Vector3(), out: number[] = []; for (const c of m.copies) for (let i = 0; i < m.points.length; i += 3) out.push(...v.set(m.points[i], m.points[i + 1], m.points[i + 2]).applyMatrix4(c).toArray()); return out; };

/** The whole campus as the visitor meets it, as life.ts and index.ts put it together once everything is loaded. */
export function campus(only?: string[]): Props {
  const prisms = layout.buildings.map(b => ({ id: b.id, footprint: b.footprint, height: Math.max(2.5, b.height) })), props = new Props(new Solids(prisms, layout.boundary)), known = new Set<string>();
  for (const id of [...[...layout.buildings, ...layout.gates].map(b => b.id), 'civil-walk']) {
    if (!existsSync(resolve(DIR, `${id}.glb`)) || (only && !only.includes(id))) continue;
    const hard: number[] = [], leaves: number[] = [], b = layout.buildings.find(b => b.id === id), ring = b && counterClockwise(b.footprint), shut = !!b && CLOSED.has(id);
    for (const m of read(id)) { const into = /^leaf/.test(m.material) ? leaves : hard; for (const v of placed(m)) into.push(v); }
    props.put(id, [...props.floors.add(id, hard, shut ? (x0, y0, x1, y1) => sticksOut(ring!, x0, y0, x1, y1) : undefined, process.env.HIGH ? +process.env.HIGH : CLIMB[id]), ...standing(leaves)]);
    if (b && !shut) known.add(id);
  }
  props.outlines = new Solids(prisms.filter(p => !known.has(p.id)), layout.boundary);
  if (only && !only.includes('environment')) return props;
  const scenery = (name: string) => {
    const solid: Shape[] = [];
    for (const m of read(name)) {
      if (m.copies.length === 1 && /^(boundary|wires$|cricket|lane-)/.test(m.name)) continue;
      const open = detailed(m.name, m.points);
      if (open || /^flat-/.test(m.name)) { const all = placed(m), up = props.floors.add(m.name, all); if (open) solid.push(...up, ...basin(m.name, all)); }
      if (!open) { const s = shapesOf(m.name, m.points); for (const c of m.copies) solid.push(...s(c.elements)); }
    }
    return solid;
  };
  const trunks = JSON.parse(readFileSync(resolve(import.meta.dirname, '../../blender/environment/trunks.json'), 'utf8')) as { x: number; y: number; r: number }[], solid: Shape[] = trunks.map(t => round(t.x, t.y, t.r));
  solid.push(...scenery('environment'));
  props.put('campus', solid);
  if (existsSync(resolve(DIR, 'north-west-lane.glb'))) props.put('north-west-lane', scenery('north-west-lane'));
  return props;
}
export const ready = MeshoptDecoder.ready;
