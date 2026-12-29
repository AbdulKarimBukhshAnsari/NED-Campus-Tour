/**
 * Close-up detail for the big surfaces: one stack of colour pictures and one of relief, with a layer per material.
 * The layers are painted by the code below. Photographs can replace them one by one with `useImages`, for example
 *   useImages('asphalt', { color, normal, roughness })
 * where each is a square, seamless picture. Nothing else has to change: walls and ground read the same two stacks.
 */
import { DataArrayTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping } from 'three/webgpu';

export const LAYERS = ['plaster', 'concrete', 'asphalt', 'paving', 'soil', 'turf', 'damage', 'slabs', 'leaves'] as const;
export type Layer = (typeof LAYERS)[number];
/** Metres that one repeat of each layer covers. */
export const METRES: Record<Layer, number> = { plaster: 2.2, concrete: 2.4, asphalt: 1.3, paving: 1.5, soil: 1.9, turf: 1.7, damage: 4, slabs: 8, leaves: 2.2 };

const N = 512, LAYER = N * N * 4;
/** rgb: colour relative to the paint of the surface, 128 is unchanged. */
const color = new Uint8Array(LAYER * LAYERS.length).fill(128);
/** r, g: slope to the right and downwards, 128 is flat. b: roughness. a: how open to light (0 is a deep gap). */
const relief = new Uint8Array(LAYER * LAYERS.length).fill(128);

function stack(data: Uint8Array<ArrayBuffer>) {
  const t = new DataArrayTexture(data, N, N, LAYERS.length);
  t.wrapS = t.wrapT = RepeatWrapping;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 8;
  t.needsUpdate = true;
  return t;
}
export const colorStack = stack(color);
export const reliefStack = stack(relief);

let seed = 91;
const random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const byte = (v: number) => Math.max(0, Math.min(255, Math.round(v)));

/** Seamless soft noise, about -1 to 1. */
function clouds(cells: number): Float32Array {
  const v = Float32Array.from({ length: cells * cells }, () => random() * 2 - 1), out = new Float32Array(N * N), s = (t: number) => t * t * (3 - 2 * t);
  for (let y = 0; y < N; y++) {
    const fy = (y / N) * cells, iy = fy | 0, ty = s(fy - iy), a = iy * cells, b = ((iy + 1) % cells) * cells;
    for (let x = 0; x < N; x++) {
      const fx = (x / N) * cells, ix = fx | 0, tx = s(fx - ix), jx = (ix + 1) % cells;
      out[y * N + x] = (v[a + ix] * (1 - tx) + v[a + jx] * tx) * (1 - ty) + (v[b + ix] * (1 - tx) + v[b + jx] * tx) * ty;
    }
  }
  return out;
}

/** Seamless pebbles: for each pixel the height of the nearest stone (1 in the middle, 0 between stones) and its number. */
function stones(cells: number, fill: number) {
  const px = Float32Array.from({ length: cells * cells }, random), py = Float32Array.from({ length: cells * cells }, random), size = Float32Array.from({ length: cells * cells }, () => 0.35 + random() * 0.65);
  const height = new Float32Array(N * N), id = new Uint16Array(N * N);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const fx = (x / N) * cells, fy = (y / N) * cells, ix = fx | 0, iy = fy | 0;
    let best = 9, at = 0;
    for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) {
      const c = ((iy + j + cells) % cells) * cells + ((ix + i + cells) % cells), dx = ix + i + 0.15 + px[c] * 0.7 - fx, dy = iy + j + 0.15 + py[c] * 0.7 - fy, d = (dx * dx + dy * dy) / (size[c] * size[c]);
      if (d < best) { best = d; at = c; }
    }
    const h = 1 - best / (fill * fill);
    height[y * N + x] = h > 0 ? Math.sqrt(h) : 0;
    id[y * N + x] = at;
  }
  return { height, id, tone: Float32Array.from({ length: cells * cells }, () => random() * 2 - 1) };
}

/** Seamless cracks: the borders between random cells, bent by two layers of noise. `bend` is in pixels. */
function cracks(cells: number, width: number, wide: Float32Array, fine: Float32Array, bend: number) {
  const px = Float32Array.from({ length: cells * cells }, random), py = Float32Array.from({ length: cells * cells }, random), out = new Float32Array(N * N);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const o = y * N + x, q = ((y + 171) % N) * N + ((x + 93) % N);
    const fx = ((x + wide[o] * bend + fine[o] * bend * 0.3 + N) / N) * cells, fy = ((y + wide[q] * bend + fine[q] * bend * 0.3 + N) / N) * cells, ix = Math.floor(fx), iy = Math.floor(fy);
    let one = 9, two = 9;
    for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) {
      const c = ((iy + j + cells) % cells) * cells + ((ix + i + cells) % cells), d = Math.hypot(ix + i + px[c] - fx, iy + j + py[c] - fy);
      if (d < one) { two = one; one = d; } else if (d < two) two = d;
    }
    out[o] = Math.max(0, 1 - (two - one) / (width * (1.2 + fine[o])));
  }
  return out;
}

/** Seamless straight-sided pieces: distance to the nearest edge, in cells, and the number of the piece. */
function slabs(cells: number) {
  const px = Float32Array.from({ length: cells * cells }, () => 0.14 + random() * 0.72), py = Float32Array.from({ length: cells * cells }, () => 0.14 + random() * 0.72), edge = new Float32Array(N * N), id = new Uint16Array(N * N);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const fx = (x / N) * cells, fy = (y / N) * cells, ix = fx | 0, iy = fy | 0, near: [number, number][] = [];
    let one = 9, ax = 0, ay = 0;
    for (let j = -2; j < 3; j++) for (let i = -2; i < 3; i++) {
      const c = ((iy + j + cells) % cells) * cells + ((ix + i + cells) % cells), dx = ix + i + px[c] - fx, dy = iy + j + py[c] - fy, d = Math.hypot(dx, dy);
      near.push([dx, dy]);
      if (d < one) { one = d; ax = dx; ay = dy; id[y * N + x] = c; }
    }
    let least = 9;
    for (const [dx, dy] of near) { const l = Math.hypot(dx - ax, dy - ay); if (l > 1e-4) least = Math.min(least, (((ax + dx) / 2) * (dx - ax) + ((ay + dy) / 2) * (dy - ay)) / l); }
    edge[y * N + x] = least;
  }
  return { edge, id, tone: Float32Array.from({ length: cells * cells }, () => random() * 2 - 1) };
}

/** Thin curved lines, such as blades of dead grass or cracks, drawn over both the colour and the height. */
function strokes(count: number, length: number, draw: (pixel: number, tone: number, along: number) => void) {
  for (let i = 0; i < count; i++) {
    let x = random() * N, y = random() * N, a = random() * 6.283;
    const steps = length * (0.4 + random() * 0.6), tone = random(), bend = (random() - 0.5) * 0.06;
    for (let s = 0; s < steps; s++) {
      x += Math.cos(a); y += Math.sin(a); a += bend + (random() - 0.5) * 0.04;
      draw((((y | 0) + N) % N) * N + (((x | 0) + N) % N), tone, s / steps);
    }
  }
}

function paint(layer: Layer, bump: number, at: (i: number) => { h: number; c: [number, number, number]; r: number }) {
  const o = LAYERS.indexOf(layer) * LAYER, h = new Float32Array(N * N), sum = [0, 0, 0], c = new Float32Array(N * N * 3), rough = new Float32Array(N * N);
  let top = -9, mean = 0;
  for (let i = 0; i < N * N; i++) {
    const v = at(i);
    h[i] = v.h; rough[i] = v.r; mean += v.h / (N * N); top = Math.max(top, v.h);
    for (let k = 0; k < 3; k++) { c[i * 3 + k] = v.c[k]; sum[k] += v.c[k] / (N * N); }
  }
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const i = y * N + x, dx = h[y * N + ((x + 1) % N)] - h[y * N + ((x + N - 1) % N)], dy = h[((y + 1) % N) * N + x] - h[((y + N - 1) % N) * N + x], p = o + i * 4;
    // Average colour stays the colour of the paint.
    for (let k = 0; k < 3; k++) color[p + k] = byte((c[i * 3 + k] / sum[k]) * 128);
    relief[p] = byte(128 - dx * bump * 127);
    relief[p + 1] = byte(128 - dy * bump * 127);
    relief[p + 2] = byte(rough[i] * 255);
    relief[p + 3] = byte(255 * Math.min(1, 0.86 + (h[i] - mean) * 0.7));
  }
}

function paintAll() {
  const c3 = clouds(3), c7 = clouds(7), c16 = clouds(16), c40 = clouds(40), c110 = clouds(110), c256 = clouds(256);
  const grey = (v: number): [number, number, number] => [v, v, v];

  // Sand and cement plaster, floated by hand and painted several times.
  const crack = new Float32Array(N * N);
  strokes(7, 150, i => { crack[i] = 1; });
  paint('plaster', 1.5, i => {
    const sand = c256[i] * 0.09 + c110[i] * 0.08, float = c16[i] * 0.13 + c40[i] * 0.09, chip = c40[i] + c110[i] * 0.6 > 1.12 ? 1 : 0;
    return { h: sand + float - crack[i] * 0.18 - chip * 0.25, c: grey(1 + c7[i] * 0.05 + c40[i] * 0.03 + sand * 0.35 - crack[i] * 0.2 - chip * 0.16), r: 0.9 + c16[i] * 0.05 };
  });

  // Concrete, with holes left by air bubbles.
  const holes = stones(74, 0.3);
  paint('concrete', 1.3, i => {
    const hole = holes.tone[holes.id[i]] > 0.72 ? holes.height[i] : 0, sand = c256[i] * 0.1 + c110[i] * 0.07;
    return { h: sand + c16[i] * 0.08 - hole * 0.35, c: grey(1 + c3[i] * 0.07 + c7[i] * 0.08 + c40[i] * 0.05 + sand * 0.5 - hole * 0.22), r: 0.86 + c7[i] * 0.08 };
  });

  // Old asphalt: the bitumen between the stones has worn away.
  const grit = stones(118, 0.62), chips = stones(61, 0.5);
  paint('asphalt', 0.95, i => {
    const big = chips.tone[chips.id[i]] > 0.1 ? chips.height[i] : 0, h = Math.max(grit.height[i] * 0.5, big * 0.75), t = big > 0.2 ? chips.tone[chips.id[i]] : grit.tone[grit.id[i]];
    const v = 0.62 + h * 0.5 + (h > 0.1 ? t * 0.2 : 0) + c7[i] * 0.06;
    return { h, c: [v * (1 + t * 0.03), v, v * (1 - t * 0.03)], r: 0.93 - h * 0.13 };
  });

  // Pressed concrete pavers.
  const fleck = stones(170, 0.5);
  paint('paving', 1.0, i => {
    const f = fleck.height[i], t = fleck.tone[fleck.id[i]];
    return { h: f * 0.22 + c110[i] * 0.12 + c40[i] * 0.08, c: grey(1 + t * f * 0.16 + c16[i] * 0.05 + c7[i] * 0.05), r: 0.9 + c16[i] * 0.05 };
  });

  // Dry, dusty ground with small stones and bits of straw.
  const pebbles = stones(52, 0.4), crumbs = stones(120, 0.55), straw = new Float32Array(N * N);
  strokes(150, 16, (i, tone) => { straw[i] = 0.35 + tone * 0.5; });
  paint('soil', 1.25, i => {
    const stone = pebbles.tone[pebbles.id[i]] > 0.62 ? pebbles.height[i] : 0, crumb = crumbs.height[i] * (crumbs.tone[crumbs.id[i]] > -0.2 ? 0.28 : 0.1), t = pebbles.tone[pebbles.id[i]] - 0.8, s = straw[i];
    const v = 0.93 + c7[i] * 0.09 + c16[i] * 0.07 + c40[i] * 0.05 + crumb * 0.35 + c256[i] * 0.05 + stone * t * 0.9;
    return { h: stone * 0.85 + crumb + c40[i] * 0.1 + s * 0.2, c: [v + s * 0.16 - stone * 0.05, v + s * 0.13, v * (1 - s * 0.05) + stone * 0.08], r: 0.96 };
  });

  // Short trampled grass seen from above: a little straw among green blades, over dark gaps.
  const blade = new Float32Array(N * N), kind = new Float32Array(N * N);
  for (let pass = 0; pass < 3; pass++) strokes(4200, 26, (i, tone, along) => { blade[i] = 0.25 + pass * 0.25 + (1 - along) * 0.2; kind[i] = tone; });
  paint('turf', 0.6, i => {
    const b = blade[i], k = kind[i], dry = k > 0.86 ? 1 : 0, v = (0.35 + b * 0.75) * (0.82 + (k * 7 % 1) * 0.36) * (1 + c16[i] * 0.12);
    return { h: b, c: b ? [v * (dry ? 1.14 : 0.94), v * (dry ? 1.04 : 1.02), v * (dry ? 0.8 : 0.8)] : [0.36, 0.42, 0.26], r: 0.95 };
  });

  // Big pale slabs with crooked edges, set in a bed of small pebbles.
  const slab = slabs(4), pebble = stones(150, 0.62);
  paint('slabs', 1.0, i => {
    const joint = slab.edge[i] < 0.035 + c40[i] * 0.006, p = pebble.height[i], t = pebble.tone[pebble.id[i]], tone = slab.tone[slab.id[i]];
    if (joint) return { h: p * 0.5 - 0.35, c: [0.5 + p * 0.3 + t * 0.14, 0.47 + p * 0.29 + t * 0.12, 0.42 + p * 0.27 + t * 0.09], r: 0.88 };
    const v = 1 + tone * 0.09 + c7[i] * 0.05 + c16[i] * 0.04 + c110[i] * 0.03 + c256[i] * 0.025;
    return { h: c110[i] * 0.06 + c256[i] * 0.05, c: [v * (1 + tone * 0.015), v, v * (1 - tone * 0.02)], r: 0.78 + c16[i] * 0.07 };
  });

  // The skin of a clipped bush: overlapping small leaves, each folded along its middle, with dark gaps between them.
  const cells = 36, spot = Float32Array.from({ length: cells * cells * 4 }, random);
  paint('leaves', 1.5, i => {
    const x = ((i % N) / N) * cells, y = (((i / N) | 0) / N) * cells, ix = x | 0, iy = y | 0;
    let rank = 0, h = 0, v = 0.3, warm = 0;
    for (let j = -1; j < 2; j++) for (let k = -1; k < 2; k++) {
      const o = (((iy + j + cells) % cells) * cells + ((ix + k + cells) % cells)) * 4, a = spot[o] * 6.283, s = Math.sin(a), c = Math.cos(a);
      const dx = x - ix - k - 0.2 - spot[o + 1] * 0.6, dy = y - iy - j - 0.2 - spot[o + 2] * 0.6, wide = (dx * c + dy * s) / 0.42, long = (dy * c - dx * s) / 0.88, order = 0.1 + spot[o + 3];
      if (order <= rank || wide * wide + long * long > 1) continue;
      rank = order;
      h = order * 0.45 + Math.abs(wide) * 0.16 + long * (spot[o + 1] - 0.5) * 0.4;
      v = 0.5 + order * 0.6 + (spot[o + 2] - 0.5) * 0.24 - (Math.abs(wide) < 0.09 ? 0.1 : 0);
      warm = spot[o] - 0.5;
    }
    return { h, c: [v * (1 + warm * 0.24), v, v * (1 - warm * 0.2)], r: 0.72 };
  });

  // Damage is not a picture but three masks. r: a fine net of cracks. g: a few long cracks. b: flakes, to compare with a limit.
  const o = LAYERS.indexOf('damage') * LAYER, net = cracks(15, 0.05, c16, c40, 9), long = cracks(3, 0.012, c7, c40, 26);
  for (let i = 0; i < N * N; i++) color.set([byte(net[i] * 255), byte(long[i] * 255), byte(128 + (c7[i] * 0.45 + c16[i] * 0.5 + c40[i] * 0.42 + c110[i] * 0.3) * 105), 255], o + i * 4);
  colorStack.needsUpdate = reliefStack.needsUpdate = true;
}
paintAll();

type Picture = CanvasImageSource;
/** Replaces the painted detail of one material with photographs. Leave out what you do not have. */
export function useImages(layer: Layer, images: { color?: Picture; normal?: Picture; roughness?: Picture }) {
  const canvas = document.createElement('canvas'), o = LAYERS.indexOf(layer) * LAYER;
  canvas.width = canvas.height = N;
  const g = canvas.getContext('2d', { willReadFrequently: true })!;
  const read = (p: Picture) => { g.drawImage(p, 0, 0, N, N); return g.getImageData(0, 0, N, N).data; };
  if (images.color) {
    const d = read(images.color), mean = [0, 0, 0], linear = (v: number) => (v / 255) ** 2.2;
    for (let i = 0; i < LAYER; i++) if (i % 4 < 3) mean[i % 4] += linear(d[i]) / (N * N);
    for (let i = 0; i < LAYER; i++) if (i % 4 < 3) color[o + i] = byte((linear(d[i]) / mean[i % 4]) * 128);
    colorStack.needsUpdate = true;
  }
  if (images.normal) { const d = read(images.normal); for (let i = 0; i < LAYER; i += 4) { relief[o + i] = d[i]; relief[o + i + 1] = 255 - d[i + 1]; relief[o + i + 3] = 230; } reliefStack.needsUpdate = true; }
  if (images.roughness) { const d = read(images.roughness); for (let i = 0; i < LAYER; i += 4) relief[o + i + 2] = d[i]; reliefStack.needsUpdate = true; }
}
