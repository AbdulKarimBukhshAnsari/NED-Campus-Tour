import { BufferAttribute, BufferGeometry, Color, Group, InstancedMesh, Material, Mesh, type Object3D, SkinnedMesh, Texture, Vector3 } from 'three/webgpu';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { leafMaterial } from './leaves';
import { paint } from './mesher';
import { kindOf, measure } from './surfaces';

/**
 * Joins the plain-coloured parts of a building into one mesh, so 137 buildings do not cost a draw call per material.
 * The name of each Blender material decides what surface it gets. Parts with textures, transparency or glow stay as they are.
 */
function mergePlain(scene: Group) {
  const plain: Mesh[] = [], parts: BufferGeometry[] = [];
  scene.traverse(o => {
    if (!(o instanceof Mesh) || o instanceof InstancedMesh || o instanceof SkinnedMesh || Array.isArray(o.material)) return;
    const m = o.material as Material & { color?: Color; emissive?: Color };
    if (!m.color || m.transparent || m.alphaTest || m.emissive?.getHex() || Object.values(m).some(v => v instanceof Texture)) return;
    const g = new BufferGeometry(), from = o.geometry as BufferGeometry, n = from.getAttribute('position').count;
    const old = from.getAttribute('color'), color = new Float32Array(n * 4), kind = kindOf(m.name) + 0.5;
    // Compressed files store integers, so read through the accessors.
    for (const name of ['position', 'normal']) {
      const a = from.getAttribute(name);
      if (!a) return;
      const values = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) values.set([a.getX(i), a.getY(i), a.getZ(i)], i * 3);
      g.setAttribute(name, new BufferAttribute(values, 3));
    }
    for (let i = 0; i < n; i++) color.set([m.color.r * (old?.getX(i) ?? 1), m.color.g * (old?.getY(i) ?? 1), m.color.b * (old?.getZ(i) ?? 1), kind], i * 4);
    g.setAttribute('color', new BufferAttribute(color, 4));
    g.setIndex(from.index ? Array.from(from.index.array) : Array.from({ length: n }, (_, i) => i));
    parts.push(measure(g.applyMatrix4(o.matrixWorld)));
    plain.push(o);
  });
  if (!plain.length) return;
  const merged = new Mesh(mergeGeometries(parts), paint);
  for (const o of plain) { o.geometry.dispose(); (o.material as Material).dispose(); o.removeFromParent(); o.children.slice().forEach(c => scene.attach(c)); }
  parts.forEach(g => g.dispose());
  scene.add(merged);
}

export function createModelLoader() {
  const draco = new DRACOLoader().setWorkerLimit(2);
  const gltf = new GLTFLoader().setDRACOLoader(draco).setMeshoptDecoder(MeshoptDecoder);
  return {
    async load(name: string, merge: boolean): Promise<Group> {
      const { scene } = await gltf.loadAsync(`${import.meta.env.BASE_URL}models/${name}.glb`);
      scene.updateMatrixWorld(true);
      // Before the parts are joined, while their materials are still known.
      if (merge) { scene.userData.faces = faces(scene); mergePlain(scene); }
      scene.traverse(o => {
        o.matrixAutoUpdate = false;
        if (!(o instanceof Mesh)) return;
        o.castShadow = o.receiveShadow = true;
        if (!Array.isArray(o.material) && /^leaf-card/.test(o.material.name)) { o.material.dispose(); o.material = leafMaterial(); }
      });
      return scene;
    },
    dispose: () => draco.dispose(),
  };
}

/** Corners of all triangles of a model, three numbers each. Leaves are kept apart, since they are too rough to slide along. */
export interface Faces { hard: number[]; leaves: number[] }
function faces(root: Object3D): Faces {
  const hard: number[] = [], leaves: number[] = [], v = new Vector3();
  root.traverse(o => {
    if (!(o instanceof Mesh)) return;
    const p = o.geometry.getAttribute('position'), index = o.geometry.index, out = /^leaf/.test((o.material as Material).name ?? '') ? leaves : hard;
    for (let i = 0; i < (index?.count ?? p.count); i++) out.push(...v.fromBufferAttribute(p, index ? index.getX(i) : i).applyMatrix4(o.matrixWorld).toArray());
  });
  return { hard, leaves };
}

export function disposeTree(root: Object3D) {
  root.traverse(o => {
    if (!(o instanceof Mesh)) return;
    o.geometry.dispose();
    for (const m of [o.material].flat()) {
      if (m === paint || m.name === 'leaf-card') continue;
      for (const v of Object.values(m)) if (v instanceof Texture) v.dispose();
      m.dispose();
    }
  });
  root.removeFromParent();
}
