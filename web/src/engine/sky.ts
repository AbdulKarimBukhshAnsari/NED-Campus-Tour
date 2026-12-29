/**
 * Sky, sun, moon, clouds, haze and time of day. The physics is in atmosphere.ts; this file turns it into light.
 *
 * Three things feed every material without any change to the materials themselves:
 *  - `sun`, one directional light (the moon at night) with moving cloud shadows;
 *  - `SkyLight`, soft light from the sky and light bounced off the ground, darker beside buildings, plus street lamps at night;
 *  - `scene.fogNode`, haze in the colour of the sky behind it.
 */
import {
  AnalyticLightNode, DataTexture, DataUtils, DirectionalLight, HalfFloatType, Light, LinearFilter, LinearMipmapLinearFilter,
  type Node, type NodeBuilder, type PerspectiveCamera, RepeatWrapping, RGBAFormat, type Scene, type Texture, Vector2, Vector3, type WebGPURenderer,
} from 'three/webgpu';
import {
  acos, asin, cameraPosition, clamp, dot, exp, float, floor, Fn, fog, fract, hash, length, max, mix, normalize, normalWorld, positionWorld,
  positionWorldDirection, pow, renderGroup, screenCoordinate, sin, smoothstep, sqrt, step, texture, time, uniform, vec2, vec3,
} from 'three/tsl';
import { Atmosphere, type Direction, moonAt, PRESETS, type Preset, presetTime, readView, type RGB, sunAt, VIEW } from './atmosphere';
import { NearFarShadow } from './shadows';
import { surroundings } from './surfaces';
import { setExposure } from './tone';

type F = Node<'float'>;
type V2 = Node<'vec2'>;
type V3 = Node<'vec3'>;
/** Tells the type checker that something is a number. */
const f1 = (n: unknown) => n as F;
export type SkyMode = Preset | 'live';
export const SKY_MODES: readonly SkyMode[] = [...PRESETS, 'live'];

const RAD = Math.PI / 180;
/** A direction above the campus in three.js space: x east, y up, z south. */
const vector = ({ elevation: e, azimuth: a }: Direction, out: Vector3) => out.set(Math.cos(e) * Math.sin(a), Math.sin(e), -Math.cos(e) * Math.cos(a));
const ramp = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const bright = (c: ArrayLike<number>) => c[0] * 0.2126 + c[1] * 0.7152 + c[2] * 0.0722;

/** The night sky without moon or stars: a little airglow above, city light in the dust below. */
const NIGHT_TOP: RGB = [0.006, 0.011, 0.027], NIGHT_LOW: RGB = [0.036, 0.035, 0.042];
/** A pleasant moon for the night preset; "Live" uses the real one. */
const STAGE_MOON: Direction = { elevation: 38 * RAD, azimuth: 62 * RAD }, STAGE_MOON_SUN = new Vector3(-0.8, -0.3, -0.1).normalize();
const MOONLIGHT: RGB = [0.13, 0.17, 0.25];
const DUST: RGB = [1.05, 1, 0.94];
/** Sunlit pale roads, soil and lawns, seen from a distance. */
const GROUND: RGB = [0.29, 0.25, 0.175];

/** Tiling noise in four channels: r broad clouds, g fine detail, b streaks, a stains on the moon. */
function cloudNoise() {
  const n = 256, data = new Uint8Array(n * n * 4);
  let seed = 7;
  const random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const channel = (offset: number, layers: [cx: number, cy: number, weight: number][]) => {
    const sum = new Float32Array(n * n);
    for (const [cx, cy, weight] of layers) {
      const v = Float32Array.from({ length: cx * cy }, random);
      for (let y = 0; y < n; y++) {
        const fy = (y / n) * cy, iy = fy | 0, a = fy - iy, ty = a * a * (3 - 2 * a), r0 = iy * cx, r1 = ((iy + 1) % cy) * cx;
        for (let x = 0; x < n; x++) {
          const fx = (x / n) * cx, ix = fx | 0, b = fx - ix, tx = b * b * (3 - 2 * b), jx = (ix + 1) % cx;
          sum[y * n + x] += weight * ((v[r0 + ix] * (1 - tx) + v[r0 + jx] * tx) * (1 - ty) + (v[r1 + ix] * (1 - tx) + v[r1 + jx] * tx) * ty);
        }
      }
    }
    let low = Infinity, high = -Infinity;
    for (const s of sum) { low = Math.min(low, s); high = Math.max(high, s); }
    sum.forEach((s, i) => { data[i * 4 + offset] = ((s - low) / (high - low)) * 255; });
  };
  channel(0, [[5, 5, 1], [11, 11, 0.55], [23, 23, 0.3], [47, 47, 0.14]]);
  channel(1, [[16, 16, 1], [37, 37, 0.6], [79, 79, 0.35], [128, 128, 0.2]]);
  channel(2, [[3, 14, 1], [7, 37, 0.6], [17, 83, 0.35]]);
  channel(3, [[9, 9, 1], [21, 21, 0.5]]);
  const t = new DataTexture(data, n, n);
  t.wrapS = t.wrapT = RepeatWrapping;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.needsUpdate = true;
  return t;
}

/** Everything the shaders need. One set, shared by the sky, the haze and the lights. */
class SkyShading {
  readonly pixels = new Uint16Array(VIEW * VIEW * 4).fill(DataUtils.toHalfFloat(1));
  readonly view = new DataTexture(this.pixels, VIEW, VIEW, RGBAFormat, HalfFloatType);
  readonly noise = cloudNoise();
  private u = (v: Vector3) => uniform(v).setGroup(renderGroup);
  readonly sunDirection = this.u(new Vector3(0, 1, 0));
  readonly sunFlat = uniform(new Vector2(0, 1)).setGroup(renderGroup);
  readonly sunDisc = this.u(new Vector3());
  readonly cloudLight = this.u(new Vector3());
  readonly cloudShade = this.u(new Vector3());
  readonly lightDirection = this.u(new Vector3(0, 1, 0));
  readonly lightColor = this.u(new Vector3());
  readonly moonDirection = this.u(new Vector3(0, 1, 0));
  readonly moonSun = this.u(new Vector3(0, 1, 0));
  readonly night = uniform(0).setGroup(renderGroup);
  /** Light arriving from east, west, above, below, south and north. */
  readonly sides = Array.from({ length: 6 }, () => this.u(new Vector3()));
  readonly groundGlow = this.u(new Vector3());
  /** The low sky on average. */
  readonly hazeGlow = this.u(new Vector3());
  readonly haze = uniform(0.0011).setGroup(renderGroup);

  constructor() {
    this.view.magFilter = this.view.minFilter = LinearFilter;
    this.view.needsUpdate = true;
  }

  /** The clear sky in a direction, with no sun, moon, stars or clouds. Below the horizon it repeats the horizon. */
  clear(direction: V3): V3 {
    const y = clamp(direction.y, 0.004, 1);
    const flat = normalize(direction.xz.add(vec2(1e-5, 0)));
    const turn = acos(clamp(dot(flat, this.sunFlat as unknown as V2), -1, 1)).div(Math.PI);
    const at = vec2(sqrt(turn), sqrt(asin(y).div(Math.PI / 2))).mul((VIEW - 1) / VIEW).add(0.5 / VIEW);
    const dark = mix(vec3(...NIGHT_LOW), vec3(...NIGHT_TOP), pow(y, 0.38)) as V3;
    // Dust in front of the blue makes the real sky brighter than clean air would be.
    return texture(this.view, at).level(float(0)).rgb.mul(1.28).add(dark.mul(f1(this.night))) as V3;
  }

  /** How much of the sun gets through the clouds at a point on the ground. */
  cloudShadow(): F {
    const d = this.lightDirection as unknown as V3;
    // Clouds hang at 700 m, so their shadows slide sideways as the sun sinks.
    const at = positionWorld.xz.add(d.xz.div(max(d.y, 0.25)).mul(700)).div(1500).add(vec2(0.0035, 0.0012).mul(time));
    const thick = smoothstep(0.64, 0.86, texture(this.noise, at).r);
    return mix(float(1), float(0.42), f1(thick)) as F;
  }

  private clouds(direction: V3, below: V3): V3 {
    const flat = this.sunFlat as unknown as V2, y = max(direction.y, 0.001);
    const p = direction.xz.div(y.add(0.13)), wind = vec2(0.0035, 0.0012).mul(time);
    const at = p.mul(0.085).add(wind).toVar();
    const detail = texture(this.noise, at.mul(4.3).add(wind.mul(1.7))).g.toVar();
    const thick = (q: V2) => texture(this.noise, q).r.mul(0.78).add(detail.mul(0.22));
    const here = thick(at as unknown as V2).toVar();
    const cover = smoothstep(0.6, 0.86, here);
    // A second look towards the sun tells how much cloud the light had to cross.
    const inside = smoothstep(0.44, 0.86, thick(at.add(flat.mul(0.022)) as unknown as V2).mul(0.6).add(here.mul(0.4)));
    const mu = max(dot(direction, this.sunDirection), 0);
    const lit = exp(inside.mul(-2.6)).mul(0.85).add(0.15);
    const edge = pow(mu, 10).mul(cover.oneMinus()).mul(1.6).add(1);
    const heap = vec3(this.cloudLight).mul(lit).mul(edge).add(this.cloudShade);
    const streak = smoothstep(0.5, 0.95, texture(this.noise, vec2(p.x.mul(0.8).add(p.y.mul(0.6)), p.y.mul(0.8).sub(p.x.mul(0.6))).mul(vec2(0.05, 0.05)).add(wind.mul(0.4))).b);
    const thin = vec3(this.cloudLight).mul(pow(mu, 6).mul(0.8).add(0.55)).add(this.cloudShade);
    const far = smoothstep(0.03, 0.28, y); // haze swallows clouds near the horizon
    return mix(mix(below, thin, streak.mul(0.3).mul(far)), heap, cover.mul(0.72).mul(far)) as V3;
  }

  private stars(direction: V3): F {
    const p = direction.mul(95), cell = floor(p), seed = cell.x.add(200).add(cell.y.add(200).mul(401)).add(cell.z.add(200).mul(160801)).toVar();
    const middle = cell.add(vec3(hash(seed.add(1)), hash(seed.add(2)), hash(seed.add(3))).mul(0.6).add(0.2));
    const size = hash(seed.add(5)), shimmer = sin(time.mul(size.mul(3).add(1.5)).add(size.mul(90))).mul(0.25).add(0.8);
    return step(0.955, hash(seed)).mul(smoothstep(0.2, 0.05, length(p.sub(middle)))).mul(size.pow(3).mul(1.5).add(0.12)).mul(shimmer) as F;
  }

  private moon(direction: V3): { cover: F; light: V3 } {
    const m = this.moonDirection as unknown as V3, radius = 0.017, across = dot(direction, m), offset = direction.sub(m.mul(across)).div(radius);
    const r = length(offset), cover = smoothstep(1, 0.93, r).mul(step(0, across));
    const face = offset.sub(m.mul(sqrt(max(r.mul(r).oneMinus(), 0))));
    const day = smoothstep(-0.05, 0.25, dot(face, this.moonSun));
    const stain = texture(this.noise, offset.xy.mul(0.09).add(0.31)).level(float(0)).a;
    const halo = exp(acos(clamp(across, -1, 1)).mul(-16)).mul(0.035).add(exp(acos(clamp(across, -1, 1)).mul(-60)).mul(0.12));
    return { cover: cover as F, light: vec3(1, 0.95, 0.84).mul(day.mul(stain.mul(0.55).add(0.5)).mul(cover)).add(vec3(0.75, 0.85, 1).mul(halo)) as V3 };
  }

  /** What is drawn behind the world. */
  background(): V3 {
    return Fn(() => {
      const d = normalize(positionWorldDirection).toVar() as unknown as V3;
      const sky = this.clear(d).toVar();
      const mu = dot(d, this.sunDirection), above = smoothstep(-0.004, 0.004, d.y);
      const angle = acos(clamp(mu, -1, 1));
      const disc = smoothstep(0.0098, 0.0075, angle).mul(60).add(exp(angle.mul(-70)).mul(0.9)).add(exp(angle.mul(-14)).mul(0.07));
      const moon = this.moon(d);
      const stars = this.stars(d).mul(smoothstep(0.04, 0.5, d.y)).mul(moon.cover.oneMinus());
      sky.addAssign(vec3(this.sunDisc).mul(disc).mul(above));
      sky.addAssign(moon.light.add(vec3(0.8, 0.88, 1).mul(stars).mul(0.5)).mul(f1(this.night)).mul(above));
      const out = this.clouds(d, sky as unknown as V3);
      // A trace of noise hides colour steps in the smooth sky.
      const grain = fract(sin(dot(floor(screenCoordinate.xy), vec2(12.9898, 78.233))).mul(43758.5453)).sub(0.5);
      return max(out.mul(grain.mul(0.02).add(1)), 0);
    })() as unknown as V3;
  }

  /** Haze: thicker with distance, thinner higher up, in the colour of the sky behind it. */
  hazed(): Node<'vec4'> {
    const away = positionWorld.sub(cameraPosition), d = length(away);
    const depth = d.mul(f1(this.haze)).mul(exp(max(positionWorld.y, 0).mul(-0.008)));
    const thick = max(exp(depth.negate()).oneMinus(), smoothstep(850, 1330, d));
    const direction = normalize(vec3(away.x, max(away.y, d.mul(0.012)), away.z)) as unknown as V3;
    // The glare around a low sun belongs far away, not in front of the nearest wall.
    const glow = mix(vec3(this.hazeGlow), this.clear(direction), smoothstep(60, 900, d).mul(0.9).add(0.1));
    return fog(glow, f1(thick)) as unknown as Node<'vec4'>;
  }

  /** Light on a surface from the whole sky and the ground around it. */
  around(normal: V3): V3 {
    const n2 = normal.mul(normal), [e, w, up, down, s, n] = this.sides.map(v => vec3(v));
    return mix(w, e, step(0, normal.x)).mul(n2.x).add(mix(down, up, step(0, normal.y)).mul(n2.y)).add(mix(n, s, step(0, normal.z)).mul(n2.z)) as unknown as V3;
  }

  dispose() { this.view.dispose(); this.noise.dispose(); }
}

/** What the light needs to know about the place: a map of the campus seen from above. */
export interface Surroundings {
  /** r: how open the sky is, g: street light / 2. Covers `size` metres around the origin. */
  map: Texture; size: number;
  /** Colour of street light on the ground, black by day. */
  lamp: Node<'vec3'>;
}

class SkyLight extends Light {
  constructor(readonly shading: SkyShading, readonly place: Surroundings) { super(); }
}

class SkyLightNode extends AnalyticLightNode<SkyLight> {
  static get type() { return 'SkyLightNode'; }
  setup(builder: NodeBuilder): undefined {
    const { shading, place } = this.light as SkyLight, { context } = builder as unknown as { context: { irradiance: V3; lightingModel: { indirectRadiance?(at: unknown, b: unknown): void } } };
    const here = texture(place.map, positionWorld.xz.div(place.size).add(0.5)).toVar();
    const height = max(positionWorld.y, 0);
    const open = mix(here.r, float(1), smoothstep(0, 11, height)).toVar();
    const normal = normalWorld as unknown as V3;
    const street = vec3(place.lamp).mul(here.g).mul(2).mul(exp(height.mul(height).mul(-0.035))).mul(normal.y.mul(0.3).add(0.7));
    context.irradiance.addAssign(shading.around(normal).mul(open).add(street) as unknown as V3);
    // Shiny materials mirror the sky without an environment picture.
    context.lightingModel.indirectRadiance?.((direction: V3, roughness: F) => {
      const soft = shading.around(direction).div(Math.PI), edge = roughness.mul(0.5).add(0.02);
      const sharp = mix(vec3(shading.groundGlow), shading.clear(direction), smoothstep(edge.negate(), edge, direction.y)).toVar();
      // Windows see the trees and buildings opposite, not a bare horizon: a dark, uneven line above the ground.
      const uneven = sin(direction.x.mul(23).add(direction.z.mul(17))).mul(0.035), opposite = smoothstep(0.17, 0.06, direction.y.abs().add(uneven)).mul(smoothstep(0.3, 0.15, roughness)).mul(0.6);
      sharp.mulAssign(opposite.oneMinus());
      return mix(sharp, soft, smoothstep(0.15, 0.75, roughness)).mul(open);
    }, builder);
  }
}
(Light as unknown as { registerNode(this: unknown, n: unknown): void }).registerNode.call(SkyLight, SkyLightNode);

export interface SkyState { mode: SkyMode; elevation: number; azimuth: number; night: number; exposure: number; changing: boolean }

export class Sky {
  readonly sun = new DirectionalLight('#ffffff', 1);
  readonly shadow: NearFarShadow;
  mode: SkyMode;
  private shading = new SkyShading();
  private air = new Atmosphere();
  private raw = new Float32Array(VIEW * VIEW * 3);
  private light: SkyLight;
  private shown: number;
  private from = 0;
  private progress = 1;
  private began = 0;
  private drawn = NaN;
  private drawnStage = NaN;
  private stage: number;
  private stageFrom = 0;
  private checked = 0;
  private direction = new Vector3(0, 1, 0);
  private exposure = 1;
  /** 0 by day, 1 at night. Lamps and windows follow it. */
  readonly night = this.shading.night;

  constructor(private scene: Scene, private renderer: WebGPURenderer, place: Surroundings, mode: SkyMode) {
    this.mode = mode;
    this.shown = this.goal();
    this.stage = mode === 'live' ? 0 : 1;
    this.light = new SkyLight(this.shading, place);
    this.sun.castShadow = true;
    this.shadow = new NearFarShadow(this.sun);
    (this.sun as unknown as { colorNode: unknown }).colorNode = vec3(this.shading.lightColor).mul(this.shading.cloudShadow());
    scene.backgroundNode = this.shading.background();
    scene.fogNode = this.shading.hazed();
    scene.add(this.light, this.sun, this.sun.target);
    this.draw();
  }

  private goal() { return this.mode === 'live' ? Date.now() : presetTime(this.mode, Date.now()); }

  set(mode: SkyMode) {
    if (mode === this.mode) return;
    this.mode = mode;
    this.from = this.shown;
    this.stageFrom = this.stage;
    this.progress = matchMedia('(prefers-reduced-motion: reduce)').matches ? 1 : 0;
    this.began = this.progress ? 0 : performance.now();
    this.checked = 0;
  }

  update(dt: number, x: number, y: number, camera: PerspectiveCamera) {
    this.checked -= dt;
    if (this.progress < 1 || this.checked <= 0) {
      this.checked = 5;
      this.progress = Math.min(1, (performance.now() - this.began) / 2600);
      const t = ramp(0, 1, this.progress), to = this.goal();
      this.shown = this.progress < 1 ? this.from + (to - this.from) * t : to;
      this.stage = this.progress < 1 ? this.stageFrom + ((this.mode === 'live' ? 0 : 1) - this.stageFrom) * t : this.mode === 'live' ? 0 : 1;
      // The sun moves a quarter of a degree a minute, so a still sky is redrawn about every 20 seconds.
      if (!(Math.abs(this.shown - this.drawn) < 20e3) || this.stage !== this.drawnStage) this.draw();
    }
    this.shadow.update(x, y, camera, this.direction);
  }

  private draw() {
    const s = this.shading, sun = sunAt(this.shown), el = sun.elevation / RAD, out: RGB = [0, 0, 0];
    this.drawn = this.shown;
    this.drawnStage = this.stage;
    this.air.skyView(sun.elevation, this.raw);
    // Large dust grains scatter all colours alike, which the model leaves out: the real sky over Karachi is pale.
    for (let i = 0; i < this.raw.length; i += 3) {
      const grey = bright(this.raw.subarray(i, i + 3));
      for (let c = 0; c < 3; c++) this.raw[i + c] += (grey * DUST[c] - this.raw[i + c]) * 0.26;
    }
    for (let i = 0; i < VIEW * VIEW; i++) for (let c = 0; c < 3; c++) s.pixels[i * 4 + c] = DataUtils.toHalfFloat(this.raw[i * 3 + c]);
    s.view.needsUpdate = true;
    vector(sun, s.sunDirection.value);
    s.sunFlat.value.set(Math.sin(sun.azimuth), -Math.cos(sun.azimuth));
    const night = ramp(-1, -9, el);
    s.night.value = night;

    const direct = this.air.sunColor(sun.elevation), high = this.air.sunColor(sun.elevation + 2.2 * RAD);
    s.sunDisc.value.set(...direct);

    const real = moonAt(this.shown), moon = vector(real, s.moonDirection.value), staged = vector(STAGE_MOON, new Vector3());
    moon.lerp(staged, this.stage).normalize();
    s.moonSun.value.copy(s.sunDirection.value).lerp(STAGE_MOON_SUN, this.stage).normalize();
    // A thin moon gives little light, and one below the horizon none.
    const full = (1 - moon.dot(s.moonSun.value)) / 2, moonUp = ramp(-0.02, 0.15, moon.y) * full * night;

    const byDay = direct[1] > 0.0005;
    this.direction.copy(byDay ? s.sunDirection.value : moon);
    // Very flat light would smear shadows over the whole campus.
    this.direction.y = Math.max(this.direction.y, 0.06);
    this.direction.normalize();
    s.lightDirection.value.copy(this.direction);
    const main: RGB = byDay ? direct : [MOONLIGHT[0] * moonUp, MOONLIGHT[1] * moonUp, MOONLIGHT[2] * moonUp];
    s.lightColor.value.set(...main);

    // Add up the sky once per direction a wall can face.
    const sides = s.sides.map(v => v.value.set(0, 0, 0)), rows = 9, columns = 20, seen: RGB = [0, 0, 0], low: RGB = [0, 0, 0];
    let lowWeight = 0;
    for (let i = 0; i < rows; i++) {
      const e = ((i + 0.5) / rows) * (Math.PI / 2), h = Math.sin(e), solid = Math.cos(e) * (Math.PI / 2 / rows) * ((2 * Math.PI) / columns);
      for (let j = 0; j < columns; j++) {
        const a = (j / columns) * 2 * Math.PI, dx = Math.cos(e) * Math.sin(a), dz = -Math.cos(e) * Math.cos(a);
        readView(this.raw, e, a - sun.azimuth, out);
        for (let c = 0; c < 3; c++) {
          const l = out[c] + (NIGHT_LOW[c] + (NIGHT_TOP[c] - NIGHT_LOW[c]) * h ** 0.38) * night;
          const add = (k: number, w: number) => { if (w > 0) sides[k].setComponent(c, sides[k].getComponent(c) + l * w * solid); };
          add(0, dx); add(1, -dx); add(2, h); add(4, dz); add(5, -dz);
          seen[c] = l;
        }
        if (e < 0.7) { for (let c = 0; c < 3; c++) low[c] += seen[c] * solid; lowWeight += solid; }
      }
    }
    s.hazeGlow.value.set(low[0] / lowWeight, low[1] / lowWeight, low[2] / lowWeight);
    // Shade on the campus is lit by dusty air and pale walls as much as by blue sky, and films show it nearly neutral.
    for (const side of sides) for (let c = 0, grey = bright(side.toArray()); c < 3; c++) side.setComponent(c, side.getComponent(c) + (grey * DUST[c] - side.getComponent(c)) * 0.4 * (1 - night));
    // Ground light: sun and sky on dry soil, some of it in the shade of trees and buildings.
    const up = sides[2], down = Math.max(0, this.direction.y);
    const flat = [0, 1, 2].map(c => up.getComponent(c) + main[c] * down);
    s.groundGlow.value.set(...([0, 1, 2].map(c => (GROUND[c] / Math.PI) * (up.getComponent(c) + main[c] * down * 0.8)) as RGB));
    sides[3].copy(s.groundGlow.value).multiplyScalar(Math.PI);
    for (const k of [0, 1, 4, 5]) sides[k].addScaledVector(s.groundGlow.value, Math.PI / 2);

    const lit = high.map(v => (v * 0.8) / Math.PI * (0.35 + 0.65 * ramp(-3, 12, el)));
    s.cloudLight.value.set(lit[0] + MOONLIGHT[0] * moonUp * 0.12, lit[1] + MOONLIGHT[1] * moonUp * 0.12, lit[2] + MOONLIGHT[2] * moonUp * 0.12);
    s.cloudShade.value.copy(up).multiplyScalar(0.36 / Math.PI).addScaledVector(s.groundGlow.value, 0.35);

    // The eye adapts: mostly to the ground in front of it, partly to the sky, and never completely.
    const ground = (0.25 / Math.PI) * bright(flat), sky = bright(low) / lowWeight;
    this.exposure = 1.12 * (ground * 0.65 + sky * 0.35) ** -0.8 * (1 - 0.24 * ramp(20, 2, el) - 0.51 * night);
    setExposure(this.renderer, this.exposure, flat);
    s.haze.value = 0.001 + 0.0006 * ramp(25, 4, el);
    // Window glass has its own mirror, which only needs a few colours.
    const mirror = (k: 'top' | 'horizon', height: number, dark: RGB) => {
      readView(this.raw, height * RAD, 2, out);
      surroundings[k].value.setRGB(out[0] + dark[0] * night, out[1] + dark[1] * night, out[2] + dark[2] * night);
    };
    mirror('top', 60, NIGHT_TOP);
    mirror('horizon', 6, NIGHT_LOW);
    surroundings.ground.value.setRGB(s.groundGlow.value.x, s.groundGlow.value.y, s.groundGlow.value.z);
    // People switch the light on before it is dark.
    surroundings.night.value = ramp(0, -5, el) * 0.32;
    this.shadow.changed();
  }

  state(): SkyState {
    return { mode: this.mode, elevation: Math.asin(this.shading.sunDirection.value.y) / RAD, azimuth: sunAt(this.shown).azimuth / RAD, night: this.shading.night.value, exposure: this.exposure, changing: this.progress < 1 };
  }

  dispose() {
    this.shading.dispose();
    this.shadow.dispose();
    this.scene.remove(this.light, this.sun, this.sun.target);
    this.sun.dispose();
  }
}
