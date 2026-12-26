/**
 * The one shared state. The 3D world, map, search and links read it and never call each other.
 *
 *   const store = createStore(data.places, data.layout);
 *   store.get()                          current state (read only)
 *   store.select({ placeId })            select a place and its building
 *   store.select({ buildingId })         select a building; if it holds exactly one place, that place too
 *   store.select(null)                   clear the selection
 *   store.set({ route, mapOpen })        everything that is not the selection
 *   const off = store.subscribe(fn, ['route'])   fn(state, previous) when one of these keys changes; no keys = any
 *
 * - `select` returns false and changes nothing when the ID is unknown.
 * - Selecting a different building clears `route`, so set a route after selecting.
 * - `route` is a list of graph node IDs from graph.ts. The world draws whatever is there.
 * - `player` and `mode` are written by the 3D engine every frame. On phones there is no engine and they keep
 *   their first value, the main gate. Subscribe with keys so that player movement does not redraw everything.
 * - `syncUrl(store)` applies `?place=<id>` once, then keeps the address in step. Only the place ID goes in it.
 *   An unknown ID in the link ends up in `missingPlaceId`, for a short message; the next selection clears it.
 */
import type { Layout, Places } from './types';

export type Mode = 'walk' | 'run' | 'bike';
export interface PlayerState {
  /** Campus metres. */ x: number; y: number;
  /** Radians clockwise from north, so east is PI/2. */ heading: number;
}
export interface TourState {
  selectedPlaceId: string | null;
  selectedBuildingId: string | null;
  missingPlaceId: string | null;
  route: readonly string[];
  player: Readonly<PlayerState>;
  mode: Mode;
  mapOpen: boolean;
}
export type Selection = { placeId: string } | { buildingId: string } | null;
type Listener = (state: Readonly<TourState>, previous: Readonly<TourState>) => void;

export interface Store {
  get(): Readonly<TourState>;
  set(patch: Partial<Pick<TourState, 'route' | 'player' | 'mode' | 'mapOpen'>>): void;
  select(selection: Selection): boolean;
  subscribe(listener: Listener, keys?: (keyof TourState)[]): () => void;
}

/** The gate where a visit starts. */
export const mainGate = (layout: Layout) => layout.gates.find(g => /main/i.test(`${g.id} ${g.name}`)) ?? layout.gates[0];

export function createStore({ places }: Places, layout: Layout): Store & { reportMissing(id: string): void } {
  const gate = mainGate(layout);
  let state: TourState = {
    selectedPlaceId: null, selectedBuildingId: null, missingPlaceId: null, route: [],
    player: { x: gate?.x ?? 0, y: gate?.y ?? 0, heading: 0 }, mode: 'walk', mapOpen: false,
  };
  const listeners = new Set<{ fn: Listener; keys?: (keyof TourState)[] }>();
  const update = (patch: Partial<TourState>) => {
    const previous = state;
    const changed = (Object.keys(patch) as (keyof TourState)[]).filter(k => patch[k] !== state[k]);
    if (!changed.length) return;
    state = { ...state, ...patch };
    for (const l of [...listeners]) if (!l.keys || l.keys.some(k => changed.includes(k))) l.fn(state, previous);
  };
  return {
    get: () => state,
    set: update,
    select(selection) {
      let placeId: string | null = null, buildingId: string | null = null;
      if (selection && 'placeId' in selection) {
        const place = places.find(p => p.id === selection.placeId);
        if (!place) return false;
        placeId = place.id;
        buildingId = place.buildingId;
      } else if (selection) {
        if (!layout.buildings.some(b => b.id === selection.buildingId)) return false;
        buildingId = selection.buildingId;
        const inside = places.filter(p => p.buildingId === buildingId);
        if (inside.length === 1) placeId = inside[0].id;
      }
      const keepRoute = buildingId !== null && buildingId === state.selectedBuildingId;
      update({
        selectedPlaceId: placeId, selectedBuildingId: buildingId, missingPlaceId: null,
        ...(keepRoute || !state.route.length ? {} : { route: [] }),
      });
      return true;
    },
    subscribe(fn, keys) {
      const entry = { fn, keys };
      listeners.add(entry);
      return () => { listeners.delete(entry); };
    },
    reportMissing: id => update({ missingPlaceId: id }),
  };
}

export function syncUrl(store: ReturnType<typeof createStore>): () => void {
  const wanted = new URLSearchParams(location.search).get('place');
  if (wanted && !store.select({ placeId: wanted })) store.reportMissing(wanted);
  return store.subscribe(s => {
    const url = new URL(location.href);
    if (s.selectedPlaceId) url.searchParams.set('place', s.selectedPlaceId);
    else url.searchParams.delete('place');
    history.replaceState(history.state, '', url);
  }, ['selectedPlaceId', 'missingPlaceId']);
}
