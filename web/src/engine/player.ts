import { BufferAttribute, BufferGeometry, CapsuleGeometry, Color, CylinderGeometry, Group, Mesh, Quaternion, SphereGeometry, TorusGeometry, Vector3 } from 'three/webgpu';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import type { Mode } from '../state';
import type { Input } from './input';
import { paint } from './mesher';
import type { Solids } from './solids';

const WALK = 3, RUN = 6.6, RIDE = 7.5, SPRINT = 11;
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

function buildStudent() {
  const root = new Group(), body = new Group();
  root.add(body);
  const skin = '#b67b56', shirt = '#2f7f86', trousers = '#34405a', shoe = '#f1ece2', bag = '#e0a03b';
  mesh([
    part(new CapsuleGeometry(0.19, 0.3, 3, 10).scale(1.12, 1, 0.78), shirt, 0, 1.17),
    part(new CapsuleGeometry(0.165, 0.06, 2, 10).scale(1.05, 1, 0.8), trousers, 0, 0.92),
    part(new CylinderGeometry(0.06, 0.07, 0.12, 8), skin, 0, 1.47),
    part(new SphereGeometry(0.145, 12, 9).scale(0.95, 1.1, 1), skin, 0, 1.63),
    part(new SphereGeometry(0.158, 12, 6, 0, Math.PI * 2, 0, Math.PI * 0.52).rotateX(0.35), '#2a211d', 0, 1.65, 0.012),
    part(new CapsuleGeometry(0.13, 0.2, 3, 8).scale(1.1, 1, 0.7), bag, 0, 1.2, 0.2),
    part(new CapsuleGeometry(0.08, 0.1, 2, 8).scale(1.1, 1, 0.6), '#c5862a', 0, 1.1, 0.29),
  ], body);
  const leg = (x: number) => mesh([
    part(new CapsuleGeometry(0.082, 0.62, 2, 8), trousers, 0, -0.4),
    part(new CapsuleGeometry(0.062, 0.13, 2, 8).rotateX(Math.PI / 2), shoe, 0, -0.85, -0.05),
  ], body, x, 0.92);
  const arm = (x: number) => mesh([
    part(new CapsuleGeometry(0.066, 0.16, 2, 8), shirt, 0, -0.1),
    part(new CapsuleGeometry(0.05, 0.3, 2, 8), skin, 0, -0.33),
  ], body, x, 1.38);
  return { root, body, legs: [leg(-0.1), leg(0.1)], arms: [arm(-0.235), arm(0.235)] };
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

export class Player {
  readonly group = new Group();
  readonly bike = buildBike();
  private student = buildStudent();
  private phase = 0;
  private lean = 0;
  heading = 0;
  speed = 0;
  mode: Mode = 'walk';

  constructor(private solids: Solids, public x: number, public y: number) {
    this.group.add(this.student.root, this.bike.root);
    this.place(x, y);
    this.parkBike();
  }

  get radius() { return this.mode === 'bike' ? 0.6 : 0.4; }
  get eye() { return this.mode === 'bike' ? 1.75 : 1.6; }

  place(x: number, y: number) {
    [this.x, this.y] = this.solids.freeSpot(x, y, this.radius);
    this.speed = 0;
    this.pose(0);
  }

  /** The bike is always at hand: it waits where it was left, and comes along when it is needed elsewhere. */
  toggleBike() {
    const riding = this.mode === 'bike';
    this.mode = riding ? 'walk' : 'bike';
    this.speed = Math.min(this.speed, riding ? WALK : RIDE);
    if (riding) this.parkBike();
    else this.place(this.x, this.y);
  }

  private parkBike() {
    const side = this.heading + Math.PI / 2;
    const [x, y] = this.solids.move(this.x, this.y, Math.sin(side) * 0.8, Math.cos(side) * 0.8, 0.3);
    this.bike.root.position.set(x, 0, -y);
    this.bike.root.rotation.set(0, -this.heading, 0.12);
  }

  setHidden(hidden: boolean) { this.student.root.visible = !hidden; }

  /** `view` is the camera heading; on foot, W walks into the view. */
  update(dt: number, input: Input, view: number) {
    const { forward, side, run } = input;
    let direction = this.heading;
    if (this.mode === 'bike') {
      const top = run ? SPRINT : RIDE;
      if (forward > 0) this.speed += (this.speed < top ? 4.5 : -3) * dt;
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
    if (this.speed) {
      const step = this.speed * dt;
      const [x, y] = this.solids.move(this.x, this.y, Math.sin(direction) * step, Math.cos(direction) * step, this.radius);
      const went = Math.hypot(x - this.x, y - this.y) / dt;
      [this.x, this.y] = [x, y];
      if (this.mode === 'bike') this.speed = Math.sign(this.speed) * Math.min(Math.abs(this.speed), went + 0.6);
    }
    this.pose(dt);
  }

  private pose(dt: number) {
    const { root, body, legs, arms } = this.student, riding = this.mode === 'bike';
    root.position.set(this.x, 0, -this.y);
    root.rotation.set(0, -this.heading, riding ? this.lean : 0, 'YXZ');
    if (riding) {
      this.bike.root.position.copy(root.position);
      this.bike.root.rotation.copy(root.rotation);
      for (const w of this.bike.wheels) w.rotation.x -= (this.speed * dt) / 0.36;
      this.phase += this.speed * dt * 1.3;
      body.position.set(0, 0.09, 0.27);
      body.rotation.x = -0.16;
      legs.forEach((l, i) => { l.rotation.x = 0.55 + 0.34 * Math.sin(this.phase + i * Math.PI); l.scale.y = 0.86; });
      arms.forEach((a, i) => { a.rotation.set(1.05, 0, i ? 0.05 : -0.05); });
      return;
    }
    const pace = Math.min(1, this.speed / WALK), fast = Math.max(0, (this.speed - WALK) / (RUN - WALK));
    this.phase += dt * (pace * 7.5 + fast * 5);
    const swing = Math.sin(this.phase) * pace * (0.55 + fast * 0.35);
    body.position.set(0, Math.abs(Math.cos(this.phase)) * 0.035 * pace, 0);
    body.rotation.x = -0.12 * fast;
    legs.forEach((l, i) => { l.rotation.x = i ? -swing : swing; l.scale.y = 1; });
    arms.forEach((a, i) => { a.rotation.set((i ? swing : -swing) * 0.9 + fast * 0.25, 0, i ? 0.1 : -0.1); });
  }

  dispose() {
    this.group.traverse(o => { if (o instanceof Mesh) o.geometry.dispose(); });
  }
}
