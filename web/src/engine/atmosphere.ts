/**
 * The physics of the sky, on the processor and without three.js, so that it can be tested alone.
 * Light scattering follows the method of Hillaire (2020): small tables for transmittance and repeated scattering,
 * then one 32 x 32 picture of the sky for the current height of the sun. The graphics card only looks colours up.
 */
export const KARACHI = { lat: 24.93, lon: 67.11, offset: 5 * 3600e3 };

const RAD = Math.PI / 180;
export type RGB = [number, number, number];
/** Height above the horizon and compass direction (clockwise from north), both in radians. */
export interface Direction { elevation: number; azimuth: number }

/** Equatorial position in the ecliptic (degrees) to a direction above Karachi. */
function above(days: number, lon: number, lat: number): Direction {
  const tilt = (23.439 - 3.6e-7 * days) * RAD, l = lon * RAD, b = lat * RAD;
  const ra = Math.atan2(Math.sin(l) * Math.cos(tilt) - Math.tan(b) * Math.sin(tilt), Math.cos(l));
  const dec = Math.asin(Math.sin(b) * Math.cos(tilt) + Math.cos(b) * Math.sin(tilt) * Math.sin(l));
  const hour = ((18.697374558 + 24.06570982441908 * days) * 15 + KARACHI.lon) * RAD - ra, p = KARACHI.lat * RAD;
  const elevation = Math.asin(Math.sin(p) * Math.sin(dec) + Math.cos(p) * Math.cos(dec) * Math.cos(hour));
  const azimuth = Math.atan2(-Math.sin(hour) * Math.cos(dec), Math.sin(dec) * Math.cos(p) - Math.cos(dec) * Math.cos(hour) * Math.sin(p));
  return { elevation, azimuth: (azimuth + Math.PI * 2) % (Math.PI * 2) };
}
const daysSince2000 = (time: number) => time / 86400e3 + 2440587.5 - 2451545;

/** Good to about 0.02 degrees. */
export function sunAt(time: number): Direction {
  const d = daysSince2000(time), g = (357.529 + 0.98560028 * d) * RAD;
  return above(d, 280.459 + 0.98564736 * d + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g), 0);
}
/** Good to about 2 degrees, which is enough to look right. */
export function moonAt(time: number): Direction {
  const d = daysSince2000(time);
  return above(d, 218.316 + 13.176396 * d + 6.289 * Math.sin((134.963 + 13.064993 * d) * RAD), 5.128 * Math.sin((93.272 + 13.22935 * d) * RAD));
}

export const PRESETS = ['morning', 'noon', 'golden', 'sunset', 'night'] as const;
export type Preset = (typeof PRESETS)[number];

/** The moment on the same Karachi day as `now` when the light is as the preset says. */
export function presetTime(preset: Preset, now: number): number {
  const midnight = Math.floor((now + KARACHI.offset) / 86400e3) * 86400e3 - KARACHI.offset;
  if (preset === 'night') return midnight + 21 * 3600e3;
  let noon = midnight + 12 * 3600e3;
  for (let m = 11 * 60; m < 14 * 60; m++) if (sunAt(midnight + m * 60e3).elevation > sunAt(noon).elevation) noon = midnight + m * 60e3;
  if (preset === 'noon') return noon;
  const height = { morning: 30, golden: 10, sunset: 2.4 }[preset] * RAD;
  let a = preset === 'morning' ? midnight + 4 * 3600e3 : noon + 9 * 3600e3, b = noon; // low sun at a, high sun at b
  for (let i = 0; i < 30; i++) { const m = (a + b) / 2; if (sunAt(m).elevation < height) a = m; else b = m; }
  return (a + b) / 2;
}

// Lengths in kilometres. Dust over Karachi is several times thicker than in clean air, and absorbs blue light.
const GROUND = 6360, TOP = 6460;
const RAYLEIGH = [0.005802, 0.013558, 0.0331], MIE = [0.0235, 0.0226, 0.0208], MIE_LOSS = [0.0252, 0.0252, 0.0256], OZONE = [0.00065, 0.001881, 0.000085];
const GROUND_COLOR = [0.3, 0.26, 0.2], G = 0.74;
/** Strength of sunlight above the air. Everything else follows from it. */
export const SUNLIGHT = 12;

const TH = 32, TM = 96, MU_MIN = -0.25; // transmittance table: height x sun height
const MH = 10, MM = 28; // repeated scattering table
export const VIEW = 32;

const rayleighAt = (h: number) => Math.exp(-h / 8), mieAt = (h: number) => Math.exp(-h / 1.2), ozoneAt = (h: number) => Math.max(0, 1 - Math.abs(h - 25) / 15);
/** Distance to a sphere around the centre of the earth; negative when missed. */
const reach = (r: number, mu: number, sphere: number, far: boolean) => {
  const d = r * r * (mu * mu - 1) + sphere * sphere;
  return d < 0 ? -1 : -r * mu + (far ? 1 : -1) * Math.sqrt(d);
};

export class Atmosphere {
  private through = new Float32Array(TH * TM * 3);
  private again = new Float32Array(MH * MM * 3);
  private t: RGB = [0, 0, 0];
  private m: RGB = [0, 0, 0];

  constructor() {
    for (let i = 0; i < TH; i++) for (let j = 0; j < TM; j++) {
      const h = (i / (TH - 1)) ** 2 * 100, mu = MU_MIN + (j / (TM - 1)) * (1 - MU_MIN), r = GROUND + h;
      const blocked = mu < 0 && reach(r, mu, GROUND, false) > 0, length = reach(r, mu, TOP, true), depth = [0, 0, 0], n = 40;
      if (blocked) continue;
      for (let s = 0; s < n; s++) {
        const a = (s / n) ** 2 * length, b = ((s + 1) / n) ** 2 * length, d = (a + b) / 2, y = Math.sqrt(r * r + d * d + 2 * r * mu * d) - GROUND;
        for (let c = 0; c < 3; c++) depth[c] += (b - a) * (RAYLEIGH[c] * rayleighAt(y) + MIE_LOSS[c] * mieAt(y) + OZONE[c] * ozoneAt(y));
      }
      for (let c = 0; c < 3; c++) this.through[(i * TM + j) * 3 + c] = Math.exp(-depth[c]);
    }
    this.fillAgain();
  }

  private lookup(table: Float32Array, rows: number, columns: number, row: number, column: number, out: RGB) {
    const y = Math.min(rows - 1.001, Math.max(0, row)), x = Math.min(columns - 1.001, Math.max(0, column)), i = y | 0, j = x | 0, v = y - i, u = x - j;
    const p = (i * columns + j) * 3, q = p + columns * 3;
    for (let c = 0; c < 3; c++) out[c] = (table[p + c] * (1 - u) + table[p + 3 + c] * u) * (1 - v) + (table[q + c] * (1 - u) + table[q + 3 + c] * u) * v;
  }
  private sunThrough(h: number, mu: number, out: RGB) {
    this.lookup(this.through, TH, TM, Math.sqrt(Math.max(0, h) / 100) * (TH - 1), ((mu - MU_MIN) / (1 - MU_MIN)) * (TM - 1), out);
  }

  /** Light that has been scattered twice or more, taken as equal in all directions. */
  private fillAgain() {
    const t = this.t, dirs = 24, steps = 14;
    for (let i = 0; i < MH; i++) for (let j = 0; j < MM; j++) {
      const r = GROUND + 0.05 + (i / (MH - 1)) ** 2 * 60, muSun = MU_MIN + (j / (MM - 1)) * (1 - MU_MIN), sinSun = Math.sqrt(1 - muSun * muSun);
      const light = [0, 0, 0], loop = [0, 0, 0];
      for (let k = 0; k < dirs; k++) {
        const mu = 1 - (2 * (k + 0.5)) / dirs, sin = Math.sqrt(1 - mu * mu), side = Math.cos(k * 2.39996) * sin;
        const down = reach(r, mu, GROUND, false), hits = mu < 0 && down > 0, length = hits ? down : reach(r, mu, TOP, true), seen = [1, 1, 1];
        for (let s = 0; s < steps; s++) {
          const a = (s / steps) ** 2 * length, b = ((s + 1) / steps) ** 2 * length, d = (a + b) / 2, ds = b - a;
          const x = side * d, y = r + mu * d, R = Math.sqrt(r * r + d * d + 2 * r * mu * d), h = R - GROUND;
          this.sunThrough(h, (x * sinSun + y * muSun) / R, t);
          const ra = rayleighAt(h), mi = mieAt(h), oz = ozoneAt(h);
          for (let c = 0; c < 3; c++) {
            const scatter = RAYLEIGH[c] * ra + MIE[c] * mi, loss = RAYLEIGH[c] * ra + MIE_LOSS[c] * mi + OZONE[c] * oz + 1e-9, pass = Math.exp(-loss * ds);
            const part = (seen[c] * scatter * (1 - pass)) / loss;
            light[c] += (part * t[c]) / (4 * Math.PI) / dirs;
            loop[c] += part / dirs;
            seen[c] *= pass;
          }
        }
        if (hits) {
          this.sunThrough(0, muSun, t);
          for (let c = 0; c < 3; c++) light[c] += (seen[c] * t[c] * Math.max(0, muSun) * GROUND_COLOR[c]) / Math.PI / dirs;
        }
      }
      for (let c = 0; c < 3; c++) this.again[(i * MM + j) * 3 + c] = light[c] / (1 - loop[c]);
    }
  }

  /** Colour and strength of direct sunlight on the ground. */
  sunColor(elevation: number): RGB {
    const out: RGB = [0, 0, 0];
    this.sunThrough(0.02, Math.sin(elevation), out);
    // Half of the disc is still up when its centre sets.
    const disc = Math.min(1, Math.max(0, elevation / RAD / 0.9 + 0.5));
    return [out[0] * SUNLIGHT * disc, out[1] * SUNLIGHT * disc, out[2] * SUNLIGHT * disc];
  }

  /** Fills `out` (VIEW x VIEW x 3). Column u: angle from the sun is 180° * u². Row v: height above the horizon is 90° * v². */
  skyView(elevation: number, out: Float32Array) {
    const r = GROUND + 0.05, steps = 18, muSun = Math.sin(elevation), sinSun = Math.cos(elevation), t = this.t, m = this.m, n = VIEW - 1;
    for (let v = 0; v <= n; v++) {
      const el = (v / n) ** 2 * (Math.PI / 2), mu = Math.sin(el), sin = Math.cos(el), length = reach(r, mu, TOP, true);
      for (let u = 0; u <= n; u++) {
        const side = Math.cos((u / n) ** 2 * Math.PI) * sin, cos = Math.min(1, side * sinSun + mu * muSun);
        const pr = 0.0596831 * (1 + cos * cos);
        const pm = (0.119366 * (1 - G * G) * (1 + cos * cos)) / ((2 + G * G) * (1 + G * G - 2 * G * cos) ** 1.5);
        let s0 = 1, s1 = 1, s2 = 1, l0 = 0, l1 = 0, l2 = 0;
        for (let s = 0; s < steps; s++) {
          const a = (s / steps) ** 2 * length, b = ((s + 1) / steps) ** 2 * length, d = (a + b) / 2, ds = b - a;
          const R = Math.sqrt(r * r + d * d + 2 * r * mu * d), h = R - GROUND, local = (side * d * sinSun + (r + mu * d) * muSun) / R;
          this.sunThrough(h, local, t);
          this.lookup(this.again, MH, MM, Math.sqrt(h / 60) * (MH - 1), ((local - MU_MIN) / (1 - MU_MIN)) * (MM - 1), m);
          const ra = rayleighAt(h), mi = mieAt(h), oz = ozoneAt(h);
          const e0 = RAYLEIGH[0] * ra + MIE_LOSS[0] * mi + OZONE[0] * oz + 1e-9, e1 = RAYLEIGH[1] * ra + MIE_LOSS[1] * mi + OZONE[1] * oz + 1e-9, e2 = RAYLEIGH[2] * ra + MIE_LOSS[2] * mi + OZONE[2] * oz + 1e-9;
          const p0 = Math.exp(-e0 * ds), p1 = Math.exp(-e1 * ds), p2 = Math.exp(-e2 * ds), R0 = ra, M0 = mi;
          l0 += (s0 * (1 - p0) / e0) * (t[0] * (RAYLEIGH[0] * R0 * pr + MIE[0] * M0 * pm) + m[0] * (RAYLEIGH[0] * R0 + MIE[0] * M0));
          l1 += (s1 * (1 - p1) / e1) * (t[1] * (RAYLEIGH[1] * R0 * pr + MIE[1] * M0 * pm) + m[1] * (RAYLEIGH[1] * R0 + MIE[1] * M0));
          l2 += (s2 * (1 - p2) / e2) * (t[2] * (RAYLEIGH[2] * R0 * pr + MIE[2] * M0 * pm) + m[2] * (RAYLEIGH[2] * R0 + MIE[2] * M0));
          s0 *= p0; s1 *= p1; s2 *= p2;
        }
        const p = (v * VIEW + u) * 3;
        out[p] = l0 * SUNLIGHT; out[p + 1] = l1 * SUNLIGHT; out[p + 2] = l2 * SUNLIGHT;
      }
    }
  }
}

/** Reads the picture made by `skyView`. `turn` is the angle from the sun around the horizon. */
export function readView(view: Float32Array, elevation: number, turn: number, out: RGB) {
  const a = Math.abs(Math.atan2(Math.sin(turn), Math.cos(turn))), n = VIEW - 1;
  const x = Math.min(n - 0.001, Math.sqrt(a / Math.PI) * n), y = Math.min(n - 0.001, Math.sqrt(Math.max(0, elevation) / (Math.PI / 2)) * n), i = y | 0, j = x | 0, v = y - i, u = x - j;
  const p = (i * VIEW + j) * 3, q = p + VIEW * 3;
  for (let c = 0; c < 3; c++) out[c] = (view[p + c] * (1 - u) + view[p + 3 + c] * u) * (1 - v) + (view[q + c] * (1 - u) + view[q + 3 + c] * u) * v;
}
