import { type Group, InstancedMesh } from 'three/webgpu';

const DETAIL = 48, LIGHT = 26, STEP = 5;

/**
 * Shows trees and shrubs in full detail near the player and as light copies farther away.
 * environment.glb and environment-far.glb hold the same plants in the same order; see blender/environment/build.py.
 */
export class Plants {
  private near = new Map<string, InstancedMesh>();
  private pairs: { near: InstancedMesh; far: InstancedMesh; all: Float32Array; tints: Float32Array | null }[] = [];
  private x = NaN;
  private detail = DETAIL;
  private y = NaN;

  add(model: Group) {
    model.traverse(o => {
      if (!(o instanceof InstancedMesh)) return;
      if (o.name.includes('-near-')) this.near.set(o.name, o);
      else if (o.name.includes('-far-')) {
        const near = this.near.get(o.name.replace('-far-', '-near-'));
        // Without its detailed twin the light copy would stand inside another tree.
        if (!near || near.count !== o.count) { o.visible = false; return; }
        this.pairs.push({ near, far: o, all: Float32Array.from(near.instanceMatrix.array), tints: near.instanceColor && o.instanceColor ? Float32Array.from(near.instanceColor.array) : null });
      }
    });
    this.x = NaN;
  }

  /** Uses the light copies from closer by, for slow machines. */
  simplify(on: boolean) {
    this.detail = on ? LIGHT : DETAIL;
    this.x = NaN;
  }

  update(x: number, y: number) {
    if (!this.pairs.length || Math.hypot(x - this.x, y - this.y) < STEP) return;
    this.x = x;
    this.y = y;
    for (const { near, far, all, tints } of this.pairs) {
      let n = 0, f = 0;
      for (let i = 0; i < all.length; i += 16) {
        const close = Math.hypot(all[i + 12] - x, -all[i + 14] - y) < this.detail, one = all.subarray(i, i + 16);
        const mesh = close ? near : far, to = close ? n++ : f++;
        mesh.instanceMatrix.array.set(one, to * 16);
        // Each plant keeps its own tint when it changes places in the list.
        if (tints) { const k = tints.length / (all.length / 16), from = (i / 16) * k; mesh.instanceColor!.array.set(tints.subarray(from, from + k), to * k); }
      }
      for (const [mesh, count] of [[near, n], [far, f]] as const) {
        const before = mesh.count;
        mesh.count = count;
        mesh.visible = count > 0;
        // An area that stays completely near or far needs no new data.
        if (before === count && (n === 0 || f === 0)) continue;
        mesh.instanceMatrix.needsUpdate = true;
        if (tints) mesh.instanceColor!.needsUpdate = true;
        if (count) mesh.computeBoundingSphere();
      }
    }
  }
}
