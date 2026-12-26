/** Routes: where they start, when they are recalculated and when the visitor has arrived. No DOM. */
import { distanceToRoute, nearestNode, routeLength, shortestPath, type Graph } from '../graph';
import { mainGate, type Store } from '../state';
import type { Layout } from '../types';

export interface Start { id: string; name: string; x: number; y: number; node: string }
const OFF_ROUTE = 15, ARRIVED = 8, WAIT = 250;

export class Nav {
  /** The building the visitor has just reached. */
  arrived: string | null = null;
  /** The building that no path leads to. */
  blocked: string | null = null;
  readonly starts: Start[];
  start: Start;
  private target: string | null = null;
  /** False until the player has been on a route that starts somewhere else, so that it is not replaced at once. */
  private joined = true;
  private timer = 0;
  private off: (() => void)[];

  /** `walking`: there is a 3D player whose position is real. */
  constructor(private store: Store, private layout: Layout, readonly graph: Graph, readonly walking: boolean, private changed: () => void) {
    this.starts = layout.gates.map(g => ({ id: g.id, name: g.name, x: g.x, y: g.y, node: g.node }));
    for (const b of layout.buildings) if (b.entrances[0]) this.starts.push({ ...b.entrances[0], id: b.id, name: b.name });
    this.start = this.starts.find(s => s.id === mainGate(layout)?.id) ?? this.starts[0];
    this.off = [
      store.subscribe(({ selectedBuildingId: id }) => {
        if (this.arrived !== id) this.arrived = null;
        if (this.blocked !== id) this.blocked = null;
      }, ['selectedBuildingId']),
      store.subscribe(() => { if (!this.timer) this.timer = window.setTimeout(() => { this.timer = 0; this.check(); }, WAIT); }, ['player']),
    ];
  }

  get length() { return routeLength(this.graph, this.store.get().route); }

  /** Draws a route to a building, from the player, the chosen start, or `from`. */
  routeTo(buildingId: string, from?: Start): boolean {
    const building = this.layout.buildings.find(b => b.id === buildingId), { player } = this.store.get();
    const node = from?.node ?? (this.walking ? nearestNode(this.graph, player.x, player.y) : this.start.node);
    const route = building && node ? shortestPath(this.graph, node, building.entrances.map(e => e.node)) : null;
    this.target = buildingId;
    this.arrived = null;
    this.blocked = route ? null : buildingId;
    this.store.set({ route: route?.nodes ?? [] });
    this.joined = !from || distanceToRoute(this.graph, route?.nodes ?? [], player.x, player.y) <= OFF_ROUTE;
    this.changed();
    this.check();
    return !!route;
  }

  clear() {
    this.target = this.arrived = this.blocked = null;
    this.store.set({ route: [] });
    this.changed();
  }

  setStart(id: string) {
    this.start = this.starts.find(s => s.id === id) ?? this.start;
    if (this.store.get().route.length && this.target) this.routeTo(this.target);
    else this.changed();
  }

  private check() {
    const { route, player, selectedBuildingId } = this.store.get();
    if (!this.walking || !route.length || !this.target || this.target !== selectedBuildingId) return;
    const building = this.layout.buildings.find(b => b.id === this.target)!;
    if (building.entrances.some(e => Math.hypot(e.x - player.x, e.y - player.y) <= ARRIVED)) {
      this.arrived = this.target;
      this.store.set({ route: [] });
      this.changed();
      return;
    }
    const away = distanceToRoute(this.graph, route, player.x, player.y);
    if (away <= OFF_ROUTE) { this.joined = true; return; }
    if (!this.joined) return;
    // Someone standing far from every path is always "off the route"; only a different path is worth drawing.
    const from = nearestNode(this.graph, player.x, player.y);
    if (from && from !== route[0]) this.routeTo(this.target);
  }

  dispose() {
    clearTimeout(this.timer);
    this.off.forEach(f => f());
  }
}
