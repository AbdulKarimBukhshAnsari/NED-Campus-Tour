/** Street lamps, and the map of the campus from above that tells the light where walls and lamps are. */
import {
  Box3, type BufferAttribute, DataTexture, Group, InstancedMesh, LinearFilter, type Material, Matrix4, Mesh, type MeshStandardNodeMaterial,
  type Node, type Object3D, PointLight, RGFormat, UnsignedByteType, Vector3,
} from 'three/webgpu';
import { dot, float, positionGeometry, step, uniform, vec3 } from 'three/tsl';
import type { Building } from '../types';

const SIZE = 920, PIXELS = 1024, NEAR_LAMPS = 4, REACH = 17;
/** Colour of the lamps: warm white, as LED street lights in Karachi often are. */
const LAMP = [1, 0.75, 0.47] as const;

/** Repeated box blur in both directions, close to a soft round one. */
function blur(a: Float32Array, n: number, radius: number) {
  const b = new Float32Array(a.length), width = radius * 2 + 1;
  for (let pass = 0; pass < 4; pass++) {
    const [from, to, one, line] = pass % 2 ? [b, a, n, 1] : [a, b, 1, n];
    for (let i = 0; i < n; i++) {
      let sum = 0;
      for (let k = -radius; k <= radius; k++) sum += from[i * line + Math.min(n - 1, Math.max(0, k)) * one];
      for (let j = 0; j < n; j++) {
        to[i * line + j * one] = sum / width;
        sum += from[i * line + Math.min(n - 1, j + radius + 1) * one] - from[i * line + Math.max(0, j - radius) * one];
      }
    }
  }
}

export class NightLights {
  readonly group = new Group();
  readonly size = SIZE;
  readonly map: DataTexture;
  /** Brightness of the lamps, 0 by day. */
  private power = uniform(0);
  readonly lamp = vec3(...LAMP).mul(this.power).mul(0.68) as unknown as Node<'vec3'>;
  private pixels = new Uint8Array(PIXELS * PIXELS * 2);
  private heads: Vector3[] = [];
  private lights: PointLight[] = [];
  private owned: Material[] = [];

  constructor(buildings: Building[]) {
    const canvas = document.createElement('canvas'), g = canvas.getContext('2d', { willReadFrequently: true })!;
    canvas.width = canvas.height = PIXELS;
    g.fillRect(0, 0, PIXELS, PIXELS);
    for (const b of buildings) {
      const shade = Math.round(255 * Math.min(1, 0.35 + b.height / 14));
      g.fillStyle = `rgb(${shade}, 0, 0)`;
      g.beginPath();
      for (const [x, y] of b.footprint) g.lineTo((x / SIZE + 0.5) * PIXELS, (0.5 - y / SIZE) * PIXELS);
      g.fill();
    }
    const drawn = g.getImageData(0, 0, PIXELS, PIXELS).data, close = new Float32Array(PIXELS * PIXELS).map((_, i) => drawn[i * 4] / 255), wide = close.slice();
    blur(close, PIXELS, 1);
    blur(wide, PIXELS, 5);
    for (let i = 0; i < close.length; i++) this.pixels[i * 2] = 255 * Math.max(0.2, 1 - close[i] * 0.45 - wide[i] * 0.5);
    this.map = new DataTexture(this.pixels, PIXELS, PIXELS, RGFormat, UnsignedByteType);
    this.map.magFilter = this.map.minFilter = LinearFilter;
    this.map.needsUpdate = true;
    // Always the same number of lights, since a change would rebuild every material.
    for (let i = 0; i < NEAR_LAMPS; i++) {
      const l = new PointLight('#ffdcae', 0, REACH, 2);
      l.position.set(0, -50, 0);
      this.lights.push(l);
      this.group.add(l);
    }
  }

  /** Makes every object or material whose name contains "lamp" glow at night, and lights the ground below it. */
  add(root: Object3D) {
    root.updateMatrixWorld(true);
    const matrix = new Matrix4(), box = new Box3();
    root.traverse(o => {
      if (!(o instanceof Mesh) || Array.isArray(o.material)) return;
      let named = /lamp/i.test(o.material.name);
      for (let p: Object3D | null = o; p && !named; p = p.parent) named = /lamp/i.test(p.name);
      if (!named) return;
      const at = o.geometry.getAttribute('position') as BufferAttribute;
      box.setFromBufferAttribute(at);
      // The head is the part near the top that reaches farthest from the foot of the pole.
      const top = box.max.y - (box.max.y - box.min.y) * 0.08, reach = Math.max(-box.min.x, box.max.x, -box.min.z, box.max.z), out = reach > 0.8 ? reach * 0.5 : 0;
      const head = new Vector3(), v = new Vector3();
      let n = 0;
      for (let i = 0; i < at.count; i++) if (v.fromBufferAttribute(at, i).y > top && Math.hypot(v.x, v.z) >= out) { head.add(v); n++; }
      if (!n) return;
      head.divideScalar(n);
      const material = o.material.clone() as MeshStandardNodeMaterial, p = positionGeometry;
      const isHead = step(float(top), p.y).mul(step(float(out * out), dot(p.xz, p.xz)));
      material.emissiveNode = vec3(...LAMP).mul(isHead).mul(this.power).mul(5);
      this.owned.push(material);
      o.material = material;
      const count = o instanceof InstancedMesh ? o.count : 1;
      for (let i = 0; i < count; i++) {
        matrix.copy(o.matrixWorld);
        if (o instanceof InstancedMesh) { const m = new Matrix4(); o.getMatrixAt(i, m); matrix.multiply(m); }
        this.heads.push(head.clone().applyMatrix4(matrix));
      }
    });
    this.paintPools();
  }

  private paintPools() {
    const sum = new Float32Array(PIXELS * PIXELS), k = SIZE / PIXELS, far = Math.ceil(26 / k);
    for (const h of this.heads) {
      const cx = (h.x / SIZE + 0.5) * PIXELS, cz = (h.z / SIZE + 0.5) * PIXELS, up = Math.max(2, h.y) ** 2;
      for (let z = Math.max(0, Math.round(cz) - far); z < Math.min(PIXELS, cz + far); z++) for (let x = Math.max(0, Math.round(cx) - far); x < Math.min(PIXELS, cx + far); x++) {
        const d = ((x + 0.5 - cx) ** 2 + (z + 0.5 - cz) ** 2) * k * k;
        sum[z * PIXELS + x] += (up / (up + d)) ** 1.5 * Math.max(0, 1 - d / 676);
      }
    }
    for (let i = 0; i < sum.length; i++) this.pixels[i * 2 + 1] = 255 * Math.min(1, sum[i] / 2);
    this.map.needsUpdate = true;
  }

  get count() { return this.heads.length; }

  update(x: number, y: number, night: number) {
    // Lamps come on during dusk, before it is dark.
    this.power.value = Math.min(1, night * 1.6);
    if (!night) { for (const l of this.lights) l.intensity = 0; return; }
    const near = this.heads.map(h => ({ h, d: Math.hypot(h.x - x, h.z + y) })).filter(e => e.d < 34).sort((a, b) => a.d - b.d);
    this.lights.forEach((l, i) => {
      const e = near[i];
      // Dimmed to nothing before a lamp leaves the nearest few, so that no light jumps.
      const last = Math.min(34, near[NEAR_LAMPS]?.d ?? 34), fade = e ? Math.min(1, Math.max(0, (last - e.d) / 7)) : 0;
      if (e) l.position.copy(e.h).setY(e.h.y - 0.25);
      l.intensity = 9.5 * fade * this.power.value;
    });
  }

  dispose() { this.map.dispose(); this.owned.forEach(m => m.dispose()); }
}
