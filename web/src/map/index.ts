import './map.css';
import { buildGraph } from '../graph';
import type { Store } from '../state';
import type { Building, CampusData, Confidence, Task } from '../types';
import { h, isTyping } from './dom';
import { Guide } from './guide';
import { Minimap } from './minimap';
import { canteens, centre, EAT, isUnnamed, placeConfidence, shortName } from './names';
import { Nav } from './nav';
import { icon, searchBox } from './searchbox';
import { MapView, type Point } from './view';

/** How the 3D model was made. This is apart from how sure we are of the place. */
const EXTERIOR: Record<Confidence, string> = {
  confirmed: 'modelled from campus videos', likely: 'modelled from videos of what is probably this building',
  approximate: 'typical campus style, not checked against the real building',
};
const ACCURACY: Record<Confidence, [string, string]> = {
  confirmed: ['Confirmed', 'matches its sources'],
  likely: ['Likely', 'check the sign when you arrive'],
  approximate: ['Approximate', 'ask someone nearby'],
};
/** Metres per minute at an easy walk. */
const PACE = 75;
const CLOSE = 'M6 6 18 18M18 6 6 18';

/**
 * The 2D map, search, place card, routes and first-day guide. Called on every device before three.js is asked for,
 * so nothing here may import it. On phones this is the whole app.
 */
export function mountMap(container: HTMLElement, store: Store, { layout, places }: CampusData): () => void {
  const flat = document.documentElement.dataset.view === '2d';
  const buildings = new Map(layout.buildings.map(b => [b.id, b])), byId = new Map(places.places.map(p => [p.id, p]));
  const graph = buildGraph(layout.graph), guide = new Guide(places);
  /** The task that led to the open card. */
  let task: Task | null = null;
  let copied: 'no' | 'yes' | 'failed' = 'no', copyTimer = 0, sourcesOpen = false;

  const nav = new Nav(store, layout, graph, !flat, () => render());
  const eat = canteens(layout.buildings, places.places);
  const view = new MapView(layout, { eat, weight: id => places.places.filter(p => p.buildingId === id).length, pick: buildingId => { store.select({ buildingId }); refresh(); } });
  const mini = flat ? null : new Minimap(layout);
  const box = searchBox(places, id => buildings.get(id)?.name ?? '', r => {
    store.select({ placeId: r.placeId });
    task = r.task ?? null;
    refresh();
    card.querySelector<HTMLElement>('h2')?.focus();
  });

  // ---- Page ----
  const control = (label: string, d: string, action: () => void) => h('button', { type: 'button', class: 'tour-icon', 'aria-label': label, title: label, click: action }, icon(d));
  const stage = h('div', { class: 'tour-stage', tabindex: 0, role: 'region', 'aria-label': 'Campus map. Arrow keys move it, plus and minus zoom. Use the search to choose a place.' }, view.element);
  const [credit, ...rest] = layout.meta.attribution.split(/(?<=\.)\s+(?=[A-Z])/);
  const map = h('div', { class: 'tour-map', 'data-testid': 'map-2d' }, stage,
    h('div', { class: 'tour-zoom' }, control('Zoom in', 'M12 5v14M5 12h14', () => view.zoom(1.6)), control('Zoom out', 'M5 12h14', () => view.zoom(1 / 1.6)),
      control('Show the whole campus', 'M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5', () => view.whole())),
    h('div', { class: 'tour-credit', 'data-testid': 'attribution' }, h('span', {}, h('b', {}, 'Unofficial'), ` map. ${credit}`),
      rest.length > 0 && h('details', {}, h('summary', {}, 'More credits'), h('p', {}, rest.join(' ')))));
  const notice = h('p', { class: 'tour-notice', role: 'alert', 'data-testid': 'missing-place', hidden: true });
  const steps = h('section', { class: 'tour-steps', 'aria-label': 'Suggested first-day route' });
  const card = h('section', { class: 'tour-card', 'aria-label': 'Place details' });
  const sheet = h('div', { class: 'tour-sheet' }, notice, steps, card);
  const toggle = h('button', { type: 'button', class: 'tour-toggle', 'data-testid': 'map-button', 'aria-keyshortcuts': 'M', click: () => openMap(!store.get().mapOpen) });
  const page = h('div', { class: 'tour-ui' }, map, h('div', { class: 'tour-side' }, box.element, sheet), mini && h('div', { class: 'tour-corner' }, mini.element, toggle));

  // ---- Card ----
  const target = () => {
    const s = store.get();
    return { place: s.selectedPlaceId ? byId.get(s.selectedPlaceId) : undefined, building: s.selectedBuildingId ? buildings.get(s.selectedBuildingId) : undefined };
  };
  const button = (text: string, props: Parameters<typeof h>[1]) => h('button', { type: 'button', class: 'tour-button', ...props }, text);
  const fact = (name: string, value: string) => h('div', {}, h('dt', {}, name), h('dd', {}, value));
  const floorText = (f: string | number) => (f === 0 ? 'Ground floor' : typeof f === 'number' ? `Floor ${f}` : f);
  const plural = (n: number, one: string) => `${n} ${one}${n === 1 ? '' : 's'}`;

  function sources(urls: string[], checked: string) {
    const links = [...new Set(urls)].map(source => {
      const url = source.startsWith('osm:') ? `https://www.openstreetmap.org/${source.slice(4)}` : source;
      let text = url;
      try {
        const u = new URL(url), file = decodeURIComponent(u.pathname).split('/').filter(Boolean).at(-1);
        text = `${u.hostname.replace(/^www\./, '')}${file ? `: ${file.replace(/_/g, ' ')}` : ''}`;
      } catch { /* show the address as it is */ }
      return h('li', {}, h('a', { href: url, target: '_blank', rel: 'noopener noreferrer' }, text));
    });
    const details = h('details', { open: sourcesOpen }, h('summary', {}, `${plural(links.length, 'source')}, checked ${checked}`), h('ul', {}, ...links));
    details.addEventListener('toggle', () => { sourcesOpen = details.open; });
    return details;
  }

  function routeBlock(building: Building, name: string, inside: string) {
    const active = store.get().route.length > 0;
    let info: HTMLElement | null = null;
    if (nav.arrived === building.id) info = h('p', { class: 'tour-arrived', role: 'status', 'data-testid': 'arrived' }, h('b', {}, 'You have arrived'), ` at ${name}. ${inside}`);
    else if (nav.blocked === building.id) info = h('p', { class: 'tour-route-text', role: 'status', 'data-testid': 'route-info' }, 'No walking route found from there. Try another start.');
    else if (active) {
      const metres = Math.round(nav.length);
      info = metres ? h('p', { class: 'tour-route-text', role: 'status', 'data-testid': 'route-info' }, h('b', {}, `${metres} m`), `, about ${Math.max(1, Math.round(metres / PACE))} min walk (approximate). Paths and entrances may differ a little.`)
        : h('p', { class: 'tour-route-text', role: 'status', 'data-testid': 'route-info' }, h('b', {}, '0 m'), ', about 0 min walk (approximate). This is your starting place.');
    }
    if (!flat) return [info];
    const option = (s: { id: string; name: string }) => h('option', { value: s.id, selected: s.id === nav.start.id }, shortName(s.name));
    const gates = nav.starts.slice(0, layout.gates.length), others = nav.starts.slice(layout.gates.length).filter(s => !isUnnamed(buildings.get(s.id)!));
    // A guided stop can be a building without a confirmed name. It still has to be shown as the start.
    if (!gates.includes(nav.start) && !others.includes(nav.start)) others.push(nav.start);
    others.sort((a, b) => shortName(a.name).localeCompare(shortName(b.name)));
    const from = h('select', { 'data-testid': 'route-from', change: () => nav.setStart(from.value) },
      h('optgroup', { label: 'Entrances' }, ...gates.map(option)), h('optgroup', { label: 'Buildings' }, ...others.map(option)));
    return [info, h('label', { class: 'tour-choice' }, h('span', {}, 'From'), from)];
  }

  function renderCard() {
    const { place, building } = target();
    card.hidden = !place && !building;
    if (card.hidden) return card.replaceChildren();
    const name = place?.name ?? building!.name, level = place ? placeConfidence(place, building) : building!.confidence.position;
    const inside = building ? places.places.filter(p => p.buildingId === building.id) : [];
    const here = place ? places.tasks.filter(t => t.placeId === place.id) : [];
    const food = place ? place.type === 'food' : eat.has(building!.id);
    const unsure = place && (place.floor === null || place.room === null);
    const missing = place && [place.floor === null && 'floor', place.room === null && 'room'].filter(Boolean).join(' and ');
    const insideText = place ? (unsure ? `The ${missing} ${missing!.includes(' ') ? 'are' : 'is'} not confirmed. Ask at the entrance.` : `${floorText(place.floor!)}, room ${place.room}.`) : 'Ask at the entrance for the room you need.';
    const active = store.get().route.length > 0, [word, meaning] = ACCURACY[level];
    const urls = [...(place?.sources ?? building!.sources), ...(task?.sources ?? [])];

    card.replaceChildren(h('div', { 'data-testid': 'place-card', 'data-place-id': place?.id, class: 'tour-card-body' }, ...[
      h('header', {}, h('div', {}, food && h('p', { class: 'tour-food', 'data-testid': 'food' }, icon(EAT, '-10 -10 20 20'), 'Place to eat'), h('h2', { tabindex: -1 }, name)), h('button', { type: 'button', class: 'tour-icon', 'aria-label': 'Close', 'data-key': 'close', click: () => { store.select(null); refresh(); } }, icon(CLOSE))),
      task && h('p', { class: 'tour-task' }, h('span', { class: 'tour-kind' }, 'Task'), task.title),
      h('p', { class: `tour-accuracy tour-${level}`, 'data-testid': 'accuracy', 'data-accuracy': level }, h('span', {}, h('span', { class: 'tour-dots', 'aria-hidden': 'true' }), `${building ? 'Location' : 'Details'}: `, h('b', {}, word.toLowerCase())), building ? ` (${meaning})` : ''),
      !building && h('p', { class: 'tour-unknown' }, h('b', {}, 'Location not confirmed'), ' on this map, so we cannot show a route.'),
      building && !place && inside.length > 1 && h('div', { class: 'tour-inside' }, h('h3', {}, 'In this building'),
        h('ul', {}, ...inside.map(p => h('li', {}, h('button', { type: 'button', 'data-testid': 'building-place', 'data-place-id': p.id, click: () => { store.select({ placeId: p.id }); refresh(); } }, p.name))))),
      ...(building ? routeBlock(building, place ? name : shortName(name), insideText) : []),
      h('div', { class: 'tour-actions' },
        building && button(active ? 'Hide route' : 'Show route', { 'data-testid': 'route-button', class: `tour-button${active ? '' : ' tour-main'}`, click: () => { if (store.get().route.length) return nav.clear(); nav.routeTo(building.id); frame(); } }),
        place && button({ no: 'Copy link', yes: 'Link copied', failed: 'Copy link' }[copied], { 'data-testid': 'copy-link', 'aria-live': 'polite', click: () => void copy(place.id) })),
      copied === 'failed' && place && h('label', { class: 'tour-choice' }, h('span', {}, 'Copy this link'), h('input', { readonly: true, value: link(place.id), focus: e => (e.target as HTMLInputElement).select() })),
      task && task.bring.length > 0 && h('div', { 'data-testid': 'bring' }, h('h3', {}, 'What to bring'), h('ul', { class: 'tour-bring' }, ...task.bring.map(b => h('li', {}, b)))),
      task?.note && h('p', {}, task.note),
      h('dl', {}, building && place && fact('Building', building.name), building && fact('Exterior', EXTERIOR[building.confidence.look]), place && fact('Floor', place.floor === null ? 'not confirmed' : floorText(place.floor)), place && fact('Room', place.room ?? 'not confirmed')),
      place?.note && h('p', {}, place.note),
      building && !place && isUnnamed(building) && h('p', {}, 'We have not matched this building to a name yet.'),
      !task && here.length > 0 && h('div', { class: 'tour-inside' }, h('h3', {}, 'What you can do here'),
        h('ul', {}, ...here.map(t => h('li', {}, h('button', { type: 'button', 'data-task-id': t.id, click: () => { task = t; render(); } }, t.title))))),
      building && place && inside.length > 1 && h('button', { type: 'button', class: 'tour-link', 'data-key': 'all', click: () => { store.select({ buildingId: building.id }); refresh(); } }, `All ${inside.length} places in this building`),
      sources(urls, place?.checked ?? layout.meta.updated),
    ].filter((n): n is HTMLElement => !!n)));
  }

  const link = (id: string) => `${location.origin}${location.pathname}?place=${encodeURIComponent(id)}`;
  async function copy(id: string) {
    try { await navigator.clipboard.writeText(link(id)); copied = 'yes'; } catch { copied = 'failed'; }
    render();
    clearTimeout(copyTimer);
    if (copied === 'yes') copyTimer = window.setTimeout(() => { copied = 'no'; render(); }, 2500);
  }

  // ---- First-day route ----
  function renderSteps() {
    const { selectedPlaceId } = store.get(), busy = !card.hidden;
    steps.hidden = !guide.active && busy;
    if (!guide.active) {
      return steps.replaceChildren(button('Suggested first-day route', { 'data-testid': 'first-day-start', click: () => { guide.begin(); showStop(); } }),
        h('p', {}, 'Unofficial guide to the main campus. Not a university programme.'));
    }
    const { place, skipped } = guide.stop, total = guide.stops.length, gate = nav.starts[0] && gateStart();
    const names = (list: { name: string }[]) => list.map(p => p.name).join(', ');
    const department = h('select', { 'data-testid': 'first-day-department', change: () => { guide.choose(department.value); render(); } },
      h('option', { value: '' }, 'Not chosen'), ...guide.departments.map(p => h('option', { value: p.id, selected: p.id === guide.department }, `${p.name.replace(/^Department of /, '')}${p.buildingId ? '' : ' (location not confirmed)'}`)));
    steps.replaceChildren(
      h('p', { class: 'tour-step', 'data-testid': 'first-day-step', 'data-place-id': place?.id, 'data-step': guide.index + 1, 'data-total': total },
        h('span', {}, `Suggested first-day route. Step ${guide.index + 1} of ${total}`), h('b', {}, place?.name ?? `Start: ${gate?.name ?? 'main gate'}`)),
      ...(place ? [] : [h('label', { class: 'tour-choice' }, h('span', {}, 'Your department'), department)]),
      ...(skipped.length ? [h('p', { 'data-testid': 'first-day-skipped' }, `Skipped, location not confirmed: ${names(skipped)}.`)] : []),
      ...(guide.last && guide.missed.length ? [h('p', { 'data-testid': 'first-day-skipped' }, `Left out, location not confirmed: ${names(guide.missed)}.`)] : []),
      h('div', { class: 'tour-actions' },
        button('Back', { 'data-testid': 'first-day-back', disabled: guide.index === 0, click: () => { guide.go(-1); showStop(); } }),
        button(guide.last ? 'Finish' : 'Next', { 'data-testid': 'first-day-next', class: 'tour-button tour-main', click: () => { if (guide.last) return leave(); guide.go(1); showStop(); } }),
        place && place.id !== selectedPlaceId && button('Show this stop', { 'data-key': 'stop', click: showStop }),
        button('Exit', { 'data-testid': 'first-day-exit', click: leave })));
  }
  const gateStart = () => nav.starts.find(s => s.x === mainStart.x && s.y === mainStart.y) ?? mainStart;
  const mainStart = nav.start;

  function showStop() {
    const { place } = guide.stop;
    task = null;
    if (!place) {
      nav.setStart(mainStart.id);
      nav.clear();
      store.select(null);
      refresh();
      view.show([mainStart], 1.4);
      return;
    }
    const before = guide.stops[guide.index - 1]?.place?.buildingId, from = nav.starts.find(s => s.id === before) ?? mainStart;
    store.select({ placeId: place.id });
    if (flat) nav.start = from;
    nav.routeTo(place.buildingId!, from);
    refresh();
    frame();
  }
  function leave() {
    guide.exit();
    nav.start = mainStart;
    nav.clear();
    render();
  }

  // ---- Keeping everything in step ----
  const isOpen = () => flat || store.get().mapOpen;
  const points = (ids: readonly string[]): Point[] => ids.map(id => graph.get(id)).filter(p => p !== undefined);
  /** Moves the map so that the route, or the selected building, can be seen. */
  function frame(smooth = true) {
    const { route, player } = store.get(), { building } = target();
    const shape = building ? building.footprint.map(([x, y]) => ({ x, y })) : [];
    if (route.length) view.show([...points(route), ...shape], 2.4, smooth);
    else if (building) view.show(shape, 1.8, smooth);
    else if (!flat) view.show([player], 1.2, smooth);
  }
  /** Rebuilds the panels and keeps the keyboard focus where it was. */
  function render() {
    const { missingPlaceId } = store.get();
    const held = sheet.contains(document.activeElement) ? document.activeElement as HTMLElement : null;
    const key = held && (['data-testid', 'data-key'] as const).map(a => held.getAttribute(a) && `[${a}="${held.getAttribute(a)}"]`).find(Boolean);
    const focused = held?.tagName;
    notice.hidden = !missingPlaceId;
    notice.textContent = missingPlaceId ? 'This link points to a place we do not know. Try the search.' : '';
    renderCard();
    renderSteps();
    if (key) (sheet.querySelector<HTMLElement>(key) ?? card.querySelector<HTMLElement>('h2'))?.focus();
    else if (focused) card.querySelector<HTMLElement>('h2')?.focus();
  }
  /** After a choice, also when it did not change the store. */
  function refresh() { render(); showSelection(); }
  let last = '';
  function showSelection() {
    const { building } = target(), id = building?.id ?? '';
    const c = building && centre(building.footprint);
    if (id === last) return;
    last = id;
    view.select(building?.id ?? null, c ? { x: c[0], y: c[1] } : null);
    mini?.set({ building: building ?? null });
    if (building && !store.get().route.length) frame();
    sheet.scrollTop = 0;
  }
  function showRoute() {
    const { route } = store.get(), line = points(route);
    view.setRoute(route, line);
    view.setStart(line[0] ?? null);
    mini?.set({ route: line });
  }
  function showPlayer() {
    if (flat) return;
    const { player } = store.get();
    mini!.set({ player });
    if (isOpen()) view.setPlayer(player);
  }
  function openMap(open: boolean) {
    if (open && document.pointerLockElement) document.exitPointerLock();
    store.set({ mapOpen: open });
  }
  function showOpen() {
    const open = isOpen();
    map.hidden = !open;
    page.toggleAttribute('data-open', open);
    document.documentElement.toggleAttribute('data-map-open', open);
    toggle.textContent = open ? 'Close map (M)' : 'Open map (M)';
    toggle.setAttribute('aria-expanded', String(open));
    if (flat) return;
    if (open) {
      showPlayer();
      frame(false);
      stage.focus({ preventScroll: true });
    } else if (map.contains(document.activeElement)) (document.activeElement as HTMLElement).blur();
  }

  const off = [
    store.subscribe((s, before) => {
      if (s.selectedPlaceId !== before.selectedPlaceId || s.selectedBuildingId !== before.selectedBuildingId) { task = null; copied = 'no'; sourcesOpen = false; }
      refresh();
    }, ['selectedPlaceId', 'selectedBuildingId', 'missingPlaceId']),
    store.subscribe(() => { showRoute(); render(); }, ['route']),
    store.subscribe(showOpen, ['mapOpen']),
    store.subscribe(showPlayer, ['player']),
  ];
  const keys = new AbortController();
  addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return;
    if (e.key === 'Escape') {
      const s = store.get();
      if (s.selectedBuildingId || s.selectedPlaceId) store.select(null);
      else if (!flat && s.mapOpen) openMap(false);
    } else if (!flat && e.code === 'KeyM' && !e.repeat && !isTyping(e.composedPath()[0] ?? null) && !isTyping(document.activeElement)) openMap(!store.get().mapOpen);
  }, { signal: keys.signal });
  stage.addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const move = ({ ArrowLeft: [90, 0], ArrowRight: [-90, 0], ArrowUp: [0, 90], ArrowDown: [0, -90] } as Record<string, [number, number]>)[e.key];
    if (move) view.pan(...move, true);
    else if (e.key === '+' || e.key === '=') view.zoom(1.4);
    else if (e.key === '-') view.zoom(1 / 1.4);
    else return;
    // The arrow keys would also move the player.
    e.preventDefault();
    e.stopPropagation();
  });

  const wide = matchMedia('(min-width: 768px)');
  view.inset = () => (wide.matches ? 392 : 0);
  container.append(page);
  view.whole(false);
  showOpen();
  render();
  showSelection();
  showRoute();
  showPlayer();
  // Carry on with the first-day route after a reload, unless a link asked for another place.
  if (guide.active) {
    const { selectedPlaceId, missingPlaceId } = store.get();
    if (!missingPlaceId && (!selectedPlaceId || selectedPlaceId === guide.stop.place?.id)) showStop();
  }

  return () => {
    off.forEach(f => f());
    keys.abort();
    clearTimeout(copyTimer);
    nav.dispose();
    view.dispose();
    mini?.dispose();
    document.documentElement.removeAttribute('data-map-open');
    page.remove();
  };
}
