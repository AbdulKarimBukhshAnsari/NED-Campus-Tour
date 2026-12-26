import {
  ACESFilmicToneMapping, Color, DirectionalLight, Fog, type Group, HemisphereLight, Mesh, PCFShadowMap, Scene, Vector3, WebGPURenderer,
} from 'three/webgpu';
import { color, mix, normalize, positionWorldDirection, vec3 } from 'three/tsl';
import { buildGraph, nearestNode, shortestPath } from '../graph';
import { mainGate, type Store } from '../state';
import type { Building, CampusData, Gate } from '../types';
import { FollowCamera } from './camera';
import { Input } from './input';
import { paint } from './mesher';
import { createModelLoader, disposeTree } from './models';
import { Guides, Signs } from './overlays';
import { Player } from './player';
import { Solids } from './solids';
import { buildBlocks, buildGate, buildWorld } from './world';

const HAZE = '#c3d8e2';
const SUN = new Vector3(-0.52, 0.74, 0.43).normalize();
const SHADOW_REACH = 60, SHADOW_SIZE = 2048, MAX_RATIO = 1.5;

export interface EngineStats { backend: 'webgpu' | 'webgl2'; fps: number; worst: number; ratio: number; calls: number; triangles: number; modelsLeft: number }
export interface Engine {
  teleport(x: number, y: number): void;
  /** Sends a pointer event to the building, turning the camera to it if needed. False if it cannot be seen from here. */
  clickBuilding(id: string): boolean;
  stats(): EngineStats;
  dispose(): void;
}
export interface EngineOptions {
  progress(done: number, label: string): void;
  /** The graphics device was lost after start-up. */
  lost(message: string): void;
  forceWebGL?: boolean;
}

export async function startEngine(container: HTMLElement, store: Store, data: CampusData, options: EngineOptions): Promise<Engine> {
  const { layout } = data;
  options.progress(0.45, 'Starting graphics');
  const renderer = new WebGPURenderer({ antialias: true, powerPreference: 'high-performance', forceWebGL: options.forceWebGL });
  await renderer.init();
  let ratio = Math.min(devicePixelRatio, MAX_RATIO);
  renderer.setPixelRatio(ratio);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  const canvas = renderer.domElement;
  canvas.setAttribute('aria-label', '3D view of the campus');
  container.append(canvas);

  options.progress(0.6, 'Building the campus');
  const scene = new Scene();
  scene.fog = new Fog(HAZE, 140, 900);
  const up = positionWorldDirection.y.max(0), sunward = positionWorldDirection.dot(normalize(vec3(SUN.x, SUN.y, SUN.z))).max(0);
  scene.backgroundNode = mix(color(HAZE), color('#2f78bd'), up.pow(0.55))
    .add(color('#fff0cf').mul(sunward.pow(700).mul(3).add(sunward.pow(12).mul(0.22))));
  scene.add(new HemisphereLight(new Color('#d8ebfa'), new Color('#a8936c'), 1.7));
  const sun = new DirectionalLight('#fff0d6', 3);
  sun.castShadow = true;
  sun.shadow.mapSize.set(SHADOW_SIZE, SHADOW_SIZE);
  Object.assign(sun.shadow.camera, { left: -SHADOW_REACH, right: SHADOW_REACH, top: SHADOW_REACH, bottom: -SHADOW_REACH, near: 10, far: 320 });
  sun.shadow.bias = -0.0006;
  sun.shadow.normalBias = 0.05;
  scene.add(sun, sun.target);

  const world = buildWorld(layout);
  scene.add(world.group);

  const has = new Set(data.models);
  const block = (list: Building[]) => {
    const mesh = new Mesh(buildBlocks(list), paint);
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.matrixAutoUpdate = false;
    scene.add(mesh);
    return mesh;
  };
  const plain = layout.buildings.filter(b => !has.has(b.id));
  if (plain.length) block(plain);
  // Buildings that have a model get their own block, which goes away when the model arrives.
  const waiting = new Map<string, { x: number; y: number; stand?: Mesh }>();
  for (const b of layout.buildings) if (has.has(b.id)) waiting.set(b.id, { x: b.footprint[0][0], y: b.footprint[0][1], stand: block([b]) });
  const gateMesh = (g: Gate) => {
    const mesh = new Mesh(buildGate(g, layout.boundary), paint);
    mesh.castShadow = mesh.receiveShadow = true;
    scene.add(mesh);
    return mesh;
  };
  for (const g of layout.gates) {
    if (layout.buildings.some(b => b.id === g.id)) continue;
    const stand = gateMesh(g);
    if (has.has(g.id)) waiting.set(g.id, { x: g.x, y: g.y, stand });
  }

  const solids = new Solids(layout.buildings.map(b => ({ id: b.id, footprint: b.footprint, height: Math.max(2.5, b.height) })), layout.boundary);
  const graph = buildGraph(layout.graph);
  const guides = new Guides(store, graph, layout.buildings), signs = new Signs(layout, solids);
  scene.add(guides.group, signs.group);

  const n = Math.max(1, layout.boundary.length);
  const middle = layout.boundary.reduce((s, p) => [s[0] + p[0] / n, s[1] + p[1] / n], [0, 0]);
  const gate = mainGate(layout), start = gate ? [gate.x, gate.y] : middle;
  const player = new Player(solids, start[0], start[1]);
  // Look along the way into the campus, not at the nearest wall.
  const inward = shortestPath(graph, gate?.node ?? '', nearestNode(graph, middle[0], middle[1]) ?? '')?.nodes.map(id => graph.get(id)!);
  const ahead = inward?.find(p => Math.hypot(p.x - player.x, p.y - player.y) > 25) ?? { x: middle[0], y: middle[1] };
  player.heading = Math.atan2(ahead.x - player.x, ahead.y - player.y) || 0;
  player.place(player.x, player.y);
  scene.add(player.group);
  const view = new FollowCamera(solids);
  view.yaw = player.heading;

  /** What a ray through a canvas point hits. No point means the middle. */
  const ray = new Vector3();
  const pick = (at: { x: number; y: number } | null) => {
    const w = canvas.clientWidth, h = canvas.clientHeight, c = view.camera.position;
    ray.set(at ? (at.x / w) * 2 - 1 : 0, at ? 1 - (at.y / h) * 2 : 0, 0.5).unproject(view.camera).sub(c).normalize();
    return solids.cast([c.x, -c.z, c.y], [ray.x, -ray.z, ray.y], 1200)?.id ?? null;
  };
  const input = new Input(canvas, {
    look: (dx, dy) => view.look(dx, dy),
    zoom: d => { view.zoom = Math.min(14, Math.max(2.2, view.zoom + d)); },
    bike: () => player.toggleBike(),
    click(at) {
      const id = pick(at);
      if (id) {
        store.select({ buildingId: id });
        input.unlock();
      } else if (at) input.lock();
    },
  });

  const resize = () => {
    const w = Math.max(1, container.clientWidth), h = Math.max(1, container.clientHeight);
    renderer.setSize(w, h);
    view.camera.aspect = w / h;
    view.camera.updateProjectionMatrix();
  };
  const observer = new ResizeObserver(resize);
  observer.observe(container);
  resize();

  const share = () => {
    const s = store.get();
    if (s.player.x !== player.x || s.player.y !== player.y || s.player.heading !== player.heading || s.mode !== player.mode) {
      store.set({ player: { x: player.x, y: player.y, heading: player.heading }, mode: player.mode });
    }
  };
  const times: number[] = [];
  let last = 0, slow = 0, hoverTick = 0;
  const step = (dt: number) => {
    player.update(dt, input, view.yaw);
    view.update(dt, player, input.side, input.locked || input.dragging);
    // Whole shadow pixels only, so that shadow edges do not crawl while walking.
    const texel = (SHADOW_REACH * 2) / SHADOW_SIZE * 8;
    sun.target.position.set(Math.round(player.x / texel) * texel, 0, Math.round(-player.y / texel) * texel);
    sun.position.copy(sun.target.position).addScaledVector(SUN, 160);
    signs.update(player.x, player.y, view.camera);
    share();
  };
  const frame = (now: number) => {
    const gap = last ? now - last : 16;
    last = now;
    times.push(gap);
    if (times.length > 240) times.shift();
    // Trade sharpness for speed on slow machines: three slow seconds lower the resolution one step.
    slow = gap > 34 ? slow + gap : Math.max(0, slow - gap * 2);
    if (slow > 3000 && ratio > 0.75) {
      ratio = Math.max(0.75, ratio - 0.25);
      renderer.setPixelRatio(ratio);
      slow = 0;
    }
    step(Math.min(0.1, Math.max(0.001, gap / 1000)));
    if (++hoverTick % 6 === 0) canvas.style.cursor = input.dragging ? 'grabbing' : input.hover && pick(input.hover) ? 'pointer' : '';
    renderer.render(scene, view.camera);
  };
  step(0.016);
  options.progress(0.8, 'Preparing the view');
  await renderer.compileAsync(scene, view.camera);

  const run = () => { last = 0; renderer.setAnimationLoop(document.hidden ? null : frame); };
  document.addEventListener('visibilitychange', run);
  run();

  let disposed = false;
  const lostBefore = renderer.onDeviceLost.bind(renderer);
  renderer.onDeviceLost = info => {
    if (disposed) return;
    lostBefore(info);
    renderer.setAnimationLoop(null);
    options.lost(info.message ?? '');
  };

  const loader = createModelLoader(), loaded: Group[] = [];
  let modelsLeft = 0;
  const loadModels = async () => {
    const swap = async (name: string, done: (model: Group) => void) => {
      try {
        const model = await loader.load(name, waiting.has(name));
        // Compile first, otherwise the first frame with a new material freezes the picture.
        if (!disposed) await renderer.compileAsync(model, view.camera, scene);
        if (disposed) return disposeTree(model);
        loaded.push(model);
        done(model);
      } catch (e) {
        console.warn(`Model ${name} could not be loaded, keeping the simple version.`, e);
      }
      modelsLeft--;
    };
    const near = [...waiting].sort(([, a], [, b]) => Math.hypot(a.x - player.x, a.y - player.y) - Math.hypot(b.x - player.x, b.y - player.y));
    const extra = ['environment', 'bike'].filter(m => has.has(m));
    modelsLeft = near.length + extra.length;
    for (const name of extra) await swap(name, model => {
      if (name === 'environment') { scene.add(model); disposeKeepingPaint(world.campus); return; }
      for (const o of [...player.bike.root.children]) { o.removeFromParent(); if (o instanceof Mesh) o.geometry.dispose(); }
      model.matrixAutoUpdate = true;
      player.bike.root.add(model);
      const wheels = ['wheel-front', 'wheel-rear'].flatMap(n => model.getObjectByName(n) ?? []);
      for (const w of wheels) w.matrixAutoUpdate = true;
      player.bike.wheels.splice(0, Infinity, ...wheels as typeof player.bike.wheels);
    });
    // One at a time: decoding many models at once makes the first minute stutter.
    for (const [name, { stand }] of near) await swap(name, model => {
      scene.add(model);
      if (stand) { stand.removeFromParent(); stand.geometry.dispose(); }
    });
  };
  const disposeKeepingPaint = (root: Group) => {
    root.traverse(o => { if (o instanceof Mesh) { o.geometry.dispose(); if (o.material !== paint) o.material.dispose(); } });
    root.removeFromParent();
  };
  void loadModels();
  options.progress(1, 'Ready');

  return {
    teleport(x, y) {
      player.place(x, y);
      step(0.001);
    },
    clickBuilding(id) {
      const b = layout.buildings.find(b => b.id === id);
      if (!b) return false;
      const c = b.footprint.reduce((s, p) => [s[0] + p[0] / b.footprint.length, s[1] + p[1] / b.footprint.length], [0, 0]);
      const height = Math.max(2.5, b.height), spots = b.footprint.flatMap((p, i) => {
        const q = b.footprint[(i + 1) % b.footprint.length];
        return [0.25, 0.5, 0.75].flatMap(t => [0.3, 0.6, 0.95].map(z => new Vector3(p[0] + (q[0] - p[0]) * t, height * z, -(p[1] + (q[1] - p[1]) * t))));
      });
      const w = canvas.clientWidth, h = canvas.clientHeight, box = canvas.getBoundingClientRect(), v = new Vector3();
      const send = () => {
        for (const s of spots) {
          v.copy(s).project(view.camera);
          if (v.z > 1 || v.z < -1 || Math.abs(v.x) > 0.95 || Math.abs(v.y) > 0.95) continue;
          const at = { x: ((v.x + 1) / 2) * w, y: ((1 - v.y) / 2) * h };
          if (pick(at) !== id) continue;
          const init = { bubbles: true, clientX: box.left + at.x, clientY: box.top + at.y, button: 0, pointerType: 'mouse', isPrimary: true };
          canvas.dispatchEvent(new PointerEvent('pointerdown', init));
          canvas.dispatchEvent(new PointerEvent('pointerup', init));
          return true;
        }
        return false;
      };
      if (send()) return true;
      const face = () => Math.atan2(c[0] - player.x, c[1] - player.y);
      for (const [turn, pitch] of [[0, 0.1], [0, -0.3], [0.5, 0.1], [-0.5, 0.1]]) {
        view.yaw = face() + turn;
        view.pitch = pitch;
        view.update(0.001, player, 0, true);
        if (send()) return true;
      }
      return false;
    },
    stats() {
      const sorted = [...times].sort((a, b) => a - b), total = times.reduce((s, t) => s + t, 0);
      return {
        backend: 'isWebGPUBackend' in renderer.backend ? 'webgpu' : 'webgl2',
        fps: total ? (1000 * times.length) / total : 0, worst: sorted[Math.floor(sorted.length * 0.99)] ?? 0,
        ratio, calls: renderer.info.render.drawCalls, triangles: renderer.info.render.triangles, modelsLeft,
      };
    },
    dispose() {
      disposed = true;
      renderer.setAnimationLoop(null);
      document.removeEventListener('visibilitychange', run);
      observer.disconnect();
      input.dispose();
      guides.dispose();
      signs.dispose();
      loaded.forEach(disposeTree);
      player.dispose();
      disposeKeepingPaint(world.group);
      scene.traverse(o => { if (o instanceof Mesh) o.geometry.dispose(); });
      world.noise.dispose();
      loader.dispose();
      renderer.dispose();
      canvas.remove();
    },
  };
}
