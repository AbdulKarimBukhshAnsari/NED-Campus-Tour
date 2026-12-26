/**
 * What things are made of. Every pattern is computed: there are no image files.
 * One material covers all buildings. Each vertex carries its colour, the kind of surface in the alpha channel of `color`,
 * and in `panel` the distances to the left, right, top and bottom of the flat piece it belongs to. That is how streaks
 * start under ledges and how each window gets its own frame and curtains, without a draw call per material.
 */
import {
  BufferAttribute, type BufferGeometry, Color, DataTexture, DoubleSide, LinearFilter, LinearMipmapLinearFilter, MeshStandardNodeMaterial, type Node, RepeatWrapping,
} from 'three/webgpu';
import {
  attribute, cameraViewMatrix, clamp, float, floor, Fn, fract, fwidth, hash, max, min, mix, normalLocal, normalWorldGeometry, positionLocal, positionWorld,
  smoothstep, step, texture, uniform, vec2, vec3, vec4,
} from 'three/tsl';
import { colorStack, type Layer, LAYERS, METRES, reliefStack } from './textures';

export const KIND = { plain: 0, plaster: 1, concrete: 2, glass: 3, metal: 4, wood: 5, roof: 6, leaf: 7, paving: 8, soil: 9, turf: 10, asphalt: 11, path: 12, court: 13, kerb: 14, brick: 15 } as const;
export type Kind = (typeof KIND)[keyof typeof KIND];

/** Names come from blender/lib/materials.py and the landmark scripts. Blender may add ".001". */
export function kindOf(name: string): Kind {
  const n = name.replace(/\.\d+$/, '');
  if (/glass/.test(n)) return KIND.glass;
  if (/concrete|gate-stone|tower/.test(n)) return KIND.concrete;
  if (/^(metal|gold|steel)/.test(n)) return KIND.metal;
  if (/^wood/.test(n)) return KIND.wood;
  if (/^roof/.test(n)) return KIND.roof;
  if (/leaf|lawn|hedge/.test(n)) return KIND.leaf;
  if (/paving/.test(n)) return KIND.paving;
  if (/^brick/.test(n)) return KIND.brick;
  if (/^tank/.test(n)) return KIND.plain;
  return KIND.plaster;
}

type F = Node<'float'>;
type V2 = Node<'vec2'>;
type V3 = Node<'vec3'>;
type V4 = Node<'vec4'>;

/**
 * Repeating noise. R: soft clouds, G: fine grain, B and A: slope of the grain, for bumps.
 * Mipmaps average it away in the distance, so that nothing shimmers.
 */
function makeNoise() {
  const n = 256, height = new Float32Array(n * n), soft = new Float32Array(n * n);
  let seed = 11;
  const random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const add = (to: Float32Array, cells: number, amount: number) => {
    const v = Float32Array.from({ length: cells * cells }, random), s = (t: number) => t * t * (3 - 2 * t);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const fx = (x / n) * cells, fy = (y / n) * cells, ix = fx | 0, iy = fy | 0, tx = s(fx - ix), ty = s(fy - iy);
      const at = (i: number, j: number) => v[((iy + j) % cells) * cells + ((ix + i) % cells)];
      to[y * n + x] += amount * ((at(0, 0) * (1 - tx) + at(1, 0) * tx) * (1 - ty) + (at(0, 1) * (1 - tx) + at(1, 1) * tx) * ty);
    }
  };
  for (const [c, a] of [[4, 0.4], [9, 0.28], [19, 0.18], [41, 0.14]]) add(soft, c, a);
  for (const [c, a] of [[37, 0.3], [83, 0.35], [256, 0.35]]) add(height, c, a);
  // Stretch both to the full range.
  for (const f of [soft, height]) {
    let lo = 1, hi = 0;
    for (const v of f) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
    for (let i = 0; i < f.length; i++) f[i] = (f[i] - lo) / (hi - lo);
  }
  const data = new Uint8Array(n * n * 4), h = (x: number, y: number) => height[((y + n) % n) * n + ((x + n) % n)];
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    data.set([soft[y * n + x] * 255, h(x, y) * 255, 127.5 + (h(x + 1, y) - h(x - 1, y)) * 127, 127.5 + (h(x, y + 1) - h(x, y - 1)) * 127].map(v => Math.min(255, Math.max(0, Math.round(v)))), (y * n + x) * 4);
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
export const noiseMap = makeNoise();
export const noise = (at: V2): V4 => texture(noiseMap, at) as unknown as V4;

/** Brightness of a lit window: 0 by day. Set by sky.ts when the light changes. Smooth surfaces mirror the light in sky.ts. */
export const nightfall = uniform(0);
/** Kept so that sky.ts can use either name while both files are being written. Only `night` is read. */
export const surroundings = { top: uniform(new Color()), horizon: uniform(new Color()), ground: uniform(new Color()), night: nightfall };

/** The close-up detail of a layer. `strength` is 0 for surfaces without one. */
function detail(at: V2, layer: F) {
  const stackOf = (t: typeof colorStack) => (texture(t, at) as unknown as { depth(l: unknown): V4 }).depth(layer.add(0.5).toInt());
  const c = stackOf(colorStack), r = stackOf(reliefStack);
  return { color: c.rgb.mul(2).mul(r.a.div(0.86)) as unknown as V3, slope: r.xy.sub(0.502).mul(2) as unknown as V2, rough: r.z as F };
}
const number = (l: Layer) => LAYERS.indexOf(l);
/** Masks from textures.ts. x: a net of fine cracks, y: long cracks, z: flakes. */
const damage = (at: V2): V3 => (texture(colorStack, at) as unknown as { depth(l: unknown): V4 }).depth(number('damage')).rgb as unknown as V3;
const DUST = vec3(0.4, 0.31, 0.2);

/** A line of `width` metres that repeats every `every` metres. It fades instead of flickering when it gets too thin. */
const seam = (at: F, every: number, width: number): F => {
  const d = fract(at.div(every).add(0.5)).sub(0.5).abs().mul(every), w = max(fwidth(at), 1e-4);
  return smoothstep(w.add(width / 2), float(width / 2).sub(w.mul(0.5)), d).mul(clamp(float(width).div(w), 0, 1));
};
/** 1 inside an edge of `width` metres, 0 beyond it. */
const rim = (distance: F, width: number): F => {
  const w = max(fwidth(distance), 1e-4);
  return smoothstep(float(width).add(w), float(width).sub(w.mul(0.5)), distance).mul(clamp(float(width).div(w), 0, 1));
};

/** Watered campus lawn, yellow-green to deep green, with a few worn spots. Also used by the grass blades, so that they match the ground they stand on. */
export const turf = (xz: V2, base: V3): { color: V3; bare: F } => {
  const wide = noise(xz.div(61)).r, mid = noise(xz.yx.div(17.3)).r, small = noise(xz.div(4.7)).r;
  const lush = clamp(wide.mul(0.9).add(mid.mul(0.6)).sub(0.45), 0, 1);
  const bare = smoothstep(0.66, 0.86, mid.mul(0.62).add(small.mul(0.36)).add(wide.oneMinus().mul(0.22)));
  const grass = mix(vec3(0.2, 0.235, 0.05), vec3(0.075, 0.165, 0.032), lush).mul(small.mul(0.5).add(0.75));
  const tinted = mix(grass, base, 0.08);
  return { color: mix(tinted, vec3(0.3, 0.232, 0.152), bare.mul(0.7)), bare };
};

/** Walls, roofs, windows and all other solid things. `moving` keeps the pattern fixed to an object that travels. */
function makeFacade(moving: boolean) {
  const m = new MeshStandardNodeMaterial({ shadowSide: DoubleSide });
  const p = (moving ? positionLocal : positionWorld) as V3, n = (moving ? normalLocal : normalWorldGeometry) as V3;
  const paint = attribute<'vec4'>('color', 'vec4'), panel = attribute<'vec4'>('panel', 'vec4');
  const kind = floor(paint.w), seed = fract(paint.w).mul(97);
  const is = (k: number): F => step(kind.sub(k).abs(), 0.5) as unknown as F;
  const flat = step(0.7, n.y.abs());
  const along = p.x.mul(n.z).sub(p.z.mul(n.x)).div(max(vec2(n.x, n.z).length(), 1e-3));
  const at = mix(vec2(along, p.y), p.xz, flat) as unknown as V2;
  const left = panel.x, right = panel.y, down = panel.z, up = panel.w;

  const cloud = noise(at.div(7.3)), blotch = noise(at.div(1.9)), grain = noise(at.mul(1.15));
  // Tall and thin: water marks on walls, grain in wood.
  const run = noise(mix(vec2(along.div(1.7), p.y.div(26)), vec2(along.mul(1.6), p.y.div(3)), is(KIND.wood)) as unknown as V2);
  const wall = flat.oneMinus();

  // A window: the pane it is in, its frame, and what hangs behind it.
  const wide = left.add(right), high = down.add(up), panes = max(floor(wide.div(1.15).add(0.5)), 1);
  const across = left.div(max(wide, 1e-3)).mul(panes), pane = floor(across), inPane = fract(across).sub(0.5).abs().oneMinus().sub(0.5).mul(wide.div(panes));
  const chance = hash(pane.add(floor(seed.mul(13)).mul(7)).add(floor(p.y.div(3.1)).mul(131))) as unknown as F;
  const other = hash(chance.mul(9173)) as unknown as F;
  const frame = max(rim(min(inPane, min(down, up)), 0.045), rim(high.mul(0.68).sub(up).abs(), 0.03).mul(step(1.5, high))).mul(wall);
  // No two panes hang exactly alike, so each mirrors a slightly different part of the sky.
  const tilt = vec3(chance.sub(0.5), other.sub(0.5).mul(0.6), other.sub(chance)).mul(0.06);
  const drop = down.div(max(high, 1e-3));
  const curtain = step(other, 0.45).mul(step(drop, chance.mul(1.3))).mul(wall);
  const cloth = mix(vec3(0.42, 0.37, 0.28), vec3(0.2, 0.25, 0.27), step(0.5, fract(chance.mul(7)))).mul(noise(vec2(along.mul(0.9), 0.3) as unknown as V2).g.mul(0.5).add(0.6));
  const lit = step(0.66, fract(other.mul(3.7).add(chance))).mul(nightfall).mul(wall);

  // Plaster and concrete have their own close-up detail; a paving slab on a roof or step uses the pavers.
  const layer = is(KIND.concrete).mul(number('concrete')).add(is(KIND.paving).mul(number('paving'))).add(is(KIND.roof).add(is(KIND.kerb)).mul(number('concrete'))) as unknown as F;
  const textured = is(KIND.plaster).add(is(KIND.concrete)).add(is(KIND.kerb)).add(is(KIND.paving)).add(is(KIND.roof)).add(is(KIND.brick)) as unknown as F;
  const near = detail(at.div(METRES.plaster) as unknown as V2, layer);

  // How badly a place has been looked after. It changes slowly, so some walls are nearly clean and others are not.
  const age = smoothstep(0.38, 0.66, noise(p.xz.div(97) as unknown as V2).r), hurt = damage(at.div(3.1) as unknown as V2);
  // Paint lost near the ground, where damp rises. On kerbs: from knocks and tyres.
  const flakes = hurt.z.add(cloud.r.sub(0.5).mul(0.5));
  const peel = smoothstep(0.6, 0.63, flakes.add(age.mul(0.16)).sub(p.y.mul(0.24))).mul(is(KIND.plaster)).mul(wall).mul(moving ? 0 : 1) as unknown as F;
  const chip = smoothstep(0.5, 0.54, hurt.z.mul(0.75).add(blotch.r.mul(0.35)).add(smoothstep(0.1, 0.15, p.y).mul(0.05))).mul(is(KIND.kerb)) as unknown as F;

  m.colorNode = Fn(() => {
    const c = paint.rgb.mul(mix(vec3(1), near.color, textured)).toVar();
    const plaster = is(KIND.plaster), concrete = is(KIND.concrete), glass = is(KIND.glass), metal = is(KIND.metal), wood = is(KIND.wood), roof = is(KIND.roof), leaf = is(KIND.leaf), paving = is(KIND.paving);
    const brick = is(KIND.brick), rough = plaster.add(concrete).add(brick).min(1);
    // Brickwork: courses of 7.6 cm, every second one moved by half a brick. No two bricks were fired alike.
    const course = floor(at.y.div(0.076)), lay = at.x.add(fract(course.mul(0.5)).mul(0.23)) as unknown as F;
    const fired = hash(floor(lay.div(0.23)).add(course.mul(127)).add(6000)) as unknown as F, sharp = smoothstep(0.12, 0.03, fwidth(at.y)) as unknown as F;
    const joint = seam(lay, 0.23, 0.011).max(seam(at.y as unknown as F, 0.076, 0.011)) as unknown as F;
    const burnt = mix(paint.rgb, vec3(0.3, 0.17, 0.115), 0.45).mul(mix(float(1), fired.mul(0.5).add(0.75), sharp));
    c.assign(mix(c, mix(burnt, vec3(0.4, 0.35, 0.28), joint.mul(0.8)).mul(near.color), brick));
    if (!moving) {
      // Repaired plaster: hand-made rectangles in a tone that does not quite match.
      const spot = vec2(at.x.div(5.7), at.y.div(3.3)), which = hash(floor(spot.x).add(floor(spot.y).mul(71)).add(floor(seed.mul(9)).mul(17)).add(2000)) as unknown as F, size = hash(which.mul(7717)) as unknown as F;
      const fx = fract(spot.x).sub(0.5).abs().mul(5.7), fy = fract(spot.y).sub(0.5).abs().mul(3.3), wobble = blotch.r.sub(0.5).mul(0.35).add(grain.g.sub(0.5).mul(0.06));
      const inset = min(size.mul(1.3).add(0.4).sub(fx), which.mul(4).add(0.35).sub(fy)).add(wobble), mended = step(which, age.mul(0.13).add(0.03)).mul(plaster).mul(wall).mul(step(4, wide));
      c.assign(mix(c, mix(c, vec3(0.42, 0.4, 0.36), 0.42).mul(size.mul(0.2).add(0.86)), smoothstep(0, 0.03, inset).mul(mended)));
      c.mulAssign(smoothstep(0.035, 0.0, inset.abs()).mul(mended).mul(0.16).oneMinus());
      // Hairline cracks on neglected walls only.
      c.mulAssign(hurt.y.mul(smoothstep(0.45, 0.6, cloud.r)).mul(rough).mul(wall).mul(age.mul(0.4).add(0.08)).oneMinus());
      // Below an air conditioner or a leaking pipe: one narrow dark run with a rusty middle.
      const col = floor(at.x.div(3.7)), leak = hash(col.add(floor(p.y.div(3.3)).mul(43)).add(floor(n.x.mul(3).add(n.z.mul(7))).mul(311)).add(3000)) as unknown as F, bend = blotch.r.sub(0.5).mul(0.22);
      const off = at.x.sub(col.add(0.5).mul(3.7)).add(leak.sub(0.06).mul(12)).add(bend).abs(), fall = fract(p.y.div(3.3)).mul(3.3);
      const drip = smoothstep(run.g.mul(0.16).add(0.08), 0.01, off).mul(smoothstep(2.75, 2.55, fall)).mul(smoothstep(-0.4, 2.5, fall)).mul(step(leak, 0.12)).mul(rough).mul(wall).mul(step(3, wide));
      c.assign(mix(c, c.mul(vec3(0.42, 0.37, 0.3)), drip.mul(0.75)));
      c.assign(mix(c, vec3(0.2, 0.1, 0.045), drip.mul(smoothstep(0.06, 0, off)).mul(0.3)));
      // Bare cement where paint has come off, with a pale lip of old paint around it, and a damp band at the foot.
      c.assign(mix(c, vec3(0.3, 0.275, 0.235).mul(near.color).mul(blotch.r.mul(0.35).add(0.8)), peel.mul(0.88)));
      c.mulAssign(smoothstep(0.55, 0.6, flakes.add(age.mul(0.16)).sub(p.y.mul(0.24))).mul(peel.oneMinus()).mul(plaster).mul(wall).mul(0.14).add(1));
      c.mulAssign(smoothstep(cloud.r.mul(0.9).add(0.1), 0, p.y).mul(plaster).mul(wall).mul(age).mul(0.32).oneMinus());
      // Kerbs: chipped paint, black rubber on the upper edge, sand at the foot.
      const kerb = is(KIND.kerb);
      c.assign(mix(c, vec3(0.31, 0.295, 0.265).mul(near.color), chip.mul(0.92)));
      c.mulAssign(smoothstep(0.56, 0.72, run.r.add(blotch.r.mul(0.2))).mul(smoothstep(0.05, 0.13, p.y)).mul(kerb).mul(0.45).oneMinus());
      c.assign(mix(c, DUST, smoothstep(blotch.r.mul(0.13).add(0.03), 0, p.y).mul(0.75).add(blotch.g.mul(0.2)).mul(kerb).min(1)));
    }
    // Uneven paint, then darker water marks that start under each ledge and thin out below it.
    c.mulAssign(cloud.r.sub(0.5).mul(0.2).add(blotch.r.sub(0.5).mul(0.1)).add(grain.g.sub(0.5).mul(0.09)).mul(kind.min(1)).add(1));
    const tall = smoothstep(0.7, 2, high).mul(wall);
    const under = down.div(1.1).negate().exp().mul(0.75).add(down.div(5).negate().exp().mul(0.35));
    const streak = smoothstep(0.42, 0.8, run.r.add(grain.g.sub(0.5).mul(0.12))).mul(under).mul(tall).mul(rough);
    c.mulAssign(mix(vec3(1), vec3(0.42, 0.39, 0.34), streak.mul(age.mul(0.45).add(0.5))));
    // Rust or damp in a few places only.
    c.mulAssign(mix(vec3(1), vec3(0.76, 0.66, 0.53), smoothstep(0.68, 0.9, cloud.r).mul(blotch.r).mul(rough).mul(0.7)));
    // Concrete is cast in panels of 2.4 x 1.2 m.
    const slab = seam(at.x as F, 2.4, 0.025).max(seam(at.y as F, 1.2, 0.02)).mul(concrete).mul(step(2.2, wide)).mul(step(1.6, high));
    c.mulAssign(slab.mul(0.42).oneMinus());
    c.mulAssign((hash(floor(at.x.div(2.4).add(0.5)).add(floor(at.y.div(1.2).add(0.5)).mul(57)).add(500)) as unknown as F).sub(0.5).mul(0.11).mul(concrete).add(1));
    // Roofs: patches of sealant and dust that collects in low places.
    const patch = hash(floor(p.x.div(3.7)).add(floor(p.z.div(2.9)).mul(37)).add(900)) as unknown as F;
    c.mulAssign(patch.sub(0.5).mul(0.16).add(blotch.r.sub(0.5).mul(0.3)).mul(roof).add(1));
    c.mulAssign(seam(p.x, 0.6, 0.02).max(seam(p.z, 0.6, 0.02)).mul(0.35).mul(paving.mul(flat)).oneMinus());
    c.mulAssign(run.g.sub(0.5).mul(0.7).mul(wood).add(1));
    c.mulAssign(run.r.sub(0.5).mul(0.22).mul(metal).add(1));
    c.mulAssign(grain.g.sub(0.5).mul(1.3).add(blotch.r.sub(0.5).mul(0.8)).mul(leaf).add(1));
    // Dust: thrown up from the ground, and lying on everything that is flat.
    const dust = smoothstep(cloud.r.mul(1.1).add(0.5), 0, p.y).mul(0.55).mul(wall).add(blotch.r.mul(0.3).mul(flat).mul(step(0, n.y))).mul(rough.add(metal.mul(0.4)).min(1)).mul(moving ? 0.35 : 1);
    c.assign(mix(c, DUST, dust));
    const inside = mix(paint.rgb.mul(0.45), cloth, curtain).mul(smoothstep(0, 0.3, drop).mul(0.45).add(0.55));
    c.assign(mix(c, mix(inside, vec3(0.3, 0.3, 0.29), frame), glass));
    return vec4(c, 1);
  })();

  m.emissiveNode = Fn(() => {
    const glass = is(KIND.glass).mul(frame.oneMinus());
    const lamp = mix(vec3(1, 0.72, 0.38), vec3(0.8, 0.9, 1), step(0.6, chance)).mul(curtain.mul(-0.5).add(1)).mul(smoothstep(0, 0.6, drop).mul(-0.35).add(1));
    return lamp.mul(lit).mul(glass);
  })();
  m.roughnessNode = mix(mix(mix(float(0.62).add(grain.g.mul(0.2)), near.rough, textured), 0.42, is(KIND.metal)), 0.1, is(KIND.glass).mul(frame.oneMinus())); // sky.ts mirrors the sky in smooth surfaces.
  m.metalnessNode = is(KIND.metal).mul(0.35);

  // Bumps: the slope of the noise, turned into the plane of the wall.
  const slope = near.slope.mul(textured).mul(0.7).add(grain.zw.sub(0.5).mul(is(KIND.wood).mul(0.4).add(is(KIND.leaf).mul(1.6)))) as unknown as V2;
  const side = mix(vec3(n.z, 0, n.x.negate()), vec3(1, 0, 0), flat), upward = mix(vec3(0, 1, 0), vec3(0, 0, 1), flat);
  if (!moving) {
    const world = normalWorldGeometry.add(side.mul(slope.x)).add(upward.mul(slope.y)).add(tilt.mul(is(KIND.glass))).normalize();
    m.normalNode = (cameraViewMatrix as unknown as { mul(v: unknown): V4 }).mul(vec4(world, 0)).xyz.normalize();
  }
  return m;
}

/**
 * Ground, roads and paths, with a shader for each kind. `below` is the number of layers above this one: all layers are at
 * the same height, so lower ones are pushed back a little in the depth buffer and only what is visible gets shaded.
 * `lane` holds metres along the road, metres from its middle, half its width, and how visible its paint is. */
export function makeGround(kind: Kind, below: number) {
  const m = new MeshStandardNodeMaterial({ polygonOffset: below > 0, polygonOffsetFactor: below, polygonOffsetUnits: below * 24 });
  const paint = attribute<'vec4'>('color', 'vec4'), lane = attribute<'vec4'>('lane', 'vec4');
  const at = positionWorld.xz as unknown as V2, road = kind === KIND.asphalt;
  const cloud = noise(at.div(23)), blotch = noise(at.yx.div(5.1) as unknown as V2), grain = noise(at.mul(0.83)), fine = noise(at.mul(3.1));
  const along = lane.x, across = lane.y, half = lane.z, edge = half.sub(across.abs());

  // Each material is read twice at different sizes and angles, so that no repeat shows.
  const grass = kind === KIND.turf || kind === KIND.soil ? turf(at, paint.rgb as unknown as V3) : null;
  const layer: F = kind === KIND.turf ? mix(float(number('turf')), number('soil'), step(0.5, smoothstep(0.35, 0.6, grass!.bare.add(blotch.g.sub(0.5).mul(0.5))))) as unknown as F
    : float(number(road ? 'asphalt' : kind === KIND.path ? 'paving' : 'soil')) as unknown as F;
  const turned = vec2(at.x.mul(0.8).sub(at.y.mul(0.6)), at.x.mul(0.6).add(at.y.mul(0.8))) as unknown as V2;
  const close = detail(at.div(1.6) as unknown as V2, layer), wider = detail(turned.div(4.3) as unknown as V2, layer);
  const mingled = mix(close.color, wider.color, 0.38) as unknown as V3;

  const age = smoothstep(0.36, 0.64, noise(at.div(131)).r), hurt = damage(at.div(4.6) as unknown as V2), long = damage(turned.div(13) as unknown as V2).y;
  const isRoad = step(0.01, half), side = across.sign().mul(0.5).add(0.5);

  m.colorNode = Fn(() => {
    const speck = grain.g.sub(0.5).mul(0.3).add(fine.g.sub(0.5).mul(0.2));
    const c = vec3(0).toVar();
    if (grass) {
      const soilColor = paint.rgb.mul(cloud.r.mul(0.35).add(blotch.r.mul(0.3)).add(speck.mul(0.35)).add(0.68));
      // Grass creeps in from both sides of the bare strip along a road.
      const creep = float(kind === KIND.soil ? 1 : 0).mul(step(0.01, half)).mul(step(edge, blotch.r.mul(0.75).add(grain.g.mul(0.3)).sub(0.22)));
      c.assign(mix(soilColor, grass.color.mul(speck.mul(0.7).add(1)), kind === KIND.turf ? 1 : creep));
    }

    // Asphalt: grey stones, worn wheel tracks, repairs, cracks, oil, and sand along the edges.
    if (road) {
      const a = paint.rgb.mul(cloud.r.mul(0.35).add(0.75)).mul(speck.mul(0.75).add(1)).toVar();
      const track = smoothstep(0.75, 0.1, across.abs().sub(half.mul(0.5)).abs().sub(0.75).abs()).mul(step(2.4, half));
      a.mulAssign(track.mul(0.1).add(1));
      const cell = floor(along.div(6.5)), luck = hash(cell.add(floor(half.mul(31))).add(300)) as unknown as F, place = hash(luck.mul(5113)) as unknown as F;
      const px = fract(along.div(6.5)).mul(6.5).sub(place.mul(2.5).add(2)).abs().sub(luck.mul(2).add(0.7)), py = across.sub(place.sub(0.5).mul(half)).abs().sub(place.mul(0.5).add(0.5));
      const box = max(px, py), repair = step(luck, age.mul(0.3).add(0.06)).mul(isRoad), soften = max(fwidth(across).mul(1.5), 0.03);
      a.mulAssign(mix(float(1), 0.72, smoothstep(soften, 0, box).mul(repair)));
      a.mulAssign(mix(float(1), 0.7, smoothstep(soften.add(0.05), 0.02, box.abs()).mul(repair)));
      // A few long cracks almost anywhere, some of them sealed with tar; crazed nets only where the road has given way.
      a.mulAssign(long.mul(smoothstep(0.42, 0.55, cloud.r)).mul(age.mul(0.35).add(0.25)).oneMinus());
      a.mulAssign(smoothstep(0.02, 0.012, noise(turned.div(31) as unknown as V2).r.sub(0.47).abs().mul(3)).mul(smoothstep(0.6, 0.7, cloud.r)).mul(0.3).mul(isRoad).oneMinus());
      const broken = smoothstep(0.56, 0.68, blotch.r.mul(0.55).add(cloud.r.mul(0.5)).add(track.mul(0.05)).add(age.mul(0.1)).sub(0.04)).mul(isRoad);
      a.mulAssign(hurt.x.mul(broken).mul(0.6).oneMinus());
      a.assign(mix(a, DUST.mul(0.75), broken.mul(smoothstep(0.64, 0.8, hurt.z)).mul(0.38)));
      // Skid marks: pairs of dark lines, rare, that fade at both ends.
      const reach = floor(along.div(38)), braked = hash(reach.add(floor(half.mul(17))).add(5000)) as unknown as F, s = fract(along.div(38)).mul(38), swerve = braked.sub(0.17).mul(3).mul(half).add(s.mul(s).mul(0.0009));
      const skid = smoothstep(0.13, 0.05, across.sub(swerve).abs().sub(0.72).abs().add(grain.g.mul(0.05))).mul(smoothstep(4, 10, s)).mul(smoothstep(26, 15, s)).mul(step(braked, 0.34)).mul(step(2.4, half));
      a.mulAssign(skid.mul(blotch.r.mul(0.35).add(0.2)).oneMinus());
      // Oil drips: many where cars stand, few on the road.
      const drop0 = at.div(2.3), id = floor(drop0), oily = hash(id.x.add(id.y.mul(97)).add(7000)) as unknown as F, spill = drop0.sub(id).sub(vec2(oily.mul(37).fract().mul(0.4).add(0.3), oily.mul(91).fract().mul(0.4).add(0.3))).length().mul(2.3).add(blotch.g.sub(0.5).mul(0.16)).add(grain.g.sub(0.5).mul(0.12));
      a.mulAssign(smoothstep(oily.mul(53).fract().mul(0.32).add(0.1), 0.02, spill).mul(step(oily, mix(float(0.22), 0.035, isRoad))).mul(0.5).oneMinus());
      // Sand: long tongues that the wind has laid against the kerb, wide in some places and absent in others.
      const drift = noise(vec2(along.div(47), side.mul(0.37).add(half.mul(0.13))) as unknown as V2).r, tongue = drift.sub(0.4).mul(4.2).add(blotch.r.sub(0.5).mul(1.1)).add(0.25).clamp(0.05, 1.3);
      const sand = smoothstep(tongue, tongue.mul(0.2), edge.add(grain.g.sub(0.5).mul(0.35))).mul(isRoad);
      a.assign(mix(a, DUST.mul(speck.mul(0.5).add(1)), sand.mul(0.8)));
      // Paint, half worn away by tyres.
      const worn = smoothstep(0.68, 0.4, grain.g.mul(0.55).add(blotch.r.mul(0.55)).add(track.mul(0.1)).add(age.mul(0.14))).mul(lane.w).mul(sand.oneMinus()).mul(smoothstep(0, soften, box).mul(repair).add(repair.oneMinus()));
      const dash = smoothstep(0, 0.06, fract(along.div(7.5)).mul(7.5)).mul(smoothstep(3.06, 3, fract(along.div(7.5)).mul(7.5)));
      a.assign(mix(a, vec3(0.5, 0.49, 0.45), rim(across.abs(), 0.065).mul(dash).mul(worn).mul(0.85).mul(step(2.9, half))));
      a.assign(mix(a, vec3(0.42, 0.35, 0.17), rim(edge.sub(0.32).abs(), 0.06).mul(worn).mul(0.65).mul(step(2.9, half))));
      c.assign(a);
    }

    // Footpaths: concrete pavers with sand in the joints and grass creeping in from the sides.
    if (kind === KIND.path) {
      const slabs = seam(along, 0.5, 0.022).max(seam(across.add(0.25), 0.5, 0.022)), one = hash(floor(along.mul(2).add(0.5)).add(floor(across.mul(2).add(1)).mul(911)).add(4000)) as unknown as F;
      const pave = paint.rgb.mul(one.sub(0.5).mul(0.17).mul(smoothstep(0.4, 0.05, fwidth(along))).add(1)).mul(cloud.r.mul(0.25).add(0.82)).mul(speck.mul(0.4).add(1)).mul(slabs.mul(0.4).oneMinus()).toVar();
      pave.assign(mix(pave, vec3(0.32, 0.26, 0.15), smoothstep(blotch.r.mul(0.34), 0, edge).mul(0.8)));
      c.assign(pave);
    }
    if (kind === KIND.court) c.assign(paint.rgb.mul(cloud.r.mul(0.3).add(blotch.r.mul(0.22)).add(0.76)).mul(speck.mul(0.45).add(1)));
    c.mulAssign(mingled);
    return vec4(c, 1);
  })();
  const slope = close.slope.add(wider.slope.mul(0.6)).mul(-0.8) as unknown as V2;
  m.normalNode = (cameraViewMatrix as unknown as { mul(v: unknown): V4 }).mul(vec4(slope.x.negate(), 1, slope.y.negate(), 0)).xyz.normalize();
  // Tyres polish the road a little.
  m.roughnessNode = road ? close.rough.sub(blotch.r.mul(0.12)) : close.rough;
  return m;
}

/** Adds `panel`: for each vertex, metres to the left, right, top and bottom edges of its flat piece. Needs an index. */
export function measure(g: BufferGeometry) {
  const position = g.getAttribute('position'), normal = g.getAttribute('normal'), index = g.index!, n = position.count;
  const parent = Uint32Array.from({ length: n }, (_, i) => i);
  const find = (i: number) => { while (parent[i] !== i) i = parent[i] = parent[parent[i]]; return i; };
  for (let i = 0; i < index.count; i += 3) {
    const a = find(index.getX(i)), b = find(index.getX(i + 1));
    parent[b] = a;
    parent[find(index.getX(i + 2))] = a;
  }
  const box = new Map<number, number[]>(), out = new Float32Array(n * 4);
  // Along the wall for upright pieces, which all share one direction; x and z for flat ones.
  const where = (i: number): [number, number] => {
    const nx = normal.getX(i), ny = normal.getY(i), nz = normal.getZ(i), x = position.getX(i), z = position.getZ(i);
    return Math.abs(ny) > 0.7 ? [x, z] : [(x * nz - z * nx) / (Math.hypot(nx, nz) || 1), position.getY(i)];
  };
  for (let i = 0; i < n; i++) {
    const [a, b] = where(i), k = find(i), r = box.get(k);
    if (!r) box.set(k, [a, a, b, b]);
    else { r[0] = Math.min(r[0], a); r[1] = Math.max(r[1], a); r[2] = Math.min(r[2], b); r[3] = Math.max(r[3], b); }
  }
  for (let i = 0; i < n; i++) {
    const [a, b] = where(i), r = box.get(find(i))!;
    out.set([a - r[0], r[1] - a, r[3] - b, b - r[2]], i * 4);
  }
  g.setAttribute('panel', new BufferAttribute(out, 4));
  // The same number for a whole piece, so that every window differs.
  const color = g.getAttribute('color');
  if (color.itemSize === 4) for (let i = 0; i < n; i++) { const k = find(i); color.setW(i, Math.floor(color.getW(i)) + 0.05 + 0.9 * ((k * 0.61803) % 1)); }
  return g;
}

/** Shared by all buildings, walls and other things that stand still, so it compiles once and merges well. */
export const facade = makeFacade(false);
/** The same surfaces for things that move, such as buses. */
export const bodywork = makeFacade(true);
