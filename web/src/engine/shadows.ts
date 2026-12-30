import { type DirectionalLight, type DirectionalLightShadow, type Node, Object3D, type PerspectiveCamera, ShadowBaseNode, Vector3 } from 'three/webgpu';
import { Fn, If, float, length, mix, positionWorld, renderGroup, shadow, smoothstep, uniform } from 'three/tsl';

/** A stand-in that holds one shadow map. */
class Caster extends Object3D {
  castShadow = true;
  target = new Object3D();
  constructor(readonly shadow: DirectionalLightShadow, readonly reach: number, size: number, soft: number) {
    super();
    Object.assign(shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: 420 });
    shadow.radius = soft;
    shadow.autoUpdate = false;
    shadow.mapSize.set(size, size);
    // One texel of depth error, whatever the size of a texel.
    shadow.bias = -0.00025 - (reach / size) * 0.004;
    shadow.normalBias = 0.02 + (reach / size) * 0.9;
  }
}

const NEAR = 17, FAR = 115;

/**
 * Two shadow maps around the player: a sharp one that is drawn every other frame, and a wide one that is drawn now and then,
 * because distant shadows hardly move. This gives finer and farther shadows than one map for less work.
 */
export class NearFarShadow {
  private near: Caster;
  private far: Caster;
  private middle = uniform(new Vector3()).setGroup(renderGroup);
  private node: ShadowBaseNode;
  private frame = 0;
  private stale = true;
  private last = new Vector3(Infinity, 0, 0);
  /** The sharp map is drawn once in this many frames, the wide one much less often. */
  private rhythm = 2;
  private drawn = 0;
  private look = new Vector3();
  private at = new Vector3();

  constructor(private light: DirectionalLight) {
    this.near = new Caster(light.shadow.clone() as DirectionalLightShadow, NEAR, 2048, 3.2);
    this.far = new Caster(light.shadow.clone() as DirectionalLightShadow, FAR, 2048, 1.3);
    const { near, far, middle } = this;
    const lit = [near, far].map(c => shadow(c as unknown as DirectionalLight, c.shadow));
    this.node = new (class extends ShadowBaseNode {
      setup(builder: unknown) {
        return Fn(() => {
          (this as unknown as { setupShadowPosition(b: unknown): void }).setupShadowPosition(builder);
          const away = length(positionWorld.sub(middle)), out = float(1).toVar(), blend = smoothstep(NEAR - 3.5, NEAR - 0.8, away).toVar();
          If(blend.lessThan(1), () => { out.assign(lit[0] as unknown as Node<'float'>); });
          If(blend.greaterThan(0), () => {
            const wide = mix(float(lit[1] as unknown as Node<'float'>), float(1), smoothstep(FAR - 25, FAR - 5, away));
            out.assign(mix(out, wide, blend));
          });
          return out;
        })();
      }
    })(light);
    (light.shadow as unknown as { shadowNode: unknown }).shadowNode = this.node;
  }

  /** The light or the world changed: draw the wide map again as soon as possible. */
  changed() { this.stale = true; }

  update(x: number, y: number, camera: PerspectiveCamera, direction: Vector3) {
    const parent = this.light.parent;
    if (parent && !this.near.parent) parent.add(this.near, this.near.target, this.far, this.far.target);
    this.light.position.copy(direction).multiplyScalar(200);
    const look = camera.getWorldDirection(this.look).setY(0).normalize().multiplyScalar(7), frame = this.frame++;
    // One map at a time, so that no single frame gets slow. A map keeps its own matrix, so an old one still fits the world.
    if (frame % this.rhythm === 0) {
      this.place(this.near, this.at.set(x, 1, -y).add(look), direction);
      this.middle.value.copy(this.near.target.position);
      this.near.shadow.needsUpdate = true;
      return;
    }
    this.at.set(x, 0, -y).addScaledVector(look, 7);
    if (!this.stale && frame - this.drawn < this.rhythm * 10 && this.at.distanceTo(this.last) < 12) return;
    this.stale = false;
    this.drawn = frame;
    this.last.copy(this.at);
    this.place(this.far, this.at, direction);
    this.far.shadow.needsUpdate = true;
  }

  /** Moves a map in whole texels, so that shadow edges do not crawl while walking. */
  private place(c: Caster, at: Vector3, direction: Vector3) {
    const texel = (c.reach * 2) / c.shadow.mapSize.x;
    const right = new Vector3(0, 1, 0).cross(direction).normalize(), up = new Vector3().crossVectors(direction, right);
    const snap = (axis: Vector3) => Math.round(at.dot(axis) / texel) * texel;
    const deep = at.dot(direction);
    c.target.position.set(0, 0, 0).addScaledVector(right, snap(right)).addScaledVector(up, snap(up)).addScaledVector(direction, deep);
    c.position.copy(c.target.position).addScaledVector(direction, 210);
    c.updateMatrixWorld();
    c.target.updateMatrixWorld();
  }

  /** Draws the maps half as often, for slow machines. */
  simplify(on: boolean) {
    this.rhythm = on ? 4 : 2;
  }

  dispose() {
    for (const c of [this.near, this.far]) { c.shadow.dispose(); c.removeFromParent(); c.target.removeFromParent(); }
    this.node.dispose();
  }
}
