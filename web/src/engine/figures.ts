/**
 * The shapes in life.ts: students, birds, cats, a bus and parked motorbikes. All are built from simple solids.
 * People, birds and cats are drawn with instancing: one draw call each. Limbs are bent in the vertex shader.
 */
import {
  BoxGeometry, BufferAttribute, BufferGeometry, CapsuleGeometry, Color, ConeGeometry, CylinderGeometry, DoubleSide, DynamicDrawUsage, InstancedBufferAttribute,
  InstancedBufferGeometry, InstancedInterleavedBuffer, InterleavedBufferAttribute, Mesh, MeshStandardNodeMaterial, type Node, Quaternion, SphereGeometry, TorusGeometry, Vector3,
} from 'three/webgpu';
import {
  abs, attribute, cameraPosition, cameraViewMatrix, cos, float, floor, Fn, fract, max, mix, modelWorldMatrix, normalGeometry, positionGeometry, positionWorld, screenCoordinate, sign, sin, smoothstep,
  step, time, uniform, varying, vec2, vec3, vec4,
} from 'three/tsl';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { JOINT, LIMB, SLOT, WEARS } from './body';
import { bodywork, facade, KIND, type Kind, measure, noise } from './surfaces';

type F = Node<'float'>;
type V3 = Node<'vec3'>;
type V4 = Node<'vec4'>;

/** Turns a point or normal round the X axis. Positive angles swing something that hangs down forwards, towards -Z. */
const swing = (v: V3, angle: F): V3 => vec3(v.x, v.y.mul(cos(angle)).sub(v.z.mul(sin(angle))), v.y.mul(sin(angle)).add(v.z.mul(cos(angle)))) as unknown as V3;
/** Heading in radians clockwise from north, as everywhere in the app. */
const face = (v: V3, heading: F): V3 => vec3(v.x.mul(cos(heading)).sub(v.z.mul(sin(heading))), v.y, v.x.mul(sin(heading)).add(v.z.mul(cos(heading)))) as unknown as V3;
const inView = (n: V3) => (cameraViewMatrix as unknown as { mul(v: unknown): V4 }).mul(vec4(n, 0)).xyz.normalize();
/** Hides a share of the pixels in a fine pattern. Unlike transparency it needs no sorting. */
const dither = (amount: F) => fract(fract(screenCoordinate.x.mul(0.06711056).add(screenCoordinate.y.mul(0.00583715))).mul(52.9829189)).lessThan(amount);
/** Things right in front of the camera dissolve, so that they never fill the picture. */
const clearView = () => smoothstep(0.7, 1.7, (positionWorld as V3).sub(cameraPosition).length()) as unknown as F;

/** One buffer for all values of an instance, because WebGPU allows only eight buffers. */
function packed(g: InstancedBufferGeometry, count: number, names: string[], moving: boolean) {
  const data = new Float32Array(count * names.length * 4), buffer = new InstancedInterleavedBuffer(data, names.length * 4);
  if (moving) buffer.setUsage(DynamicDrawUsage);
  names.forEach((n, i) => g.setAttribute(n, new InterleavedBufferAttribute(buffer, 4, i * 4) as unknown as BufferAttribute));
  return { data, stride: names.length * 4, changed() { buffer.needsUpdate = true; } };
}

// ---- People ----------------------------------------------------------------------------------------------------------

/** Values per person and frame. `sit` is 1 on a bench; `fade` goes from 0 (gone) to 1. */
export interface Pose {
  x: number; y: number; heading: number; height: number; phase: number; pace: number; sit: number; fade: number;
  /** 0 walking to 1 running. */ run?: number;
  /** Bent legs on a bicycle: left hip, left knee, right hip, right knee. */ ride?: [number, number, number, number];
  /** Height of the floor. */ z?: number;
  /** For those who do not ride: shoulders pushed to the right and backwards in metres, and the head turned right in radians. */ nudge?: [number, number, number];
}
export interface Look { wears: number; top: string; bottom: string; skin: string; scarf: string; bag: string; shoes: string }

/** People drawn together. The body comes from body.ts; a finer one is used near the camera. */
export function makePeople(count: number, body: BufferGeometry) {
  const g = new InstancedBufferGeometry();
  for (const n of ['position', 'normal', 'limb', 'wear']) g.setAttribute(n, body.getAttribute(n));
  g.setIndex(body.index);
  g.instanceCount = count;
  const now = packed(g, count, ['at', 'act', 'more', 'cycle'], true), fixed = packed(g, count, ['wear0', 'wear1', 'wear2', 'wear3', 'wear4', 'wear5'], true);
  const a4 = (n: string) => attribute<'vec4'>(n, 'vec4') as unknown as V4;
  const at = a4('at'), act = a4('act'), more = a4('more'), cycle = a4('cycle'), top = a4('wear0'), bottom = a4('wear1'), skin = a4('wear2'), scarf = a4('wear3'), bag = a4('wear4'), shoe = a4('wear5');
  const limb = a4('limb'), wear = attribute<'vec2'>('wear', 'vec2') as unknown as Node<'vec2'>, show = wear.y;
  const phase = act.x, pace = act.y, sit = act.z, fade = act.w, run = more.x, ride = more.y, still = pace.oneMinus();
  const is = (k: number) => step(abs(limb.x.sub(k)), 0.5) as unknown as F;
  const legL = is(LIMB.legL), legR = is(LIMB.legR), armL = is(LIMB.armL), armR = is(LIMB.armR), skirt = is(LIMB.skirt), tail = is(LIMB.tail);
  const J = JOINT, elbow = J.shoulder - Math.cos(J.spread) * J.elbow;

  /** Bends a point of the body, or a normal, into the pose of its owner. */
  const pose = (point: boolean) => Fn(() => {
    const p = vec3((point ? positionGeometry : normalGeometry) as unknown as V3).toVar(), rest = positionGeometry;
    const leg = legL.add(legR).toVar(), arm = armL.add(armR).toVar(), side = legL.add(armL).mul(2).sub(1).toVar();
    const turnAt = (y: number, angle: F) => {
      if (point) p.y.subAssign(y);
      p.assign(swing(p as unknown as V3, angle));
      if (point) p.y.addAssign(y);
    };
    // Loose trousers are tucked in under a long shirt.
    if (point) {
      const tucked = step(abs(wear.x.sub(SLOT.bottom)), 0.5).mul(step(0.5, fract(top.w.div(2)).mul(2))).mul(smoothstep(0.66, 0.84, rest.y)).mul(0.26).oneMinus();
      p.x.mulAssign(tucked); p.z.mulAssign(tucked);
    }
    const s = sin(phase).toVar(), c = cos(phase).mul(side).toVar(), reach = mix(float(0.33), 0.66, run);
    // Legs: the knee folds while the leg swings forward, and the foot stays flat while it carries the body.
    const stride = side.mul(s).mul(reach).mul(pace), fold = max(cos(phase.add(0.32)).mul(side), 0).pow(1.25).mul(mix(float(0.98), 1.65, run)).add(0.09).mul(pace);
    const hip = mix(stride.add(run.mul(0.12)).add(sit.mul(1.48)), mix(cycle.z, cycle.x, legL), ride), knee = mix(fold.add(sit.mul(1.46)).add(0.03), mix(cycle.w, cycle.y, legL), ride);
    const planted = smoothstep(0.25, -0.25, c), back = smoothstep(0.35, 1, side.negate().mul(s));
    const ankle = mix(mix(float(0.1), hip.sub(knee).negate().mul(back.mul(0.75).oneMinus()), planted).mul(pace), hip.sub(knee).negate().mul(0.85), ride);
    // Arms swing against the legs. Standing people move their hands when they talk.
    const talk = max(sin(phase.mul(1.7).add(side)).mul(sin(phase.mul(0.61))), 0).mul(still).mul(bottom.w).mul(ride.oneMinus());
    const shoulder = mix(side.negate().mul(s).mul(mix(float(0.32), 0.62, run)).mul(pace).add(0.02).sub(run.mul(0.1)).add(sit.mul(0.42)).add(talk.mul(0.45)), 0.72, ride);
    const forearm = mix(pace.mul(0.16).add(side.negate().mul(s).mul(0.12).mul(pace)).add(0.16).add(run.mul(1.15)).add(sit.mul(0.8)).add(talk.mul(1.15)), 0.87, ride);

    turnAt(J.ankle, leg.mul(limb.w).mul(ankle) as unknown as F);
    turnAt(J.knee, leg.mul(limb.z).mul(knee).negate() as unknown as F);
    turnAt(elbow, arm.mul(limb.z).mul(forearm) as unknown as F);
    // Bring the arms down from the pose they were modelled in.
    const down = side.mul(arm).mul(limb.y).mul(mix(float(J.spread - 0.13), J.spread - 0.2, run)), px = p.x.add(point ? side.mul(J.shoulderX) : 0), py = p.y.sub(point ? J.shoulder : 0);
    const nx = px.mul(cos(down)).sub(py.mul(sin(down))).toVar(), ny = px.mul(sin(down)).add(py.mul(cos(down))).toVar();
    p.x.assign(mix(p.x, nx.sub(point ? side.mul(J.shoulderX) : 0), arm));
    p.y.assign(mix(p.y, ny.add(point ? J.shoulder : 0), arm));
    turnAt(J.shoulder, arm.mul(limb.y).mul(shoulder) as unknown as F);
    // A long shirt follows both thighs.
    const cloth = sit.mul(1.32).sub(smoothstep(-0.13, 0.13, rest.z).mul(2).sub(1).mul(abs(s)).mul(0.33).mul(pace)).add(s.mul(rest.x).mul(-0.8).mul(pace));
    turnAt(J.hip, leg.mul(limb.y).mul(hip).add(skirt.mul(limb.y).mul(cloth)) as unknown as F);
    turnAt(1.42, tail.mul(limb.y).mul(abs(s).mul(0.1).mul(pace).add(0.02)).negate() as unknown as F);

    // Hips and shoulders turn against each other, and the upper body leans.
    const high = max(smoothstep(0.96, 1.2, rest.y).mul(leg.oneMinus()), arm), twist = mix(float(0.07), -0.1, high).mul(s).mul(pace);
    p.assign(face(p as unknown as V3, twist as unknown as F));
    const lean = high.mul(run.mul(0.17).mul(pace).add(pace.mul(0.025)).add(ride.mul(0.5)).sub(sit.mul(0.06)));
    turnAt(0.96, lean.negate() as unknown as F);
    // The head turns to look at someone, and a bump pushes the upper body.
    const free = ride.oneMinus();
    p.assign(face(p as unknown as V3, smoothstep(1.47, 1.57, rest.y).mul(arm.oneMinus()).mul(cycle.z).mul(free) as unknown as F));
    if (point) {
      const pushed = smoothstep(0.5, 1.5, rest.y).max(arm).mul(free);
      p.x.addAssign(cycle.x.mul(pushed));
      p.z.addAssign(cycle.y.mul(pushed));
      const swayed = sin(phase.mul(0.5)).mul(0.016).mul(p.y).mul(still).mul(sit.oneMinus()).mul(ride.oneMinus());
      p.x.addAssign(swayed.add(cos(phase).mul(0.014).mul(pace).mul(smoothstep(0.2, 0.9, rest.y))));
      // The body sinks when the legs are apart, so that the feet keep touching the ground.
      p.y.subAssign(cos(reach.mul(s).mul(pace)).oneMinus().mul(0.78).mul(run.mul(0.75).oneMinus()).add(sit.mul(0.37)).add(run.mul(abs(s)).mul(0.03)).mul(ride.oneMinus()).sub(ride.mul(0.05)));
      p.z.addAssign(ride.mul(0.25));
      const worn = step(show, 0.5).add(step(0.5, fract(floor(top.w.div(max(show, 1))).div(2)).mul(2))).min(1);
      p.mulAssign(worn.mul(step(0.004, fade)).mul(at.w));
    }
    p.assign(face(p as unknown as V3, at.z as F));
    if (point) p.addAssign(vec3(at.x, more.z, at.y));
    return p;
  })() as unknown as V3;

  const m = new MeshStandardNodeMaterial();
  m.positionNode = pose(true);
  m.normalNode = varying(inView((modelWorldMatrix as unknown as { mul(v: unknown): V4 }).mul(vec4(pose(false), 0)).xyz as unknown as V3)).normalize();
  // Few values may pass from corners to pixels, so the colour is chosen before that.
  const own = (k: number) => step(abs(wear.x.sub(k)), 0.5) as unknown as F, tint = varying(skin.rgb.mul(own(SLOT.skin)).add(top.rgb.mul(own(SLOT.top))).add(bottom.rgb.mul(own(SLOT.bottom)))
    .add(vec3(0.02, 0.014, 0.011).mul(own(SLOT.hair))).add(scarf.rgb.mul(own(SLOT.scarf))).add(shoe.rgb.mul(own(SLOT.shoes))).add(bag.rgb.mul(own(SLOT.bag))) as unknown as V3) as unknown as V3;
  const extra = varying(vec3(wear.x, step(0.5, fract(floor(top.w.div(WEARS.beard)).div(2)).mul(2)), fade) as unknown as V3) as unknown as V3;
  const slot = (k: number) => step(abs(extra.x.sub(k)), 0.5) as unknown as F;
  const r = varying(positionGeometry as unknown as V3) as unknown as V3, a = abs(r.x), front = step(r.z, 0.02);
  const cloth = slot(SLOT.top).add(slot(SLOT.bottom)).add(slot(SLOT.scarf)).add(slot(SLOT.bag)).min(1) as unknown as F;
  m.colorNode = Fn(() => {
    // Skin is not one colour: redder on the cheeks, darker round the eyes and on the lips.
    const near = (x: number, y: number, w: number, h: number) => smoothstep(1.25, 0.6, a.sub(x).div(w).pow(2).add(r.y.sub(y).div(h).pow(2))).mul(front) as unknown as F;
    const face0 = tint.toVar(), beard = extra.y;
    face0.mulAssign(mix(vec3(1), vec3(1.07, 0.9, 0.86), near(0.043, 1.607, 0.022, 0.02).mul(0.6)));
    face0.mulAssign(near(0.031, 1.644, 0.022, 0.013).mul(0.35).oneMinus());
    face0.mulAssign(mix(vec3(1), vec3(0.78, 0.55, 0.52), near(0.0, 1.579, 0.019, 0.0075).mul(0.75)));
    const jaw = smoothstep(1.604, 1.588, r.y.sub(a.mul(0.45)).add(step(a, 0.026).mul(smoothstep(1.59, 1.598, r.y)).mul(-0.03))).mul(smoothstep(1.515, 1.54, r.y)).mul(smoothstep(0.03, 0.0, r.z)).mul(near(0, 1.579, 0.016, 0.007).oneMinus());
    face0.assign(mix(face0, vec3(0.03, 0.022, 0.018), jaw.mul(beard).mul(0.82)));
    face0.assign(mix(face0, vec3(0.022, 0.016, 0.013), near(0.031, 1.6645, 0.0185, 0.0042).mul(0.85)));
    face0.assign(mix(face0, vec3(0.42, 0.4, 0.37), near(0.031, 1.6435, 0.0125, 0.0046)));
    face0.assign(mix(face0, vec3(0.016, 0.01, 0.008), near(0.031, 1.6438, 0.0052, 0.0052)));
    const out = mix(tint, face0, slot(SLOT.skin)).toVar();
    // Cloth is lighter where it is worn and darker in the folds; dust gathers on shoes and hems.
    const weave = noise(vec2(r.x.add(r.z.mul(0.7)), r.y).mul(2.3) as unknown as Node<'vec2'>), wide = noise(vec2(r.x.sub(r.z), r.y.mul(0.8)).mul(0.55) as unknown as Node<'vec2'>);
    out.mulAssign(mix(float(1), wide.r.mul(0.3).add(weave.g.mul(0.22)).add(0.74), cloth));
    out.mulAssign(slot(SLOT.top).mul(smoothstep(0.0035, 0.0015, a.sub(0.014).abs())).mul(step(r.z, -0.03)).mul(step(0.92, r.y)).mul(0.3).oneMinus());
    out.assign(mix(out, vec3(0.3, 0.24, 0.17), smoothstep(0.24, 0.02, r.y).mul(0.3)));
    out.mulAssign(weave.g.sub(0.5).mul(0.7).mul(slot(SLOT.hair)).add(1));
    return vec4(out, 1);
  })();
  m.roughnessNode = float(0.92).sub(slot(SLOT.skin).mul(0.36)).sub(slot(SLOT.hair).mul(0.4)).sub(slot(SLOT.shoes).mul(0.35)).sub(slot(SLOT.bag).mul(0.15));
  m.maskNode = dither(extra.z.mul(clearView()) as unknown as F);
  const mesh = new Mesh(g, m);
  mesh.castShadow = mesh.receiveShadow = true;
  mesh.frustumCulled = false;
  const c = new Color();
  const colours = (look: Look, chatty: number) => {
    const out = new Float32Array(fixed.stride);
    [look.top, look.bottom, look.skin, look.scarf, look.bag, look.shoes].forEach((hex, k) => { c.set(hex); out.set([c.r, c.g, c.b], k * 4); });
    out[3] = look.wears;
    out[7] = chatty;
    return out;
  };
  return {
    mesh, colours,
    set(i: number, p: Pose, look: Float32Array) {
      now.data.set([p.x, -p.y, p.heading, p.height, p.phase, p.pace, p.sit, p.fade, p.run ?? 0, p.ride ? 1 : 0, p.z ?? 0, 0, ...(p.ride ?? p.nudge ?? [0, 0, 0]), 0].slice(0, now.stride), i * now.stride);
      fixed.data.set(look, i * fixed.stride);
    },
    show(n: number) { g.instanceCount = n; mesh.visible = n > 0; now.changed(); fixed.changed(); },
  };
}

// ---- Birds -----------------------------------------------------------------------------------------------------------

export interface Bird { x: number; y: number; z: number; radius: number; speed: number; phase: number; span: number; flap: number }

/** Kites that circle on warm air and crows that flap. The whole flight is computed in the shader. */
export function makeBirds(birds: Bird[], frozen: boolean) {
  const g = new InstancedBufferGeometry();
  // Span 1, nose towards -Z: body, forked tail, and two wings of two pieces each.
  const v: number[] = [], tri = (...p: number[][]) => v.push(...p.flat());
  const nose = [0, 0, -0.2], back = [0, 0.02, 0.05], tail = [0, 0, 0.16];
  for (const s of [-1, 1]) {
    tri(nose, [s * 0.035, 0, -0.02], back); tri(back, [s * 0.035, 0, -0.02], tail);
    tri(tail, [s * 0.07, 0, 0.27], [0, 0, 0.23]); tri(tail, [s * 0.03, 0, 0.1], [s * 0.07, 0, 0.27]);
    tri([s * 0.02, 0.005, -0.09], [s * 0.26, 0.02, -0.12], [s * 0.24, 0.02, 0.03]); tri([s * 0.02, 0.005, -0.09], [s * 0.24, 0.02, 0.03], [s * 0.02, 0.005, 0.06]);
    tri([s * 0.26, 0.02, -0.12], [s * 0.5, 0.03, -0.02], [s * 0.24, 0.02, 0.03]);
  }
  g.setAttribute('position', new BufferAttribute(new Float32Array(v), 3));
  const put = (n: string, f: (b: Bird) => number[]) => g.setAttribute(n, new InstancedBufferAttribute(new Float32Array(birds.flatMap(f)), 4));
  put('home', b => [b.x, b.z, -b.y, b.radius]);
  put('fly', b => [b.speed, b.phase, b.span, b.flap]);
  g.instanceCount = birds.length;
  const home = attribute<'vec4'>('home', 'vec4') as unknown as V4, fly = attribute<'vec4'>('fly', 'vec4') as unknown as V4, clock = frozen ? uniform(0) : time;
  const m = new MeshStandardNodeMaterial({ side: DoubleSide, roughness: 1 });
  m.positionNode = Fn(() => {
    const angle = clock.mul(fly.x).add(fly.y), p = vec3(positionGeometry).toVar(), out = abs(p.x);
    // Flap for a while, then glide.
    const busy = smoothstep(-0.2, 0.4, sin(clock.mul(0.5).add(fly.y.mul(7)))).mul(fly.w).add(fly.w.mul(0.15));
    p.y.addAssign(out.mul(sin(clock.mul(fly.w.mul(6).add(5)).add(fly.y.mul(3)).sub(out.mul(2)))).mul(busy).mul(0.7).add(out.mul(0.12)));
    p.mulAssign(fly.z);
    // Lean into the turn.
    const lean = sign(fly.x).mul(-0.3), x = p.x.mul(cos(lean)).sub(p.y.mul(sin(lean))), y = p.x.mul(sin(lean)).add(p.y.mul(cos(lean)));
    const turned = face(vec3(x, y, p.z) as unknown as V3, angle.add(sign(fly.x).mul(Math.PI / 2)) as unknown as F);
    const wander = sin(clock.mul(0.07).add(fly.y.mul(5)));
    return turned.add(vec3(home.x.add(sin(angle).mul(home.w)).add(wander.mul(14)), home.y.add(sin(clock.mul(0.19).add(fly.y)).mul(3)), home.z.sub(cos(angle).mul(home.w))));
  })() as unknown as V3;
  m.normalNode = inView(vec3(0, 1, 0) as unknown as V3);
  m.colorNode = vec3(0.045, 0.034, 0.026);
  const mesh = new Mesh(g, m);
  mesh.frustumCulled = false;
  return mesh;
}

/** Marks what a piece of a cat belongs to: leg or tail, and colour. */
function bit(g: BufferGeometry, limb: number, slot: number, show: number, x = 0, y = 0, z = 0) {
  const out = g.index ? g.toNonIndexed() : g, n = out.getAttribute('position').count;
  if (out !== g) g.dispose();
  out.deleteAttribute('uv');
  out.setAttribute('bit', new BufferAttribute(Float32Array.from({ length: n * 3 }, (_, i) => [limb, slot, show][i % 3]), 3));
  return out.translate(x, y, z);
}

// ---- Cats ------------------------------------------------------------------------------------------------------------

/** A negative `sit` is the height of a jump. */
export function makeCats(count: number, coats: string[]) {
  const legs = [[-0.05, -0.14], [0.05, -0.14], [-0.05, 0.13], [0.05, 0.13]];
  const parts = [
    bit(new CapsuleGeometry(0.066, 0.25, 3, 9).rotateX(Math.PI / 2).scale(0.95, 1.05, 1), 0, 0, 0, 0, 0.215, 0),
    bit(new SphereGeometry(0.056, 10, 8).scale(1, 0.92, 1), 0, 0, 0, 0, 0.3, -0.225), bit(new SphereGeometry(0.026, 7, 5), 0, 1, 0, 0, 0.286, -0.272),
    bit(new ConeGeometry(0.021, 0.045, 4), 0, 0, 0, -0.031, 0.357, -0.218), bit(new ConeGeometry(0.021, 0.045, 4), 0, 0, 0, 0.031, 0.357, -0.218),
    bit(new SphereGeometry(0.009, 5, 4), 0, 2, 0, -0.022, 0.311, -0.272), bit(new SphereGeometry(0.009, 5, 4), 0, 2, 0, 0.022, 0.311, -0.272),
    bit(new CylinderGeometry(0.014, 0.02, 0.3, 6, 4).rotateX(0.75), 5, 0, 0, 0, 0.33, 0.29),
    ...legs.map(([x, z], i) => bit(new CylinderGeometry(0.023, 0.017, 0.2, 6), i + 1, i % 2 ? 0 : 1, 0, x, 0.1, z)),
  ], merged = mergeGeometries(parts), g = new InstancedBufferGeometry();
  parts.forEach(p => p.dispose());
  for (const n of ['position', 'normal', 'bit']) g.setAttribute(n, merged.getAttribute(n));
  g.instanceCount = count;
  const now = packed(g, count, ['at', 'act'], true), c = new Color();
  g.setAttribute('coat', new InstancedBufferAttribute(new Float32Array(coats.slice(0, count).flatMap(h => [...c.set(h).toArray(), 1])), 4));
  const at = attribute<'vec4'>('at', 'vec4') as unknown as V4, act = attribute<'vec4'>('act', 'vec4') as unknown as V4, coat = attribute<'vec4'>('coat', 'vec4') as unknown as V4;
  const part = attribute<'vec3'>('bit', 'vec3') as unknown as V3, sit = max(act.z, 0), hop = max(act.z.negate(), 0);
  const pose = (point: boolean) => Fn(() => {
    const p = vec3((point ? positionGeometry : normalGeometry) as unknown as V3).toVar(), k = part.x;
    const leg = step(0.5, k).mul(step(k, 4.5)), front = step(k, 2.5).mul(leg), tail = step(4.5, k);
    // Diagonal legs move together.
    const pair = step(abs(k.sub(2.5)), 1).mul(2).sub(1), angle = leg.mul(sin(act.x).mul(pair).mul(0.5).mul(act.y));
    if (point) p.y.subAssign(leg.mul(0.2));
    p.assign(swing(p as unknown as V3, angle as unknown as F));
    if (point) {
      p.y.addAssign(leg.mul(0.2));
      p.x.addAssign(tail.mul(sin(act.x.mul(0.35).add(p.z.mul(6))).mul(max(p.z.sub(0.17), 0)).mul(0.35)));
    }
    // Sitting tips the back down over folded hind legs; the front legs stay upright.
    const tipped = swing((point ? p.sub(vec3(0, 0.2, -0.14)) : p) as unknown as V3, sit.mul(-0.62).mul(front.oneMinus()) as unknown as F);
    p.assign(point ? tipped.add(vec3(0, 0.2, -0.14)) : tipped);
    if (point) { p.y.assign(max(p.y.add(sit.mul(front.oneMinus()).mul(0.025)), 0.012).add(hop)); p.mulAssign(at.w.mul(step(0.004, act.w))); }
    p.assign(face(p as unknown as V3, at.z as F));
    if (point) p.addAssign(vec3(at.x, 0, at.y));
    return p;
  })() as unknown as V3;
  const m = new MeshStandardNodeMaterial({ roughness: 0.95 });
  m.positionNode = pose(true);
  m.normalNode = varying(inView(pose(false))).normalize();
  const stripes = smoothstep(0.1, 0.7, sin((positionGeometry.z as F).mul(75).add(positionGeometry.y.mul(12)))).mul(0.35).oneMinus();
  m.colorNode = vec4(varying(mix(mix(coat.rgb.mul(stripes), vec3(0.62, 0.55, 0.46), step(0.5, part.y)), vec3(0.02, 0.025, 0.01), step(1.5, part.y)) as unknown as V3), 1);
  m.maskNode = dither(varying(act.w) as unknown as F);
  const mesh = new Mesh(g, m);
  mesh.castShadow = true;
  mesh.frustumCulled = false;
  return { mesh, set(i: number, p: Pose) { now.data.set([p.x, -p.y, p.heading, p.height, p.phase, p.pace, p.sit, p.fade], i * now.stride); }, changed: now.changed };
}

// ---- Vehicles, made of the same surfaces as the buildings ------------------------------------------------------------

function solid(g: BufferGeometry, hex: string, kind: Kind, x = 0, y = 0, z = 0) {
  const n = g.getAttribute('position').count, c = new Color(hex);
  if (!g.index) g.setIndex(Array.from({ length: n }, (_, i) => i));
  g.deleteAttribute('uv');
  g.setAttribute('color', new BufferAttribute(Float32Array.from({ length: n * 4 }, (_, i) => [c.r, c.g, c.b, kind + 0.5][i % 4]), 4));
  return measure(g.translate(x, y, z));
}
function rod(a: [number, number, number], b: [number, number, number], r: number, hex: string, kind: Kind = KIND.metal, sides = 6) {
  const from = new Vector3(...a), d = new Vector3(...b).sub(from), g = new CylinderGeometry(r, r, d.length(), sides);
  g.applyQuaternion(new Quaternion().setFromUnitVectors(new Vector3(0, 1, 0), d.clone().normalize()));
  const mid = from.addScaledVector(d, 0.5);
  return solid(g, hex, kind, mid.x, mid.y, mid.z);
}
function join(parts: BufferGeometry[]) {
  const g = mergeGeometries(parts);
  parts.forEach(p => p.dispose());
  return g;
}
const block = (w: number, h: number, d: number, hex: string, kind: Kind, x: number, y: number, z: number) => solid(new BoxGeometry(w, h, d), hex, kind, x, y, z);

export const BUS = { length: 8.6, width: 2.3, height: 2.95, front: -2.75, rear: 2.35 };
/** A plain campus coach without any name or logo. Faces -Z. */
export function makeBus(stripe: string): Mesh {
  const { length: L, width: W } = BUS, P: Kind = KIND.plain, cream = '#e4dfd0', dark = '#23262a', parts: BufferGeometry[] = [];
  const half = L / 2, z0 = -half, z1 = half;
  // Side view, from the front bumper over the roof to the back. Narrower layers round the edges.
  const outline: [number, number][] = [[z0 + 0.04, 0.42], [z0, 0.75], [z0 + 0.03, 1.35], [z0 + 0.3, 2.45], [z0 + 0.62, 2.8], [z0 + 1.1, 2.9], [z1 - 0.5, 2.9], [z1 - 0.12, 2.75], [z1, 2.3], [z1, 0.55], [z1 - 0.06, 0.42]];
  const position: number[] = [];
  const quad = (a: number[], b: number[], c: number[], d: number[]) => position.push(...a, ...b, ...c, ...a, ...c, ...d);
  const inner = outline.map(([z, y]): [number, number] => [z * 0.985, 1.6 + (y - 1.6) * 0.95]), w = W / 2, v = w - 0.09;
  outline.forEach(([z, y], i) => {
    const j = (i + 1) % outline.length, [zn, yn] = outline[j], [iz, iy] = inner[i], [jz, jy] = inner[j];
    quad([-v, y, z], [v, y, z], [v, yn, zn], [-v, yn, zn]);
    quad([v, y, z], [w, iy, iz], [w, jy, jz], [v, yn, zn]);
    quad([-w, iy, iz], [-v, y, z], [-v, yn, zn], [-w, jy, jz]);
    if (i && i < outline.length - 1) { position.push(w, inner[0][1], inner[0][0], w, jy, jz, w, iy, iz); position.push(-w, inner[0][1], inner[0][0], -w, iy, iz, -w, jy, jz); }
  });
  const shell = new BufferGeometry();
  shell.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
  shell.computeVertexNormals();
  parts.push(solid(shell, cream, P));
  for (const s of [-1, 1]) {
    const x = s * (w + 0.006);
    parts.push(block(0.012, 0.34, L - 0.35, stripe, P, x, 1.0, 0), block(0.014, 0.06, L - 0.4, '#c9a045', P, x, 1.22, 0));
    // Side windows with posts between them, and a door on the left, as traffic keeps left.
    for (let i = 0; i < 6; i++) {
      const z = z0 + 1.35 + i * 1.1;
      if (s < 0 && i === 0) { parts.push(block(0.02, 1.95, 0.85, dark, P, x, 1.5, z), block(0.026, 1.5, 0.34, '#2c3e48', KIND.glass, x, 1.62, z - 0.2), block(0.026, 1.5, 0.34, '#2c3e48', KIND.glass, x, 1.62, z + 0.2)); continue; }
      parts.push(block(0.02, 0.92, 1.02, dark, P, x, 1.97, z), block(0.026, 0.82, 0.92, '#2c3e48', KIND.glass, x, 1.97, z));
    }
    parts.push(block(0.36, 0.17, 0.05, '#f4f0dc', P, s * 0.82, 0.86, z0 - 0.01), block(0.2, 0.13, 0.04, '#d98a2b', P, s * 0.98, 1.06, z0 + 0.01), block(0.2, 0.34, 0.04, '#a92a22', P, s * 0.95, 1.0, z1 + 0.01));
    parts.push(rod([s * w, 2.35, z0 + 0.5], [s * (w + 0.24), 2.25, z0 + 0.12], 0.018, dark, P), block(0.2, 0.36, 0.07, dark, P, s * (w + 0.26), 2.05, z0 + 0.1));
    for (const z of [BUS.front, BUS.rear]) {
      parts.push(solid(new CylinderGeometry(0.55, 0.55, 0.05, 18).rotateZ(Math.PI / 2), '#17181a', P, s * (w - 0.015), 0.55, z));
      parts.push(solid(new CylinderGeometry(0.46, 0.46, 0.26, 20).rotateZ(Math.PI / 2), '#1d1e20', P, s * (w - 0.09), 0.46, z), solid(new CylinderGeometry(0.24, 0.24, 0.02, 12).rotateZ(Math.PI / 2), '#9b9c99', KIND.metal, s * (w + 0.045), 0.46, z));
    }
  }
  const screen = (width: number, y: number, h: number, z: number, lean: number) => solid(new BoxGeometry(width, h, 0.02).rotateX(lean), '#2c3e48', KIND.glass, 0, y, z);
  parts.push(screen(2.0, 1.9, 1.02, z0 + 0.145, 0.24), screen(1.7, 2.05, 0.7, z1 + 0.004, 0));
  parts.push(block(1.5, 0.2, 0.03, dark, P, 0, 0.9, z0 - 0.005), block(W - 0.1, 0.2, 0.1, '#55585a', P, 0, 0.52, z0 - 0.01), block(W - 0.1, 0.2, 0.1, '#55585a', P, 0, 0.52, z1 + 0.01), block(0.5, 0.13, 0.02, '#ded9c4', P, 0, 0.66, z1 + 0.05));
  parts.push(block(1.5, 0.16, 1.9, '#d5d1c5', P, 0, 2.96, 0.9));
  const mesh = new Mesh(join(parts), bodywork);
  mesh.castShadow = mesh.receiveShadow = true;
  return mesh;
}

/** A small commuter motorbike on its side stand. Faces -Z. */
export function motorbike(tank: string): BufferGeometry {
  const P: Kind = KIND.plain, black = '#1c1d1f', grey = '#8d9092', parts: BufferGeometry[] = [];
  for (const z of [-0.62, 0.6]) {
    parts.push(solid(new TorusGeometry(0.255, 0.042, 6, 18).rotateY(Math.PI / 2), black, P, 0, 0.3, z), solid(new CylinderGeometry(0.075, 0.075, 0.1, 9).rotateZ(Math.PI / 2), grey, KIND.metal, 0, 0.3, z));
    for (let k = 0; k < 3; k++) parts.push(rod([0, 0.3 - 0.24 * Math.cos(k * 1.05), z - 0.24 * Math.sin(k * 1.05)], [0, 0.3 + 0.24 * Math.cos(k * 1.05), z + 0.24 * Math.sin(k * 1.05)], 0.006, grey, KIND.metal, 3));
  }
  parts.push(
    rod([-0.06, 0.3, -0.62], [-0.06, 0.92, -0.4], 0.019, grey), rod([0.06, 0.3, -0.62], [0.06, 0.92, -0.4], 0.019, grey),
    rod([-0.33, 1.0, -0.27], [0.33, 1.0, -0.27], 0.014, black, P), rod([-0.33, 1.0, -0.27], [-0.2, 1.0, -0.3], 0.022, black, P),
    solid(new CapsuleGeometry(0.115, 0.24, 3, 10).rotateX(Math.PI / 2 - 0.12).scale(0.95, 0.95, 1), tank, KIND.metal, 0, 0.8, -0.13),
    solid(new CapsuleGeometry(0.1, 0.42, 3, 9).rotateX(Math.PI / 2 + 0.05).scale(1.15, 0.5, 1), black, P, 0, 0.8, 0.36),
    solid(new CapsuleGeometry(0.07, 0.16, 2, 8).rotateX(Math.PI / 2).scale(1.1, 1, 1), tank, KIND.metal, 0, 0.62, 0.32),
    block(0.2, 0.26, 0.28, '#5b5e61', KIND.metal, 0, 0.42, 0.0), rod([0, 0.75, -0.36], [0, 0.4, 0.1], 0.024, black, P), rod([0, 0.4, 0.1], [0, 0.3, 0.6], 0.022, black, P),
    rod([0.1, 0.3, 0.05], [0.12, 0.34, 0.78], 0.034, grey), rod([-0.05, 0.3, 0.6], [-0.06, 0.72, 0.5], 0.02, grey), rod([0.05, 0.3, 0.6], [0.06, 0.72, 0.5], 0.02, grey),
    solid(new SphereGeometry(0.085, 10, 7).scale(1, 1, 0.7), '#d9dad6', KIND.metal, 0, 0.88, -0.47), block(0.13, 0.05, 0.05, '#a92a22', P, 0, 0.78, 0.71),
    solid(new CylinderGeometry(0.3, 0.3, 0.09, 14, 1, true, Math.PI * 0.62, Math.PI * 0.72).rotateZ(Math.PI / 2), black, P, 0, 0.32, 0.6), rod([-0.08, 0.32, 0.1], [-0.24, 0.02, 0.14], 0.012, black, P),
    rod([-0.24, 0.98, -0.3], [-0.26, 1.16, -0.32], 0.006, black, P, 4), block(0.1, 0.06, 0.015, black, P, -0.26, 1.18, -0.32), rod([0.24, 0.98, -0.3], [0.26, 1.16, -0.32], 0.006, black, P, 4), block(0.1, 0.06, 0.015, black, P, 0.26, 1.18, -0.32),
  );
  return join(parts);
}

/** A plain bicycle. Faces -Z. */
export function bicycle(paint: string): BufferGeometry {
  const P: Kind = KIND.plain, black = '#1f2022', grey = '#8d9092', parts: BufferGeometry[] = [];
  for (const z of [-0.52, 0.52]) {
    parts.push(solid(new TorusGeometry(0.32, 0.018, 5, 20).rotateY(Math.PI / 2), black, P, 0, 0.34, z));
    for (let k = 0; k < 5; k++) parts.push(rod([0, 0.34 - 0.31 * Math.cos(k * 0.63), z - 0.31 * Math.sin(k * 0.63)], [0, 0.34 + 0.31 * Math.cos(k * 0.63), z + 0.31 * Math.sin(k * 0.63)], 0.003, grey, KIND.metal, 3));
  }
  const crank: [number, number, number] = [0, 0.31, 0.08], seat: [number, number, number] = [0, 0.84, 0.25], head: [number, number, number] = [0, 0.82, -0.34];
  parts.push(
    rod(crank, seat, 0.017, paint), rod([0, 0.77, 0.23], head, 0.017, paint), rod(crank, [0, 0.7, -0.38], 0.019, paint), rod(crank, [0, 0.34, 0.52], 0.011, paint), rod([0, 0.75, 0.23], [0, 0.34, 0.52], 0.01, paint),
    rod([0, 0.34, -0.52], [0, 0.98, -0.31], 0.015, grey), rod([-0.27, 0.99, -0.28], [0.27, 0.99, -0.28], 0.012, black, P), block(0.13, 0.05, 0.25, black, P, 0, 0.88, 0.26),
    solid(new CylinderGeometry(0.085, 0.085, 0.015, 12).rotateZ(Math.PI / 2), grey, KIND.metal, 0.04, 0.31, 0.08), block(0.12, 0.02, 0.34, black, P, 0, 0.7, 0.55), rod([-0.04, 0.3, 0.12], [-0.2, 0.02, 0.2], 0.009, grey),
  );
  return join(parts);
}

/** Puts copies of still things into one mesh. */
export function parked(items: { shape: BufferGeometry; x: number; y: number; heading: number }[]): Mesh {
  const parts = items.map(({ shape, x, y, heading }) => shape.clone().rotateZ(0.12).rotateY(-heading).translate(x, 0, -y)), mesh = new Mesh(join(parts), facade);
  mesh.castShadow = mesh.receiveShadow = true;
  mesh.frustumCulled = false;
  return mesh;
}
