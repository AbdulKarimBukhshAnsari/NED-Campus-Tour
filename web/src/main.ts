import './style.css';
import { fixture, layout, models, places } from 'virtual:campus';
import type { Engine } from './engine';
import { mountMap } from './map';
import { createStore, syncUrl } from './state';
import type { CampusData } from './types';

const data: CampusData = { layout, places, fixture, models };
const app = document.querySelector<HTMLElement>('#app')!;
app.innerHTML = '<div id="world"></div><div id="map"></div>';
const world = app.querySelector<HTMLElement>('#world')!, map = app.querySelector<HTMLElement>('#map')!;
const root = document.documentElement;

const store = createStore(places, layout);
syncUrl(store);

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, text = '', props: Partial<HTMLElementTagNameMap[K]> = {}) =>
  Object.assign(document.createElement(tag), { textContent: text, ...props });

if (fixture) app.append(el('div', 'Sample data. This is not the real campus.', { id: 'sample' }));

let closeMap: ReturnType<typeof mountMap>;
const showMap = () => {
  if (closeMap) closeMap();
  map.replaceChildren();
  closeMap = mountMap(map, store, data);
};
const use2d = () => { root.dataset.view = '2d'; store.set({ mapOpen: true }); };

// Phones get the light 2D map and must never download three.js, so the engine is only ever imported below.
const small = matchMedia('(max-width: 767px), (pointer: coarse)');
if (small.matches) {
  use2d();
  showMap();
  // A computer with a narrow window is no phone: say how to get to 3D, and go there once there is room.
  const note = el('p', 'Make this window wider to walk around in 3D.', { id: 'widen' });
  app.append(note);
  const widen = () => {
    if (small.matches) return;
    small.removeEventListener('change', widen);
    note.remove();
    root.dataset.view = '3d';
    store.set({ mapOpen: false });
    showMap();
    void start3d();
  };
  small.addEventListener('change', widen);
} else {
  root.dataset.view = '3d';
  showMap();
  void start3d();
}

// Test hooks, removed from normal builds. `store` and `stats` go beyond FEATURES.md; stats() is null until 3D is ready.
if (import.meta.env.DEV || import.meta.env.MODE === 'test') {
  const missing = () => { throw new Error('The 3D engine is not running.'); };
  Object.assign(window, { __tour: { state: snapshot, store, teleport: missing, clickBuilding: missing, stats: () => null } });
}
function snapshot() {
  const s = store.get();
  return { selectedPlaceId: s.selectedPlaceId, selectedBuildingId: s.selectedBuildingId, route: [...s.route], player: { ...s.player }, mode: s.mode, mapOpen: s.mapOpen };
}

async function start3d() {
  const screen = el('div', '', { id: 'screen' }), box = el('div');
  screen.dataset.testid = 'loading';
  screen.setAttribute('role', 'status');
  const bar = el('progress', '', { max: 1, value: 0.1 }), step = el('p', 'Loading the 3D view', { className: 'step' });
  bar.setAttribute('aria-label', 'Loading');
  box.append(el('h1', 'NED Campus Tour'), el('p', 'Unofficial guide to the main campus.'), bar, step);
  screen.append(box);
  app.append(screen);

  const fail = (title: string, detail: string) => {
    screen.classList.remove('done');
    screen.dataset.testid = 'app-error';
    screen.setAttribute('role', 'alert');
    const flat = el('button', 'Use the 2D map');
    flat.onclick = () => { use2d(); showMap(); screen.remove(); };
    const again = el('button', 'Try again');
    again.onclick = () => location.reload();
    box.replaceChildren(el('h1', title), el('p', detail), flat, again);
    app.append(screen);
  };

  let engine: Engine;
  try {
    const { startEngine } = await import('./engine');
    const query = new URLSearchParams(location.search);
    engine = await startEngine(world, store, data, {
      progress(value, label) { bar.value = value; step.textContent = label; },
      lost: () => fail('The 3D view stopped', 'Your graphics card stopped responding. Try again, or carry on with the 2D map.'),
      forceWebGL: query.get('renderer') === 'webgl',
    });
  } catch (error) {
    console.error(error);
    const offline = error instanceof TypeError && /import|fetch/i.test(error.message);
    fail('The 3D view could not start', offline
      ? 'Part of the app did not download. Check your connection and try again.'
      : 'This browser could not start 3D graphics. Try a recent version of Chrome, Edge, Firefox or Safari, or use the 2D map.');
    return;
  }
  if (import.meta.env.DEV || import.meta.env.MODE === 'test') {
    Object.assign(window, { __tour: { state: snapshot, store, teleport: engine.teleport, clickBuilding: engine.clickBuilding, stats: engine.stats } });
  }
  screen.classList.add('done');
  setTimeout(() => { if (screen.classList.contains('done')) screen.remove(); }, 500);
  showHint();
}

function showHint() {
  const hint = el('div', '', { id: 'hint' }), list = el('dl');
  hint.dataset.testid = 'start-hint';
  const controls = [
    ['W A S D or arrows', 'move'], ['Shift', 'go faster'], ['E', 'get on or off the bike'], ['F', 'talk, look or pet a cat'],
    ['Drag', 'look around'], ['Click a building', 'see what it is'], ['Click the ground', 'lock the mouse, Esc to free it'],
  ];
  for (const [key, action] of controls) {
    const row = el('div');
    row.append(el('dt', key), el('dd', action));
    list.append(row);
  }
  const start = el('button', 'Got it');
  hint.append(list, start);
  app.append(hint);
  // It goes away once the visitor has clearly found out how to move.
  const from = store.get().player;
  const close = () => { off(); hint.remove(); };
  const off = store.subscribe(({ player }) => { if (Math.hypot(player.x - from.x, player.y - from.y) > 12) close(); }, ['player']);
  start.onclick = close;
}
