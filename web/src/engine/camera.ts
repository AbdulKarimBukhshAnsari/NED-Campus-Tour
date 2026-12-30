import { PerspectiveCamera } from 'three/webgpu';
import type { Player } from './player';
import type { Props } from './props';
import trunks from '../../../blender/environment/trunks.json';

const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));

/** Distance along the line of sight, seen from above, to the first tree trunk that would hide the player. */
function trunkAhead(x: number, y: number, dx: number, dy: number, max: number) {
  let first = Infinity;
  for (const t of trunks) {
    const along = (t.x - x) * dx + (t.y - y) * dy;
    if (along < 0.5 || along > max + t.r + 0.3 || Math.abs((t.x - x) * dy - (t.y - y) * dx) > t.r + 0.3) continue;
    first = Math.min(first, along - t.r - 0.35);
  }
  return first;
}

/** Follows the player and moves in front of any building or campus wall that would hide them. */
export class FollowCamera {
  readonly camera = new PerspectiveCamera(60, 1, 0.15, 1400);
  /** Heading of the view, radians clockwise from north. */
  yaw = 0;
  pitch = 0.2;
  zoom = 6;
  private distance = 6;
  private sinceLook = 9;

  constructor(private props: Props) {}

  look(dx: number, dy: number) {
    this.yaw += dx * 0.0042;
    this.pitch = clamp(this.pitch + dy * 0.0032, -0.7, 1.25);
    this.sinceLook = 0;
  }

  update(dt: number, player: Player, steer: number, looking: boolean) {
    this.sinceLook = looking ? 0 : this.sinceLook + dt;
    if (player.mode === 'bike' && this.sinceLook > 1.2 && player.speed > 0.5) {
      const off = player.heading - this.yaw;
      this.yaw += Math.atan2(Math.sin(off), Math.cos(off)) * Math.min(1, dt * 2.6);
    } else if (player.mode !== 'bike' && this.sinceLook > 0.4) this.yaw += steer * dt * 0.9; // turn without a mouse
    const cp = Math.cos(this.pitch), eye = player.z + player.eye, solids = this.props.outlines, { floors } = this.props;
    const back = [-Math.sin(this.yaw) * cp, -Math.cos(this.yaw) * cp, Math.sin(this.pitch)] as const;
    let room = this.zoom;
    if (back[2] < 0) room = Math.min(room, (player.eye - 0.35) / -back[2]);
    const hit = solids.cast([player.x, player.y, eye], back, room + 0.4)?.distance ?? Infinity, wall = floors.cast([player.x, player.y, eye], back, room + 0.3);
    room = Math.min(room, Math.max(0.15, hit - 0.4), Math.max(0.15, wall - 0.25));
    room = Math.min(room, Math.max(0.15, solids.fence(player.x, player.y, back[0], back[1], room + 0.4) - 0.4));
    const clear = Math.max(1.2, trunkAhead(player.x, player.y, -Math.sin(this.yaw), -Math.cos(this.yaw), room * cp) / Math.max(cp, 0.1));
    // Trees are passed often, so the camera glides in front of them instead of jumping.
    if (clear < room && clear < this.distance) this.distance = Math.max(clear, this.distance - dt * 14);
    // Come in at once so that no wall is ever crossed, and go back out gently.
    this.distance = room < this.distance ? room : this.distance + (Math.min(room, Math.max(clear, this.distance)) - this.distance) * Math.min(1, dt * 5);
    let x = player.x + back[0] * this.distance, y = player.y + back[1] * this.distance;
    const z = eye + back[2] * this.distance;
    [x, y] = solids.resolve(x, y, 0.28, z - 0.3 > 0 ? z - 0.3 : 0.01) ?? [x, y];
    this.camera.position.set(x, z, -y);
    this.camera.rotation.set(-this.pitch, -this.yaw, 0, 'YXZ');
    this.camera.updateMatrixWorld();
    player.setHidden(this.distance < 1);
  }
}
