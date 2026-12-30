import { BufferAttribute, BufferGeometry, CapsuleGeometry, Color, CylinderGeometry, Group, Mesh, Quaternion, TorusGeometry, Vector3 } from 'three/webgpu';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import type { Mode } from '../state';
import type { Input } from './input';
import { buildBody, JOINT, WEARS } from './body';
import { type Look, makePeople, type Pose } from './figures';
import { plainPaint as paint } from './mesher';
import { box, detour, gap, type Mover, mover, type Props, round, type Shape } from './props';

const WALK = 3, RUN = 6.6, RIDE = 7.5, SPRINT = 11;
/** The highest step for a wheel, and how fast one rides over steps. */
const WHEEL = 0.23, BUMPY = 2.4;
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

// Everything here is modelled facing -Z, which is north when the heading is 0.
function part(g: BufferGeometry, hex: string, x = 0, y = 0, z = 0): BufferGeometry {
  const out = g.index ? g.toNonIndexed() : g, c = new Color(hex), n = out.getAttribute('position').count;
  if (out !== g) g.dispose();
  out.deleteAttribute('uv');
  out.setAttribute('color', new BufferAttribute(Float32Array.from({ length: n * 3 }, (_, i) => c.toArray()[i % 3]), 3));
  return out.translate(x, y, z);
}
function rod(a: [number, number, number], b: [number, number, number], r: number, hex: string) {
  const from = new Vector3(...a), d = new Vector3(...b).sub(from), g = new CylinderGeometry(r, r, d.length(), 6);
  g.applyQuaternion(new Quaternion().setFromUnitVectors(new Vector3(0, 1, 0), d.clone().normalize()));
  const mid = from.addScaledVector(d, 0.5);
  return part(g, hex, mid.x, mid.y, mid.z);
}
function mesh(parts: BufferGeometry[], parent: Group, x = 0, y = 0, z = 0) {
  const m = new Mesh(mergeGeometries(parts), paint);
  parts.forEach(p => p.dispose());
  m.castShadow = true;
  m.position.set(x, y, z);
  parent.add(m);
  return m;
}

/** The visitor: an ordinary student in a plain shirt, dark trousers and a grey backpack. */
const LOOK: Look = { wears: WEARS.sleeves | WEARS.trousers | WEARS.short | WEARS.bag, top: '#8b959c', bottom: '#2f343d', skin: '#94694d', scarf: '#000000', bag: '#34373b', shoes: '#3a2f28' };
const HIP: [number, number] = [0.98, 0.25], CRANK: [number, number] = [0.31, 0.07];

/** Bends one leg so that the foot stays on a pedal. Gives the angles of hip and knee. */
function pedal(turn: number): [number, number] {
  const thigh = JOINT.hip - JOINT.knee, shin = JOINT.knee - JOINT.ankle, y = CRANK[0] - 0.165 * Math.cos(turn) + 0.1, z = CRANK[1] - 0.165 * Math.sin(turn) + 0.05;
  const down = HIP[0] - y, ahead = HIP[1] - z, d = Math.min(thigh + shin - 0.002, Math.hypot(down, ahead));
  return [Math.atan2(ahead, down) + Math.acos((thigh ** 2 + d ** 2 - shin ** 2) / (2 * thigh * d)), Math.PI - Math.acos((thigh ** 2 + shin ** 2 - d ** 2) / (2 * thigh * shin))];
}

function buildBike() {
  const root = new Group(), red = '#c0392f', dark = '#2b2d31';
  const wheel = (z: number) => mesh([
    part(new TorusGeometry(0.33, 0.028, 6, 24).rotateY(Math.PI / 2), dark),
    ...Array.from({ length: 6 }, (_, i) => rod([0, 0, 0], [0, 0.32 * Math.cos((i * Math.PI) / 3), 0.32 * Math.sin((i * Math.PI) / 3)], 0.006, '#d8d8d8')),
  ], root, 0, 0.36, z);
  const wheels = [wheel(-0.55), wheel(0.52)];
  const seat: [number, number, number] = [0, 0.88, 0.26], crank: [number, number, number] = [0, 0.33, 0.08], head: [number, number, number] = [0, 0.86, -0.37];
  mesh([
    rod(crank, seat, 0.022, red), rod([0, 0.8, 0.24], head, 0.024, red), rod(crank, [0, 0.74, -0.41], 0.026, red),
    rod(crank, [0, 0.36, 0.52], 0.015, red), rod([0, 0.78, 0.24], [0, 0.36, 0.52], 0.014, red),
    rod([0, 0.36, -0.55], [0, 1.0, -0.34], 0.02, dark), rod([-0.27, 1.03, -0.3], [0.27, 1.03, -0.3], 0.017, dark),
    part(new CapsuleGeometry(0.06, 0.13, 2, 8).rotateX(Math.PI / 2).scale(1.2, 0.6, 1), dark, 0, 0.92, 0.27),
    part(new CylinderGeometry(0.09, 0.09, 0.02, 12).rotateZ(Math.PI / 2), '#9a9a9a', 0.04, 0.33, 0.08),
  ], root);
  return { root, wheels };
}

export class Player implements Mover {
  readonly group = new Group();
  readonly bike = buildBike();
  private person = makePeople(1, buildBody(0.018, 0.0088, LOOK.wears));
  private colours = this.person.colours(LOOK, 0);
  private phase = 0;
  private lean = 0;
  /** How fast the body really moves, which is slower than `speed` when something is in the way. */
  private going = 0;
  readonly shape: Shape = { ...round(0, 0, 0.4), z: 0, free: true };
  /** Height of the floor under the visitor, evened out on steps. */
  z = 0;
  private tilt = 0;
  touch: Shape | null = null;
  direct = 0;
  private sinceBump = 9;
  round = detour();
  stuck = 0;
  heading = 0;
  speed = 0;
  mode: Mode = 'walk';

  constructor(private props: Props, public x: number, public y: number) {
    this.group.add(this.person.mesh, this.bike.root);
    this.place(x, y);
    this.parkBike();
  }

  get radius() { return this.mode === 'bike' ? 0.5 : 0.4; }
  get eye() { return this.mode === 'bike' ? 1.75 : 1.6; }

  place(x: number, y: number) {
    this.shape.r = this.radius;
    [this.x, this.y] = this.props.freeSpot(x, y, this.radius, this.shape);
    this.z = this.shape.z = this.props.floors.stand(this.x, this.y);
    this.speed = this.going = this.stuck = 0;
    this.touch = null;
    this.pose(0);
  }

  /** The bike is always at hand: it waits where it was left, and comes along when it is needed elsewhere. */
  toggleBike() {
    const riding = this.mode === 'bike';
    this.mode = riding ? 'walk' : 'bike';
    this.speed = Math.min(this.speed, riding ? WALK : RIDE);
    this.shape.r = this.radius;
    this.shape.step = riding ? undefined : WHEEL;
    this.props.put('bike', []);
    if (riding) return this.parkBike();
    const here = this.props.resolve(this.x, this.y, this.radius, this.shape);
    if (here && Math.hypot(here[0] - this.x, here[1] - this.y) < 0.5) [this.x, this.y] = here;
    else this.place(this.x, this.y);
  }

  private parkBike() {
    const side = this.heading + Math.PI / 2;
    const m = mover(this.x, this.y, 0.3);
    Object.assign(m.shape, { z: this.shape.z, free: true });
    this.props.slide(m, Math.sin(side) * 0.85, Math.cos(side) * 0.85, 1);
    const { x, y } = m;
    this.bike.root.position.set(x, m.shape.z!, -y);
    this.bike.root.rotation.set(0, -this.heading, 0.12);
    const bike = box(x, y, -this.heading, 0.28, 0.88);
    // Between a wall and the rider there may be no room for it.
    this.props.put('bike', gap(bike, this.x, this.y).d > this.radius ? [bike] : []);
  }

  setHidden(hidden: boolean) { this.person.mesh.visible = !hidden; }

  /** `view` is the camera heading; on foot, W walks into the view. */
  update(dt: number, input: Input, view: number) {
    const { forward, side, run } = input;
    let direction = this.heading;
    if (this.mode === 'bike') {
      const top = run ? SPRINT : RIDE;
      if (forward > 0) this.speed += (this.speed < top ? 6.5 : -3) * dt;
      else if (forward < 0) this.speed = Math.max(-1.6, this.speed - (this.speed > 0 ? 11 : 2.5) * dt);
      else this.speed -= Math.sign(this.speed) * Math.min(Math.abs(this.speed), 1.3 * dt);
      const grip = Math.min(1, Math.abs(this.speed) / 2) / (1 + Math.abs(this.speed) * 0.07);
      const turn = side * grip * 2 * Math.sign(this.speed);
      this.heading = wrap(this.heading + turn * dt);
      this.lean += (-turn * this.speed * 0.035 - this.lean) * Math.min(1, dt * 7);
      direction = this.heading;
    } else {
      const moving = forward !== 0 || side !== 0;
      if (moving) {
        direction = view + Math.atan2(side, forward);
        this.heading = wrap(this.heading + wrap(direction - this.heading) * Math.min(1, dt * 12));
      }
      this.speed += ((moving ? (run ? RUN : WALK) : 0) - this.speed) * Math.min(1, dt * 12);
      if (this.speed < 0.02) this.speed = 0;
      this.mode = moving && run ? 'run' : 'walk';
      this.lean = 0;
    }
    const { x, y } = this, step = this.speed * dt, floor = this.shape.z!;
    this.props.slide(this, Math.sin(direction) * step, Math.cos(direction) * step, dt);
    const went = Math.hypot(this.x - x, this.y - y) / dt;
    this.going += (Math.min(this.speed, went) - this.going) * Math.min(1, dt * 14);
    const up = Math.abs(this.shape.z! - floor);
    this.z += (this.shape.z! - this.z) * Math.min(1, dt * (this.speed > 4 ? 16 : 11));
    if (this.mode === 'bike') {
      // Steps are ridden slowly, but a single kerb is hardly felt.
      if (up > 0.17 && Math.abs(this.speed) > BUMPY) this.speed -= Math.sign(this.speed) * Math.min(Math.abs(this.speed) - BUMPY, up * 12);
      else if (up > 0.08) this.speed *= 0.93;
      // Riding straight into something costs most of the speed, once. Brushing past it costs little, and a wall stops the bike.
      if (this.direct > 0.8 && this.sinceBump > 0.6) this.speed *= this.touch && this.props.movers.includes(this.touch) ? 0.75 : 0.45;
      this.sinceBump = this.direct > 0.8 ? 0 : this.sinceBump + dt;
      const lost = Math.abs(this.speed) - went;
      if (lost > 0.2) this.speed -= Math.sign(this.speed) * Math.min(lost, (lost > Math.abs(this.speed) * 0.6 ? 22 : 3) * dt);
    }
    this.pose(dt);
  }

  private pose(dt: number) {
    this.shape.x = this.x;
    this.shape.y = this.y;
    const root = this.person.mesh, riding = this.mode === 'bike', pose: Pose = { x: 0, y: 0, heading: 0, height: 1.01, phase: this.phase, pace: 0, sit: 0, fade: 1 };
    root.position.set(this.x, this.z, -this.y);
    const { floors } = this.props, z = this.shape.z!, ahead = (d: number) => floors.at(this.x + Math.sin(this.heading) * d, this.y + Math.cos(this.heading) * d, z, WHEEL);
    this.tilt += ((riding ? Math.max(-0.35, Math.min(0.35, (ahead(0.5) - ahead(-0.5)) / 1.07)) : 0) - this.tilt) * Math.min(1, dt * 9);
    root.rotation.set(riding ? this.tilt : 0, -this.heading, riding ? this.lean : 0, 'YXZ');
    if (riding) {
      this.bike.root.position.copy(root.position);
      this.bike.root.rotation.copy(root.rotation);
      for (const w of this.bike.wheels) w.rotation.x -= (this.speed * dt) / 0.36;
      this.phase += this.speed * dt * 1.3;
      pose.ride = [...pedal(this.phase), ...pedal(this.phase + Math.PI)];
    } else {
      // The length of a step follows the speed, so that the feet do not slide.
      const pace = Math.min(1, this.going / 1.6), run = Math.min(1, Math.max(0, (this.going - WALK * 1.15) / (RUN - WALK * 1.15)));
      this.phase += this.going * dt * (4.6 - run * 2.5) + (1 - pace) * dt * 0.8;
      Object.assign(pose, { phase: this.phase, pace, run });
    }
    const hidden = !root.visible;
    this.person.set(0, pose, this.colours);
    this.person.show(1);
    root.visible = !hidden;
  }

  dispose() {
    this.group.traverse(o => { if (o instanceof Mesh) o.geometry.dispose(); });
  }
}
