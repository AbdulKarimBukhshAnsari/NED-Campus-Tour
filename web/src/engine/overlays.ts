import {
  AdditiveBlending, BufferAttribute, BufferGeometry, CanvasTexture, CylinderGeometry, DoubleSide, Group, Mesh, MeshBasicNodeMaterial,
  type PerspectiveCamera, SRGBColorSpace, Sprite, SpriteNodeMaterial,
} from 'three/webgpu';
import { color, fract, mix, smoothstep, texture, time, uv, vec4 } from 'three/tsl';
import type { Graph } from '../graph';
import type { Store } from '../state';
import type { Building, Layout, Vec2 } from '../types';
import { closestEdge, counterClockwise, inside, type Solids } from './solids';
import { steady } from './tone';

/** A flat strip with mitred corners. uv.x is metres along it, uv.y runs across from 0 to 1. */
function ribbon(points: Vec2[], width: number, height: number): BufferGeometry {
  const p = points.filter((v, i) => !i || Math.hypot(v[0] - points[i - 1][0], v[1] - points[i - 1][1]) > 0.05);
  const n = p.length, position: number[] = [], uvs: number[] = [], index: number[] = [];
  const dir = (a: Vec2, b: Vec2): Vec2 => { const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
  let along = 0;
  for (let i = 0; i < n; i++) {
    const at = p[i], before = i ? dir(p[i - 1], at) : null, after = i < n - 1 ? dir(at, p[i + 1]) : null;
    const a = before ?? after!, b = after ?? before!;
    let nx = -(a[1] + b[1]), ny = a[0] + b[0];
    const l = Math.hypot(nx, ny);
    if (l < 0.2) { nx = -a[1]; ny = a[0]; } else { nx /= l; ny /= l; }
    const mitre = Math.min(2, 1 / Math.max(0.3, nx * -a[1] + ny * a[0])) * (width / 2);
    if (i) { const q = p[i - 1]; along += Math.hypot(at[0] - q[0], at[1] - q[1]); }
    position.push(at[0] - nx * mitre, height, -(at[1] - ny * mitre), at[0] + nx * mitre, height, -(at[1] + ny * mitre));
    uvs.push(along, 0, along, 1);
    if (i) { const s = i * 2; index.push(s - 2, s, s - 1, s - 1, s, s + 1); }
  }
  return geometry(position, uvs, index);
}

/** An upright strip around a footprint, `out` metres in front of the walls. uv.y runs up from 0 to 1. */
function curtain(p: Vec2[], out: number, height: number): BufferGeometry {
  const position: number[] = [], uvs: number[] = [], index: number[] = [];
  p.forEach(([ax, ay], i) => {
    const [bx, by] = p[(i + 1) % p.length], l = Math.hypot(bx - ax, by - ay) || 1, ux = ((bx - ax) / l) * out, uy = ((by - ay) / l) * out, s = i * 4;
    const x0 = ax - ux + uy, y0 = ay - uy - ux, x1 = bx + ux + uy, y1 = by + uy - ux;
    position.push(x0, 0.05, -y0, x1, 0.05, -y1, x1, height, -y1, x0, height, -y0);
    uvs.push(0, 0, l, 0, l, 1, 0, 1);
    index.push(s, s + 1, s + 2, s, s + 2, s + 3);
  });
  return geometry(position, uvs, index);
}

function geometry(position: number[], uvs: number[], index: number[]): BufferGeometry {
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
  g.setAttribute('uv', new BufferAttribute(new Float32Array(uvs), 2));
  g.setIndex(index);
  return g;
}

const glow = () => new MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: DoubleSide, fog: false, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 });

/** The route, a light over its end, and an outline around the selected building. */
export class Guides {
  readonly group = new Group();
  private line = new Mesh(new BufferGeometry(), glow());
  private outline = new Mesh(new BufferGeometry(), glow());
  private beacon: Mesh<CylinderGeometry, MeshBasicNodeMaterial>;
  private off: () => void;

  constructor(store: Store, private graph: Graph, private buildings: Building[]) {
    const across = uv().y.sub(0.5).abs().mul(2);
    const pulse = smoothstep(0.55, 1, fract(uv().x.add(across.mul(0.9)).div(5).sub(time.mul(0.8))));
    const core = smoothstep(0.5, 0.36, across);
    this.line.material.colorNode = steady.mul(mix(color('#0a8dff'), color('#ffffff'), core.mul(pulse).mul(0.9)));
    this.line.material.opacityNode = core.mul(0.95).add(smoothstep(1, 0.4, across).mul(0.4)).min(1);
    this.outline.material.colorNode = steady.mul(color('#ffb52e'));
    this.outline.material.opacityNode = uv().y.oneMinus().pow(1.6).mul(0.85);
    const light = glow();
    light.blending = AdditiveBlending;
    light.colorNode = steady.mul(color('#12a5ff'));
    light.opacityNode = uv().y.oneMinus().pow(2).mul(0.55);
    this.beacon = new Mesh(new CylinderGeometry(0.9, 0.9, 9, 24, 1, true).translate(0, 4.5, 0), light);
    [this.outline, this.line, this.beacon].forEach((m, i) => { m.renderOrder = 5 + i; m.frustumCulled = false; m.visible = false; });
    this.group.add(this.line, this.outline, this.beacon);
    const draw = () => this.draw(store.get().route, store.get().selectedBuildingId);
    this.off = store.subscribe(draw, ['route', 'selectedBuildingId']);
    draw();
  }

  private draw(route: readonly string[], selected: string | null) {
    const points = route.flatMap((id): Vec2[] => { const n = this.graph.get(id); return n ? [[n.x, n.y]] : []; });
    const swap = (m: Mesh, g: BufferGeometry | null) => { m.visible = !!g; if (g) { m.geometry.dispose(); m.geometry = g; } };
    swap(this.line, points.length > 1 ? ribbon(points, 1.7, 0.06) : null);
    const end = points.at(-1);
    this.beacon.visible = !!end;
    if (end) this.beacon.position.set(end[0], 0, -end[1]);
    const b = this.buildings.find(b => b.id === selected);
    swap(this.outline, b && b.footprint.length > 2 ? curtain(counterClockwise(b.footprint), 0.25, 3) : null);
  }

  dispose() {
    this.off();
    for (const m of [this.line, this.outline, this.beacon]) { m.geometry.dispose(); m.material.dispose(); }
  }
}

interface Anchor { x: number; y: number; z: number; nx: number; ny: number }
interface Sign { id: string; name: string; anchors: Anchor[]; sprite?: Sprite; aspect: number; used: number }
const NEAR = 75, SHOWN = 6, KEPT = 20;

/** Names on the buildings around the player. Each sits on the wall that faces the player. */
/** Gates and buildings whose models carry their name in real letters. */
const LETTERED = new Set(['gate-main', 'gate-south', 'gate-ku', 'mechanical-labs-1', 'mechanical-labs-2', 'electrical-labs', 'environmental-1', 'chemical', 'petroleum-3', 'textile',
  'csit', 'urban', 'food-centre', 'girls-common-room-1', 'girls-common-room-2', 'civil-classrooms']);

export class Signs {
  readonly group = new Group();
  private signs: Sign[];
  private tick = 0;

  constructor(layout: Layout, private solids: Solids) {
    this.signs = layout.buildings.filter(b => b.footprint.length > 2 && !LETTERED.has(b.id) && !/name not confirmed/i.test(b.name)).map(b => {
      const p = counterClockwise(b.footprint), z = Math.min(4.3, Math.max(3.4, b.height * 0.8));
      const at = (e: { x: number; y: number; nx: number; ny: number }): Anchor => ({ x: e.x + e.nx * 0.9, y: e.y + e.ny * 0.9, z, nx: e.nx, ny: e.ny });
      const walls = p.flatMap(([ax, ay], i) => {
        const [bx, by] = p[(i + 1) % p.length], l = Math.hypot(bx - ax, by - ay);
        return l < 6 ? [] : [at({ x: (ax + bx) / 2, y: (ay + by) / 2, nx: (by - ay) / l, ny: -(bx - ax) / l })];
      });
      return { id: b.id, name: b.name, anchors: [...b.entrances.map(e => at(closestEdge(p, e.x, e.y))), ...walls], aspect: 1, used: 0 };
    });
    for (const g of layout.gates) {
      // Inside a gate building the building's own sign is enough.
      if (layout.buildings.some(b => inside(b.footprint, g.x, g.y)) || LETTERED.has(g.id)) continue;
      this.signs.push({ id: g.id, name: g.name, anchors: [{ x: g.x, y: g.y, z: 7.4, nx: 0, ny: 0 }], aspect: 1, used: 0 });
    }
  }

  update(x: number, y: number, camera: PerspectiveCamera) {
    if (this.tick++ % 8) return;
    const c = camera.position, found: { sign: Sign; a: Anchor; d: number }[] = [];
    for (const sign of this.signs) {
      let best: Anchor | null = null, bestD = NEAR;
      for (const a of sign.anchors) {
        const dx = c.x - a.x, dy = -c.z - a.y;
        if ((a.nx || a.ny) && dx * a.nx + dy * a.ny < 0.5) continue;
        const d = Math.hypot(x - a.x, y - a.y);
        if (d < bestD) { best = a; bestD = d; }
      }
      if (best) found.push({ sign, a: best, d: bestD });
    }
    found.sort((p, q) => p.d - q.d);
    const shown = new Set<Sign>();
    for (const { sign, a } of found) {
      if (shown.size >= SHOWN) break;
      const dx = a.x - c.x, dy = a.y + c.z, dz = a.z - c.y, d = Math.hypot(dx, dy, dz);
      if (d < 0.5 || this.solids.cast([c.x, -c.z, c.y], [dx / d, dy / d, dz / d], d - 0.05)) continue;
      const s = (sign.sprite ??= this.make(sign)), h = Math.min(2, Math.max(0.3, d * 0.036));
      s.position.set(a.x, a.z, -a.y);
      s.scale.set(h * sign.aspect, h, 1);
      sign.used = this.tick;
      shown.add(sign);
    }
    for (const s of this.signs) if (s.sprite) s.sprite.visible = shown.has(s);
    const idle = this.signs.filter(s => s.sprite && !shown.has(s)).sort((p, q) => p.used - q.used);
    while (idle.length > KEPT - SHOWN) this.drop(idle.shift()!);
  }

  private make(sign: Sign): Sprite {
    const canvas = document.createElement('canvas'), g = canvas.getContext('2d')!;
    const font = '600 40px system-ui, sans-serif';
    g.font = font;
    canvas.width = Math.min(1024, Math.ceil(g.measureText(sign.name).width) + 56);
    canvas.height = 72;
    sign.aspect = canvas.width / canvas.height;
    g.fillStyle = 'rgba(20, 38, 48, 0.96)';
    g.beginPath();
    g.roundRect(0, 0, canvas.width, canvas.height, 16);
    g.fill();
    g.font = font;
    g.fillStyle = '#fff';
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillText(sign.name, canvas.width / 2, 38, canvas.width - 40);
    const map = new CanvasTexture(canvas);
    map.colorSpace = SRGBColorSpace;
    // Hidden signs are found with rays, so a sign is never half sunk into its own wall.
    const material = new SpriteNodeMaterial({ map, depthTest: false, depthWrite: false, fog: false, toneMapped: false });
    material.colorNode = texture(map).mul(vec4(steady, 1));
    const sprite = new Sprite(material);
    sprite.renderOrder = 10;
    this.group.add(sprite);
    return sprite;
  }

  private drop(sign: Sign) {
    const s = sign.sprite;
    if (!s) return;
    this.group.remove(s);
    s.material.map?.dispose();
    s.material.dispose();
    sign.sprite = undefined;
  }

  dispose() { this.signs.forEach(s => this.drop(s)); }
}
