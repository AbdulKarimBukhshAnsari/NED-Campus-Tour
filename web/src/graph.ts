/** Footpath graph. Pure functions: no DOM, no three.js. Distances are in metres. */
import type { Layout } from './types';

export interface GraphNode { id: string; x: number; y: number; links: { to: string; length: number }[] }
export type Graph = ReadonlyMap<string, GraphNode>;
export interface Route { nodes: string[]; length: number }

export function buildGraph({ nodes, edges }: Layout['graph']): Graph {
  const graph = new Map<string, GraphNode>(nodes.map(n => [n.id, { ...n, links: [] }]));
  for (const [a, b] of edges) {
    const from = graph.get(a), to = graph.get(b);
    if (!from || !to) continue;
    const length = Math.hypot(from.x - to.x, from.y - to.y);
    from.links.push({ to: b, length });
    to.links.push({ to: a, length });
  }
  return graph;
}

export function nearestNode(graph: Graph, x: number, y: number): string | null {
  let best: string | null = null, bestD = Infinity;
  for (const n of graph.values()) {
    const d = (n.x - x) ** 2 + (n.y - y) ** 2;
    if (d < bestD) { best = n.id; bestD = d; }
  }
  return best;
}

/** Dijkstra. Give several targets, such as all entrances of a building, to reach the closest. Null if there is no path. */
export function shortestPath(graph: Graph, from: string, to: string | readonly string[]): Route | null {
  const targets = new Set(typeof to === 'string' ? [to] : to);
  if (!graph.has(from)) return null;
  const dist = new Map([[from, 0]]), previous = new Map<string, string>(), done = new Set<string>();
  const heap: [number, string][] = [[0, from]];
  while (heap.length) {
    const [d, id] = pop(heap);
    if (done.has(id)) continue;
    done.add(id);
    if (targets.has(id)) {
      const nodes = [id];
      for (let p = previous.get(id); p !== undefined; p = previous.get(p)) nodes.push(p);
      return { nodes: nodes.reverse(), length: d };
    }
    for (const link of graph.get(id)!.links) {
      const next = d + link.length;
      if (next < (dist.get(link.to) ?? Infinity)) {
        dist.set(link.to, next);
        previous.set(link.to, id);
        push(heap, [next, link.to]);
      }
    }
  }
  return null;
}

export function routeLength(graph: Graph, nodes: readonly string[]): number {
  let sum = 0;
  for (let i = 1; i < nodes.length; i++) {
    const a = graph.get(nodes[i - 1]), b = graph.get(nodes[i]);
    if (a && b) sum += Math.hypot(a.x - b.x, a.y - b.y);
  }
  return sum;
}

/** Distance from a point to the closest part of a route. Infinity for an empty route. */
export function distanceToRoute(graph: Graph, nodes: readonly string[], x: number, y: number): number {
  let best = Infinity;
  nodes.forEach((id, i) => {
    const a = graph.get(id), b = graph.get(nodes[i + 1] ?? id);
    if (!a || !b) return;
    const dx = b.x - a.x, dy = b.y - a.y, l2 = dx * dx + dy * dy;
    const t = l2 ? Math.min(1, Math.max(0, ((x - a.x) * dx + (y - a.y) * dy) / l2)) : 0;
    best = Math.min(best, Math.hypot(a.x + dx * t - x, a.y + dy * t - y));
  });
  return best;
}

function push(heap: [number, string][], item: [number, string]) {
  let i = heap.push(item) - 1;
  while (i > 0) {
    const parent = (i - 1) >> 1;
    if (heap[parent][0] <= item[0]) break;
    heap[i] = heap[parent];
    i = parent;
  }
  heap[i] = item;
}

function pop(heap: [number, string][]): [number, string] {
  const top = heap[0], last = heap.pop()!;
  if (!heap.length) return top;
  let i = 0;
  for (;;) {
    let c = 2 * i + 1;
    if (c >= heap.length) break;
    if (c + 1 < heap.length && heap[c + 1][0] < heap[c][0]) c++;
    if (heap[c][0] >= last[0]) break;
    heap[i] = heap[c];
    i = c;
  }
  heap[i] = last;
  return top;
}
