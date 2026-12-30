import {
  type Group, Mesh, PCFShadowMap, Scene, Vector3, WebGPURenderer,
} from 'three/webgpu';
import { buildGraph, nearestNode, shortestPath } from '../graph';
import { mainGate, type Store } from '../state';
import type { Building, CampusData, Gate } from '../types';
import { FollowCamera } from './camera';
import { mountDaytime, savedMode } from './daytime';
import { Input } from './input';
import { Interact } from './interact';
import { Life } from './life';
import { paint } from './mesher';
import { createModelLoader, disposeTree, type Faces } from './models';
import { NightLights } from './night';
import { Guides, Signs } from './overlays';
import { Plants } from './plants';
import { Player } from './player';
import { Props, standing } from './props';
import { CLIMB, CLOSED, sticksOut } from './floors';
import { avenue } from './avenue';
import { Quality } from './quality';
import { Sky, type SkyState } from './sky';
import { useFilm } from './tone';
import { View } from './view';
import { counterClockwise, Solids } from './solids';
import { buildBlocks, buildGate, buildWorld } from './world';

const MAX_RATIO = 1.25;

export interface EngineStats { backend: 'webgpu' | 'webgl2'; fps: number; worst: number; ratio: number; calls: number; triangles: number; modelsLeft: number; sky: SkyState; quality: number; eased: boolean; lamps: number }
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
  useFilm(renderer);
  const canvas = renderer.domElement;
  canvas.setAttribute('aria-label', '3D view of the campus');
  container.append(canvas);

  options.progress(0.6, 'Building the campus');
  const scene = new Scene();
  const night = new NightLights(layout.buildings), sky = new Sky(scene, renderer, night, savedMode());
  scene.add(night.group);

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

  const prisms = layout.buildings.map(b => ({ id: b.id, footprint: b.footprint, height: Math.max(2.5, b.height) })), solids = new Solids(prisms, layout.boundary);
  const graph = buildGraph(layout.graph);
  const guides = new Guides(store, graph, layout.buildings), signs = new Signs(layout, solids);
  scene.add(guides.group, signs.group);

  const n = Math.max(1, layout.boundary.length);
  const middle = layout.boundary.reduce((s, p) => [s[0] + p[0] / n, s[1] + p[1] / n], [0, 0]);
  const gate = mainGate(layout), start = gate ? [gate.x, gate.y] : middle;
  const props = new Props(solids), player = new Player(props, start[0], start[1]);
  // Look along the way into the campus, not at the nearest wall.
  const inward = shortestPath(graph, gate?.node ?? '', nearestNode(graph, middle[0], middle[1]) ?? '')?.nodes.map(id => graph.get(id)!);
  const ahead = inward?.find(p => Math.hypot(p.x - player.x, p.y - player.y) > 25) ?? { x: middle[0], y: middle[1] };
  player.heading = Math.atan2(ahead.x - player.x, ahead.y - player.y) || 0;
  player.place(player.x, player.y);
  scene.add(player.group);
  const view = new FollowCamera(props);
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
  const closeDaytime = mountDaytime(container, sky.mode, mode => sky.set(mode));
  const observer = new ResizeObserver(resize);
  observer.observe(container);
  resize();

  const share = () => {
    const s = store.get();
    if (s.player.x !== player.x || s.player.y !== player.y || s.player.heading !== player.heading || s.mode !== player.mode) {
      store.set({ player: { x: player.x, y: player.y, heading: player.heading }, mode: player.mode });
    }
  };
  const picture = new View(renderer, scene, view.camera);
  const times: number[] = [];
  let last = 0, hoverTick = 0;
  // On the main avenue the corners are not shaded and the picture is slightly less sharp. Slow machines get less everywhere.
  const onAvenue = avenue(layout);
  let eased = false, corners = true, sharp = 1;
  const draw = () => {
    const full = Math.min(devicePixelRatio, Math.max(0.6, Math.min(devicePixelRatio, MAX_RATIO) * sharp)), next = eased ? Math.max(Math.min(full, 1), full * 0.88) : full;
    if (next !== ratio) renderer.setPixelRatio(ratio = next);
    picture.occlusion = corners && !eased;
  };
  const ease = () => { const on = onAvenue(player.x, player.y); if (on !== eased) { eased = on; draw(); } };
  const sharpness = (by: number) => { sharp *= by; draw(); };
  const quality = new Quality([
    { down: () => sharpness(0.8), up: () => sharpness(1 / 0.8) },
    { down: () => plants.simplify(true), up: () => plants.simplify(false) },
    { down: () => { corners = false; draw(); }, up: () => { corners = true; draw(); } },
    { down: () => sky.shadow.simplify(true), up: () => sky.shadow.simplify(false) },
    { down: () => sharpness(0.8), up: () => sharpness(1 / 0.8) },
  ]);
  const life = new Life(layout, graph, solids, props), plants = new Plants();
  scene.add(life.group);
  const interact = new Interact(container, layout, data.places, store, life);
  const step = (dt: number) => {
    player.update(dt, input, view.yaw);
    view.update(dt, player, input.side, input.locked || input.dragging);
    sky.update(dt, player.x, player.y, view.camera);
    night.update(player.x, player.y, sky.night.value);
    signs.update(player.x, player.y, view.camera);
    world.follow(player.x, player.y);
    plants.update(player.x, player.y);
    life.update(dt, player, view.camera, sky.night.value);
    interact.update(dt, player.x, player.y);
    share();
  };
  const EVEN = 0.3;
  let owed = 16 / EVEN - 16;
  const frame = (now: number) => {
    const gap = last ? now - last : 16;
    last = now;
    times.push(gap);
    if (times.length > 240) times.shift();
    if (modelsLeft) quality.reset(); else quality.frame(gap);
    // Uneven frames are spread over the next few, so that walking and riding stay smooth. No time is lost.
    owed = Math.min(400, owed + gap);
    const due = owed * EVEN;
    owed -= due;
    step(Math.min(0.1, Math.max(0.001, due / 1000)));
    if (hoverTick % 6 === 3) ease();
    if (++hoverTick % 6 === 0) canvas.style.cursor = input.dragging ? 'grabbing' : input.hover && pick(input.hover) ? 'pointer' : '';
    picture.render();
  };
  step(0.016);
  ease();
  options.progress(0.8, 'Preparing the view');
  await picture.compile();

  const run = () => { last = 0; quality.reset(); renderer.setAnimationLoop(document.hidden ? null : frame); };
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

  // Once a model is there, its own faces are solid instead of its outline.
  const known = new Set<string>();
  const settle = (name: string, model: Group) => {
    const { hard, leaves } = model.userData.faces as Faces, b = layout.buildings.find(b => b.id === name), shut = !!b && CLOSED.has(name);
    const ring = b && counterClockwise(b.footprint);
    props.put(name, [...props.floors.add(name, hard, shut ? (x0, y0, x1, y1) => sticksOut(ring!, x0, y0, x1, y1) : undefined, CLIMB[name]), ...standing(leaves)]);
    delete model.userData.faces;
    if (!b || shut) return;
    known.add(name);
    props.outlines = new Solids(prisms.filter(p => !known.has(p.id)), layout.boundary);
  };

  const loader = createModelLoader(), loaded: Group[] = [];
  let modelsLeft = 0;
  const loadModels = async () => {
    const swap = async (name: string, done: (model: Group) => void) => {
      try {
        const model = await loader.load(name, waiting.has(name) || name === 'civil-walk');
        // Compile first, otherwise the first frame with a new material freezes the picture.
        if (!disposed) await picture.compile(model);
        if (disposed) return disposeTree(model);
        loaded.push(model);
        done(model);
      } catch (e) {
        console.warn(`Model ${name} could not be loaded, keeping the simple version.`, e);
      }
      modelsLeft--;
    };
    const near = [...waiting].sort(([, a], [, b]) => Math.hypot(a.x - player.x, a.y - player.y) - Math.hypot(b.x - player.x, b.y - player.y));
    const extra = ['environment', 'civil-walk', 'environment-far', 'north-west-lane', 'bike'].filter(m => has.has(m));
    modelsLeft = near.length + extra.length;
    for (const name of extra) await swap(name, model => {
      if (name === 'environment') life.learn(model);
      if (name === 'north-west-lane') { props.put(name, life.scenery(model)); plants.add(model); night.add(model); scene.add(model); return; }
      if (name.startsWith('environment')) plants.add(model);
      if (name === 'environment-far') { scene.add(model); return; }
      if (name === 'civil-walk') { scene.add(model); settle(name, model); return; }
      if (name === 'environment') { night.add(model); scene.add(model); disposeKeepingPaint(world.campus); return; }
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
      settle(name, model);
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
        sky: sky.state(), quality: quality.level, eased, lamps: night.count,
      };
    },
    dispose() {
      disposed = true;
      renderer.setAnimationLoop(null);
      document.removeEventListener('visibilitychange', run);
      observer.disconnect();
      input.dispose();
      closeDaytime();
      picture.dispose();
      sky.dispose();
      night.dispose();
      guides.dispose();
      signs.dispose();
      interact.dispose();
      life.dispose();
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
