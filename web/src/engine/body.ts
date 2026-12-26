/**
 * Human bodies and clothes. Each piece is described as a blend of soft volumes and turned into a smooth mesh when the
 * app starts, so there are no model files. People stand 1.75 m tall and face -Z, with the arms held a little out.
 * Every vertex knows which limb it follows and how far it is past each joint, so joints bend without gaps.
 */
import { BufferAttribute, BufferGeometry } from 'three/webgpu';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

type V = readonly [number, number, number];
/** Distance to a surface, negative inside. */
type Solid = (x: number, y: number, z: number) => number;

export const LIMB = { body: 0, legL: 1, legR: 2, armL: 3, armR: 4, skirt: 5, tail: 6 };
export const SLOT = { skin: 0, top: 1, bottom: 2, hair: 3, scarf: 4, shoes: 5, bag: 6 };
/** What someone wears. A piece with one of these is only drawn for people who have it. */
export const WEARS = { kameez: 1, shalwar: 2, trousers: 4, short: 8, long: 16, dupatta: 32, hijab: 64, bag: 128, beard: 256, shirt: 512, sleeves: 1024 };
/** Heights of the joints, and how far the arms are held out while modelling. */
export const JOINT = { hip: 0.93, knee: 0.5, ankle: 0.085, shoulder: 1.425, shoulderX: 0.178, elbow: 0.29, spread: 0.33 };

const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const ramp = (a: number, b: number, v: number) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
/** Joins two volumes with a soft seam of about `k` metres. */
const join = (a: number, b: number, k: number) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * 0.25; };
const cut = (a: number, b: number, k: number) => -join(-a, b, k);
const ball = (c: V, r: V): Solid => (x, y, z) => {
  const a = (x - c[0]) / r[0], b = (y - c[1]) / r[1], d = (z - c[2]) / r[2], k = Math.sqrt(a * a + b * b + d * d);
  const g = Math.sqrt((a / r[0]) ** 2 + (b / r[1]) ** 2 + (d / r[2]) ** 2);
  return g < 1e-6 ? -Math.min(...r) : (k * (k - 1)) / g;
};
/** A round bar whose thickness changes from `ra` to `rb`. `flat` squeezes it from front to back. */
const bar = (a: V, b: V, ra: number, rb: number, flat = 1): Solid => {
  const dx = b[0] - a[0], dy = b[1] - a[1], dz = (b[2] - a[2]) / flat, l = dx * dx + dy * dy + dz * dz;
  return (x, y, z) => {
    const px = x - a[0], py = y - a[1], pz = (z - a[2]) / flat, t = clamp((px * dx + py * dy + pz * dz) / l);
    return (Math.hypot(px - dx * t, py - dy * t, pz - dz * t) - (ra + (rb - ra) * t)) * (flat < 1 ? 0.5 + flat / 2 : 1);
  };
};
const blend = (k: number, ...s: Solid[]): Solid => (x, y, z) => { let d = s[0](x, y, z); for (let i = 1; i < s.length; i++) d = join(d, s[i](x, y, z), k); return d; };
/** Left and right at once. */
const both = (s: Solid): Solid => (x, y, z) => s(Math.abs(x), y, z);

const { shoulder: SY, shoulderX: SX, spread } = JOINT;
const sin = Math.sin(spread), cos = Math.cos(spread);
/** A point on the right arm, `t` metres from the shoulder and `out` to the outside. */
const arm = (t: number, out = 0, z = 0): V => [SX + sin * t + cos * out, SY - cos * t + sin * out, z];

// ---- Pieces ----------------------------------------------------------------------------------------------------------

const neck = bar([0, 1.42, 0.022], [0, 1.57, 0.004], 0.058, 0.052);
const face = blend(0.03,
  ball([0, 1.652, 0.012], [0.074, 0.098, 0.094]), ball([0, 1.6, -0.022], [0.06, 0.075, 0.066]), ball([0, 1.552, -0.05], [0.03, 0.022, 0.03]), both(ball([0.034, 1.618, -0.045], [0.03, 0.026, 0.032])),
);
const nose = blend(0.012, bar([0, 1.648, -0.083], [0, 1.612, -0.1], 0.0075, 0.011), both(ball([0.0105, 1.608, -0.09], [0.0085, 0.007, 0.01])));
const brow = both(bar([0.012, 1.661, -0.079], [0.05, 1.659, -0.062], 0.01, 0.009)), socket = both(ball([0.031, 1.643, -0.098], [0.018, 0.012, 0.017]));
const lips = blend(0.004, bar([-0.017, 1.583, -0.078], [0.017, 1.583, -0.078], 0.006, 0.006), bar([-0.013, 1.575, -0.077], [0.013, 1.575, -0.077], 0.007, 0.007));
const ear = both(ball([0.076, 1.625, 0.016], [0.011, 0.03, 0.018]));
const head: Solid = (x, y, z) => {
  let d = join(face(x, y, z), neck(x, y, z), 0.035);
  d = join(d, brow(x, y, z), 0.014);
  d = cut(d, socket(x, y, z), 0.014);
  d = join(d, nose(x, y, z), 0.016);
  d = join(d, lips(x, y, z), 0.01);
  return join(d, ear(x, y, z), 0.012);
};
const forearm = both(blend(0.03, bar(arm(0.12), arm(0.29), 0.042, 0.037), bar(arm(0.29), arm(0.36, 0, -0.004), 0.038, 0.037), bar(arm(0.36, 0, -0.004), arm(0.53, 0, -0.012), 0.036, 0.0245)));
const palm = both(blend(0.018,
  ball(arm(0.595, 0, -0.016), [0.02, 0.046, 0.034]), bar(arm(0.62, -0.004, -0.042), arm(0.705, -0.014, -0.04), 0.0095, 0.007), bar(arm(0.63, -0.003, -0.022), arm(0.722, -0.016, -0.02), 0.0098, 0.0072),
  bar(arm(0.63, -0.003, -0.003), arm(0.712, -0.016, -0.002), 0.0095, 0.007), bar(arm(0.62, -0.003, 0.014), arm(0.685, -0.014, 0.014), 0.0085, 0.0062), bar(arm(0.565, -0.006, -0.045), arm(0.635, -0.016, -0.064), 0.0115, 0.0085)));
const wrist = both(bar(arm(0.45, 0, -0.008), arm(0.53, 0, -0.012), 0.027, 0.0245)), hands = blend(0.02, wrist, palm);

const trunk = blend(0.09,
  ball([0, 1.3, 0.004], [0.158, 0.17, 0.106]), ball([0, 1.12, 0], [0.14, 0.17, 0.096]), ball([0, 0.965, 0.006], [0.158, 0.12, 0.108]),
  bar([-0.13, 1.415, 0.012], [0.13, 1.415, 0.012], 0.058, 0.058), bar([0, 1.4, 0.02], [0, 1.47, 0.018], 0.085, 0.06),
);
/** Creases that run across a limb and die out along it. */
const crease = (x: number, y: number, z: number, turns: number) => Math.sin(y * turns + Math.sin(x * 23 + 1.3) * 1.6 + Math.sin(z * 19) * 1.4) * Math.sin(y * turns * 0.37 + x * 17 + z * 11);
const sleeve = (end: number, loose: number) => both(blend(0.05, bar(arm(0), arm(0.14), 0.055 + loose, 0.053 + loose), bar(arm(0.14), arm(end), 0.053 + loose, (end > 0.4 ? 0.034 : 0.05) + loose)));
const collar = bar([0, 1.468, 0.016], [0, 1.492, 0.008], 0.066, 0.061);
const shirt = (end: number): Solid => {
  const arms = sleeve(end, 0.004), hem = bar([0, 1.2, 0.002], [0, 0.93, 0.006], 0.158, 0.168, 0.7);
  return (x, y, z) => {
    let d = join(trunk(x, y, z) - 0.013, hem(x, y, z), 0.05);
    d = join(d, arms(x, y, z), 0.045);
    d += crease(x, y, z, 52) * 0.0035 * (1 - ramp(1.2, 1.36, y)) + crease(x, y, z, 74) * 0.003 * ramp(0.2, 0.26, Math.abs(x));
    d = join(d, collar(x, y, z), 0.008);
    // Open at the neck and cut straight at the bottom.
    d = cut(d, ball([0, 1.52, -0.01], [0.054, 0.055, 0.056])(x, y, z), 0.008);
    return cut(d, y - 0.9, 0.01);
  };
};
const leg = (loose: number, shin: number) => both(blend(0.05,
  bar([0.086, 0.9, 0.006], [0.09, 0.52, -0.004], 0.083 + loose, 0.06 + loose), bar([0.09, 0.52, -0.002], [0.092, 0.36, 0.014], 0.059 + loose, 0.056 + loose * 1.2), bar([0.092, 0.36, 0.014], [0.094, 0.1, 0.012], 0.056 + loose * 1.2, shin)));
const pelvis = blend(0.06, ball([0, 0.965, 0.006], [0.16, 0.1, 0.11]), both(ball([0.075, 0.9, 0.03], [0.085, 0.09, 0.085])));
const legs = (loose: number, shin: number, folds: number): Solid => {
  const l = leg(loose, shin);
  return (x, y, z) => {
    const d = join(l(x, y, z), pelvis(x, y, z) - loose * 0.6, 0.05);
    // Most creases sit behind the knee and above the shoe.
    const where = Math.exp(-(((y - 0.5) / 0.07) ** 2)) + Math.exp(-(((y - 0.15) / 0.07) ** 2)) * 1.4 + 0.25;
    return cut(d + crease(x, y, z, 80) * folds * where, y - 0.075, 0.008);
  };
};
const shoes = both((x, y, z) => {
  const d = join(ball([0.094, 0.05, 0.03], [0.04, 0.05, 0.055])(x, y, z), join(ball([0.097, 0.04, -0.075], [0.046, 0.044, 0.095])(x, y, z), bar([0.094, 0.09, 0.02], [0.095, 0.05, -0.03], 0.045, 0.045)(x, y, z), 0.04), 0.03);
  return cut(d, y - 0.003, 0.012);
});
const tunic: Solid = (() => {
  const arms = sleeve(0.52, 0.009), skirt = bar([0, 1.14, 0.002], [0, 0.56, 0.006], 0.15, 0.225, 0.74);
  return (x, y, z) => {
    let d = join(trunk(x, y, z) - 0.013, arms(x, y, z), 0.045);
    // The cloth hangs in soft vertical folds that open towards the hem.
    const a = Math.atan2(x, z), low = ramp(1.1, 0.6, y);
    d = join(d, skirt(x, y, z) + (Math.sin(a * 9 + 1) * 0.006 + Math.sin(a * 5) * 0.007) * low, 0.06);
    d += crease(x, y, z, 60) * 0.003 * ramp(0.2, 0.26, Math.abs(x));
    d = join(d, bar([0, 1.466, 0.016], [0, 1.488, 0.008], 0.064, 0.06)(x, y, z), 0.006);
    d = cut(d, ball([0, 1.515, -0.01], [0.053, 0.05, 0.055])(x, y, z), 0.008);
    return cut(d, y - 0.52, 0.01);
  };
})();

const skull = ball([0, 1.657, 0.013], [0.082, 0.107, 0.103]);
const strands = (x: number, y: number, z: number) => Math.sin(Math.atan2(x, y - 1.62) * 34 + z * 60) * 0.0014 + Math.sin(x * 160 + z * 90) * 0.001;
const shortHair: Solid = (x, y, z) => {
  const top = ball([0, 1.692, -0.004], [0.077, 0.083, 0.098]);
  let d = join(skull(x, y, z) - 0.004, top(x, y, z), 0.03) + strands(x, y, z);
  // Hairline: high on the forehead, down in front of the ears, low at the neck.
  // `cut` removes what lies inside the second volume, which is negative there.
  const front = (y - 1.712) * 0.8 + (z + 0.052) * 1.15, low = y - 1.6 - clamp((0.05 - z) * 0.6, -0.03, 0.05);
  d = cut(d, front, 0.006);
  return cut(d, low, 0.008);
};
const longHair: Solid = (x, y, z) => {
  const cap = skull(x, y, z) - 0.007, tied = join(ball([0, 1.6, 0.125], [0.036, 0.045, 0.035])(x, y, z), bar([0, 1.58, 0.135], [0.01, 1.32, 0.125], 0.03, 0.014)(x, y, z), 0.04);
  const front = (y - 1.708) * 0.8 + (z + 0.05) * 1.1;
  return join(cut(cut(cap, front, 0.006), y - 1.575, 0.01), tied, 0.03) + strands(x, y, z);
};
const hijab: Solid = (x, y, z) => {
  const around = join(skull(x, y, z) - 0.013, ball([0, 1.575, -0.012], [0.078, 0.075, 0.084])(x, y, z), 0.03);
  const drape = bar([0, 1.53, 0.008], [0, 1.4, 0.004], 0.082, 0.165, 0.72), chest = ball([0, 1.36, -0.07], [0.125, 0.1, 0.062]);
  let d = join(around, join(drape(x, y, z), chest(x, y, z), 0.05), 0.045);
  d += Math.sin(y * 85 + Math.abs(x) * 38 - z * 30) * 0.0028 * ramp(1.62, 1.5, y);
  d = cut(d, ball([0, 1.628, -0.105], [0.051, 0.07, 0.07])(x, y, z), 0.01);
  return cut(d, y - 1.33 - Math.abs(x) * 0.25, 0.012);
};
const dupatta: Solid = (x, y, z) => {
  const wrap = (r: number) => trunk(x, y, z) - r;
  // A long scarf round the neck: a loose bow in front, both ends over the back.
  const a = Math.abs(x), front = Math.hypot((a - 0.095) * 0.9, (y - 1.36) * 0.42) - 0.05, band = join(Math.max(wrap(0.034), front, z - 0.05), bar([0, 1.4, -0.105], [0.09, 1.45, -0.06], 0.03, 0.03)(a, y, z), 0.04);
  const back = Math.max(wrap(0.03), Math.abs(a - 0.1) - 0.052 + (y - 1.4) * 0.02, 0.02 - z, (x > 0 ? 0.86 : 0.93) - y, y - 1.47);
  return join(band, back, 0.02) + Math.sin(x * 130 + y * 9) * 0.0022;
};
const bag: Solid = (x, y, z) => {
  const box = (c: V, s: V, r: number) => { const q = [Math.abs(x - c[0]) - s[0] + r, Math.abs(y - c[1]) - s[1] + r, Math.abs(z - c[2]) - s[2] + r]; return Math.hypot(Math.max(q[0], 0), Math.max(q[1], 0), Math.max(q[2], 0)) + Math.min(Math.max(...q), 0) - r; };
  const main = box([0, 1.2, 0.185], [0.138, 0.215, 0.07], 0.06), pocket = box([0, 1.12, 0.262], [0.108, 0.105, 0.028], 0.026);
  const a = Math.abs(x), strap = Math.max(Math.abs(trunk(x, y, z) - 0.024) - 0.012, Math.abs(a - 0.108 - (1.4 - y) * 0.06) - 0.024, 1.12 - y);
  return Math.min(join(main, pocket, 0.012), strap) + Math.sin(y * 48 + x * 7) * 0.0012;
};

// ---- Turning volumes into meshes -------------------------------------------------------------------------------------

/** Surface nets: one vertex per cell that the surface crosses, moved onto the surface; one quad per crossed edge. */
function mesh(solid: Solid, low: V, high: V, step: number, wear: { limb: 'body' | 'limbs' | 'skirt' | 'tail'; slot: number; show: number }): BufferGeometry {
  const n = [0, 1, 2].map(i => Math.ceil((high[i] - low[i]) / step) + 3), [nx, ny, nz] = n, o = low.map(v => v - step * 1.01);
  const field = new Float32Array(nx * ny * nz), id = new Int32Array(nx * ny * nz).fill(-1), at = (i: number, j: number, k: number) => (k * ny + j) * nx + i;
  // Look at blocks of 4 x 4 x 4 first, and only fill in those that the surface may pass through.
  for (let k = 0; k < nz; k += 4) for (let j = 0; j < ny; j += 4) for (let i = 0; i < nx; i += 4) {
    const middle = solid(o[0] + (i + 1.5) * step, o[1] + (j + 1.5) * step, o[2] + (k + 1.5) * step), empty = Math.abs(middle) > step * 5.5 + 0.012;
    for (let c = k; c < Math.min(nz, k + 4); c++) for (let b = j; b < Math.min(ny, j + 4); b++) for (let a = i; a < Math.min(nx, i + 4); a++) field[at(a, b, c)] = empty ? middle : solid(o[0] + a * step, o[1] + b * step, o[2] + c * step);
  }
  const corner = [0, 1, 2, 3, 4, 5, 6, 7].map(c => at(c & 1, (c >> 1) & 1, c >> 2)), v = new Float32Array(8);
  const position: number[] = [], normal: number[] = [], bend: number[] = [], index: number[] = [], g = [0, 0, 0], e = 0.0025;
  const slope = (x: number, y: number, z: number) => {
    g[0] = solid(x + e, y, z) - solid(x - e, y, z); g[1] = solid(x, y + e, z) - solid(x, y - e, z); g[2] = solid(x, y, z + e) - solid(x, y, z - e);
    const l = Math.hypot(g[0], g[1], g[2]) || 1;
    g[0] /= l; g[1] /= l; g[2] /= l;
  };
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    let count = 0, x = 0, y = 0, z = 0;
    const first = at(i, j, k);
    let outside = 0;
    for (let c = 0; c < 8; c++) if ((v[c] = field[first + corner[c]]) > 0) outside++;
    if (outside === 0 || outside === 8) continue;
    for (let c = 0; c < 8; c++) for (const b of [1, 2, 4]) {
      if (c & b || v[c] > 0 === v[c | b] > 0) continue;
      const t = v[c] / (v[c] - v[c | b]);
      x += (c & 1) + (b === 1 ? t : 0); y += ((c >> 1) & 1) + (b === 2 ? t : 0); z += (c >> 2) + (b === 4 ? t : 0);
      count++;
    }
    x = o[0] + (i + x / count) * step; y = o[1] + (j + y / count) * step; z = o[2] + (k + z / count) * step;
    for (let pass = 0; pass < 2; pass++) { slope(x, y, z); const d = clamp(solid(x, y, z), -step * 0.4, step * 0.4); x -= g[0] * d; y -= g[1] * d; z -= g[2] * d; }
    slope(x, y, z);
    id[at(i, j, k)] = position.length / 3;
    position.push(x, y, z);
    normal.push(g[0], g[1], g[2]);
    bend.push(...follow(x, y, wear.limb));
  }
  for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {
    const here = field[at(i, j, k)] > 0;
    if (here === field[at(i + 1, j, k)] > 0 && here === field[at(i, j + 1, k)] > 0 && here === field[at(i, j, k + 1)] > 0) continue;
    for (const axis of [0, 1, 2]) {
      const [a, b] = axis === 0 ? [[0, 1, 0], [0, 0, 1]] : axis === 1 ? [[0, 0, 1], [1, 0, 0]] : [[1, 0, 0], [0, 1, 0]];
      if (here === field[at(i + +(axis === 0), j + +(axis === 1), k + +(axis === 2))] > 0) continue;
      const q = [[0, 0], [1, 0], [1, 1], [0, 1]].map(([s, t]) => id[at(i - s * a[0] - t * b[0], j - s * a[1] - t * b[1], k - s * a[2] - t * b[2])]);
      if (q.some(v => v < 0)) continue;
      if (here) index.push(q[0], q[2], q[1], q[0], q[3], q[2]); else index.push(q[0], q[1], q[2], q[0], q[2], q[3]);
    }
  }
  const out = new BufferGeometry(), count = position.length / 3;
  out.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
  out.setAttribute('normal', new BufferAttribute(new Float32Array(normal), 3));
  out.setAttribute('limb', new BufferAttribute(new Float32Array(bend), 4));
  out.setAttribute('wear', new BufferAttribute(Float32Array.from({ length: count * 2 }, (_, i) => (i % 2 ? wear.show : wear.slot)), 2));
  out.setIndex(index);
  return out;
}

/** The limb a point belongs to, and how much it turns with the upper joint, the middle joint and the last joint (0 to 1). */
function follow(x: number, y: number, how: string): [number, number, number, number] {
  if (how === 'tail') return [LIMB.tail, ramp(1.44, 1.3, y), 0, 0];
  const side = x < 0 ? 0 : 1, a = Math.abs(x);
  if (how !== 'body' && a > 0.1 && y > 0.6) {
    const dx = a - SX, dy = y - SY, t = dx * sin - dy * cos, off = dx * cos + dy * sin, share = ramp(-0.05, 0.075, t) * ramp(-0.1, -0.045, off - Math.max(0, 0.02 - t));
    if (share > 0.001) return [side ? LIMB.armR : LIMB.armL, share, ramp(JOINT.elbow - 0.045, JOINT.elbow + 0.045, t), 0];
  }
  if (how === 'skirt') return y < 1 ? [LIMB.skirt, ramp(0.99, 0.78, y), 0, 0] : [LIMB.body, 0, 0, 0];
  if (how === 'limbs' && y < 1.0) {
    const middle = Math.max(ramp(0, 0.07, a), ramp(0.87, 0.8, y));
    return [side ? LIMB.legR : LIMB.legL, ramp(1.0, 0.86, y) * middle, ramp(JOINT.knee + 0.05, JOINT.knee - 0.05, y), ramp(0.12, 0.075, y)];
  }
  return [LIMB.body, 0, 0, 0];
}

type Piece = 'skin' | 'shoes' | keyof typeof WEARS;
const PIECES: Partial<Record<Piece, (step: number, fine: number) => BufferGeometry[]>> = {
  skin: (s, f) => [mesh(head, [-0.1, 1.44, -0.13], [0.1, 1.77, 0.12], f, { limb: 'body', slot: SLOT.skin, show: 0 }), mesh(hands, [-0.48, 0.68, -0.09], [0.48, 1.04, 0.06], Math.min(s, f * 1.6), { limb: 'limbs', slot: SLOT.skin, show: 0 })],
  shoes: s => [mesh(shoes, [-0.16, 0, -0.19], [0.16, 0.15, 0.1], Math.min(s, 0.022), { limb: 'limbs', slot: SLOT.shoes, show: 0 })],
  // Short sleeves leave the lower arms bare.
  shirt: s => [mesh(forearm, [-0.45, 0.9, -0.08], [0.45, 1.34, 0.06], Math.min(s, 0.03), { limb: 'limbs', slot: SLOT.skin, show: WEARS.shirt }), mesh(shirt(0.2), [-0.34, 0.88, -0.15], [0.34, 1.54, 0.16], s, { limb: 'limbs', slot: SLOT.top, show: WEARS.shirt })],
  sleeves: s => [mesh(shirt(0.52), [-0.42, 0.88, -0.15], [0.42, 1.54, 0.16], s, { limb: 'limbs', slot: SLOT.top, show: WEARS.sleeves })],
  trousers: s => [mesh(legs(0.007, 0.054, 0.004), [-0.21, 0.06, -0.15], [0.21, 1.08, 0.17], s, { limb: 'limbs', slot: SLOT.bottom, show: WEARS.trousers })],
  shalwar: s => [mesh(legs(0.03, 0.058, 0.009), [-0.25, 0.06, -0.18], [0.25, 1.08, 0.2], s, { limb: 'limbs', slot: SLOT.bottom, show: WEARS.shalwar })],
  kameez: s => [mesh(tunic, [-0.42, 0.5, -0.19], [0.42, 1.54, 0.2], s, { limb: 'skirt', slot: SLOT.top, show: WEARS.kameez })],
  short: (_, f) => [mesh(shortHair, [-0.1, 1.55, -0.12], [0.1, 1.79, 0.14], f, { limb: 'body', slot: SLOT.hair, show: WEARS.short })],
  long: (_, f) => [mesh(longHair, [-0.1, 1.29, -0.12], [0.1, 1.79, 0.18], f, { limb: 'body', slot: SLOT.hair, show: WEARS.long })],
  hijab: s => [mesh(hijab, [-0.21, 1.31, -0.15], [0.21, 1.79, 0.15], Math.min(s, 0.03), { limb: 'body', slot: SLOT.scarf, show: WEARS.hijab })],
  dupatta: s => [mesh(dupatta, [-0.19, 0.84, -0.16], [0.19, 1.51, 0.16], Math.min(s, 0.03), { limb: 'tail', slot: SLOT.scarf, show: WEARS.dupatta })],
  bag: s => [mesh(bag, [-0.18, 0.97, -0.16], [0.18, 1.52, 0.3], s, { limb: 'body', slot: SLOT.bag, show: WEARS.bag })],
};

/** `step` is the size of the mesh in metres, `fine` that of the head. Give a set of clothes to leave the others out. */
export function buildBody(step: number, fine: number, only?: number): BufferGeometry {
  const parts = Object.entries(PIECES).flatMap(([name, make]) => {
    const show = WEARS[name as keyof typeof WEARS] ?? 0;
    return only !== undefined && show && !(only & show) ? [] : make!(step, fine);
  });
  const g = mergeGeometries(parts);
  parts.forEach(p => p.dispose());
  return g;
}
