/**
 * Leaves. Blender exports flat cards; here each card is cut into a cluster of real leaf outlines, painted once when the
 * app starts. The outlines come from blender/environment/leaf-cards.json, so there are no image files.
 */
import { DataTexture, DoubleSide, LinearFilter, LinearMipmapLinearFilter, MeshStandardNodeMaterial, type Node, NoColorSpace } from 'three/webgpu';
import { attribute, float, floor, normalViewGeometry, select, texture, uv, vec2, vec3 } from 'three/tsl';
import outlines from '../../../blender/environment/leaf-cards.json';

/** Order of the tiles, as in blender/environment/cards.py. The last one is solid: trunks, branches and hedge bodies. */
const TILES = ['compound', 'hanging', 'feather', 'oval', 'bracts', 'rosette', 'frond'] as const, COUNT = 8, SIZE = 512;
type Leaf = [u: number, v: number, angle: number, length: number, width: number, bend: number, shade: number];

function paintAtlas() {
  const canvas = document.createElement('canvas');
  canvas.width = SIZE * COUNT;
  canvas.height = SIZE;
  const c = canvas.getContext('2d', { willReadFrequently: true })!;
  const grey = (x: number) => { const g = Math.round(255 * Math.min(1, x)); return `rgb(${g},${g},${g})`; };
  TILES.forEach((name, k) => {
    c.save();
    c.beginPath();
    // A margin keeps small copies of the picture from mixing neighbouring tiles.
    c.rect(k * SIZE + 4, 0, SIZE - 8, SIZE);
    c.clip();
    for (const [u, v, angle, length, width, bend, shade] of (outlines as unknown as Record<string, Leaf[]>)[name]) {
      const a = (angle * Math.PI) / 180, n = 14;
      const at = (t: number, side: number): [number, number] => {
        const x = bend * length * t * t + side, y = t * length;
        return [(k + u + Math.sin(a) * y + Math.cos(a) * x) * SIZE, (v + Math.cos(a) * y - Math.sin(a) * x) * SIZE];
      };
      const half = (t: number) => (width / 2) * (width > 0.0125 ? Math.sin(Math.PI * t ** 0.8) : 1);
      const fill = (from: number, to: number, colour: string) => {
        c.beginPath();
        for (let i = 0; i <= n; i++) c.lineTo(...at(i / n, from * half(i / n)));
        for (let i = n; i >= 0; i--) c.lineTo(...at(i / n, to * half(i / n)));
        c.fillStyle = colour;
        c.fill();
      };
      fill(-1, 1, grey(shade));
      fill(0, 1, grey(shade * 0.9));
      fill(-0.12, 0.12, grey(shade * 1.16));
    }
    c.restore();
  });
  const from = c.getImageData(0, 0, canvas.width, SIZE).data, data = new Uint8Array(from.length);
  for (let i = 0; i < from.length; i += 4) {
    // Empty places get a middle grey, otherwise leaves would have dark rims far away.
    const shade = from[i + 3] > 8 ? from[i] : 190;
    data.set([shade, shade, shade, from[i + 3]], i);
  }
  const t = new DataTexture(data, canvas.width, SIZE);
  t.colorSpace = NoColorSpace;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}

let shared: MeshStandardNodeMaterial | null = null;
/** One material for every plant. It stays alive as long as the page does. */
export function leafMaterial() {
  if (shared) return shared;
  const m = new MeshStandardNodeMaterial({ side: DoubleSide, vertexColors: true, roughness: 0.85, metalness: 0 });
  const tile = floor(attribute<'vec2'>('uv1', 'vec2').x.mul(COUNT)), solid = tile.greaterThan(6.5);
  const drawn = texture(paintAtlas(), vec2(tile.add(uv().x.clamp(0.01, 0.99)).div(COUNT), uv().y) as unknown as Node<'vec2'>);
  // Below one half, so that thin leaves do not vanish in the distance.
  m.maskNode = solid.or(drawn.a.greaterThan(0.38)) as unknown as typeof m.maskNode;
  m.colorNode = vec3(select(solid, float(1), drawn.r.mul(1.25))) as unknown as typeof m.colorNode;
  // The normals point out of the crown on both sides of a card, which shades the tree as one soft shape.
  m.normalNode = normalViewGeometry as unknown as typeof m.normalNode;
  m.name = 'leaf-card';
  return (shared = m);
}
