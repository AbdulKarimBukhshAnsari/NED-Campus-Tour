/** The 2D map as SVG: drawing, labels, pan, zoom and pinch. It knows nothing about the store. */
import type { Building, Layout, Vec2 } from '../types';
import { svg } from './dom';
import { centre, distanceTo, EAT, isUnnamed, shortName } from './names';

export interface Point { x: number; y: number }
interface Label { x: number; y: number; lines: string[]; width: number; from: number; id: string; gap: number; gate: boolean; eat: boolean }

const FONT = 12.5, LINE = 15, MAX_ZOOM = 7;
/** Pixels per metre from which each kind of building may show its label. */
const LABEL_FROM: Record<string, number> = { landmark: 0, mosque: 0, food: 0.55, service: 0.8, department: 1, lecture: 1.4, hostel: 0.8, other: 1.6 };

/** Buildings round an open court that the outline in the layout does not show: which edge is open, and the radius of the court. */
const COURTS: Record<string, { edge: number; radius: number }> = { 'food-centre': { edge: 0, radius: 9.6 } };

const path = (points: Vec2[], closed: boolean) => 'M' + points.map(p => p.join(' ')).join('L') + (closed ? 'Z' : '');
function outline(b: Building): string {
  const court = COURTS[b.id], p = b.footprint;
  if (!court || p.length <= court.edge) return path(p, true);
  const a = p[court.edge], c = p[(court.edge + 1) % p.length], l = Math.hypot(c[0] - a[0], c[1] - a[1]), ux = (c[0] - a[0]) / l, uy = (c[1] - a[1]) / l;
  const at = (s: number) => `${(a[0] + ux * s).toFixed(2)} ${(a[1] + uy * s).toFixed(2)}`, r = Math.min(court.radius, l / 2 - 2.6);
  const rest = p.map((_, i) => p[(court.edge + 1 + i) % p.length]).map(q => q.join(' ')).join('L');
  return `M${at(l / 2 - r)}A${r} ${r} 0 0 0 ${at(l / 2 + r)}L${rest}Z`;
}
const typeset = document.createElement('canvas').getContext('2d')!;
typeset.font = `600 ${FONT}px system-ui, sans-serif`;

function wrap(text: string): string[] {
  const lines = [''];
  for (const word of text.split(' ')) {
    const line = lines[lines.length - 1];
    if (line && line.length + word.length > 15) lines.push(word);
    else lines[lines.length - 1] = line ? `${line} ${word}` : word;
  }
  return lines;
}

export class MapView {
  readonly element: SVGSVGElement;
  private world = svg('g');
  private names = svg('g', { class: 'tour-names', 'aria-hidden': 'true' });
  private over = svg('g', { class: 'tour-over' });
  private routeLayer = svg('g', { class: 'tour-over' });
  private shapes = new Map<string, SVGPathElement>();
  private roads: { node: SVGPathElement; width: number; least: number }[] = [];
  private labels: Label[] = [];
  private pin = svg('path', { class: 'tour-pin', d: 'M0 0C-3-8-10-12-10-20a10 10 0 1 1 20 0c0 8-7 12-10 20Z' });
  private start = svg('circle', { class: 'tour-start', r: 7 });
  private player = svg('g', { class: 'tour-player', 'data-testid': 'map-player' }, svg('path', { d: 'M0-15 11 11 0 5-11 11Z' }));
  private route: Point[] = [];
  private pinAt: Point | null = null;
  private startAt: Point | null = null;
  private playerAt: (Point & { heading: number }) | null = null;
  private selected: string | null = null;
  private x = 0; private y = 0; private s = 0;
  private w = 0; private hgt = 0;
  private labelScale = 0;
  private animation = 0;
  private observer: ResizeObserver;
  private box: { x0: number; y0: number; x1: number; y1: number };
  private reach: { x0: number; y0: number; x1: number; y1: number };
  private wanted: { points: Point[]; most: number } | null = null;

  constructor(private layout: Layout, private events: { pick(buildingId: string): void; /** Used places come first when labels compete. */ weight(buildingId: string): number; /** Buildings with a canteen. */ eat: Set<string> }) {
    const every = [...layout.boundary, ...layout.buildings.flatMap(b => b.footprint)];
    const xs = every.map(p => p[0]), ys = every.map(p => p[1]);
    this.box = { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) };
    // The whole map shows the campus; one can also move to the gate at the end of the north-west lane.
    const gx = layout.gates.map(g => g.x), gy = layout.gates.map(g => g.y);
    this.reach = { x0: Math.min(this.box.x0, ...gx), x1: Math.max(this.box.x1, ...gx), y0: Math.min(this.box.y0, ...gy), y1: Math.max(this.box.y1, ...gy) };
    if (layout.boundary.length > 2) this.world.append(svg('path', { class: 'tour-land', d: path(layout.boundary, true) }));
    for (const a of layout.areas) this.world.append(svg('path', { class: `tour-area tour-${a.kind}`, d: path(a.polygon, true) }));
    this.drawRoads();
    for (const b of layout.buildings) {
      const plain = isUnnamed(b), node = svg('path', { class: `tour-building${plain ? ' tour-plain' : ''}${events.eat.has(b.id) ? ' tour-canteen' : ''}`, 'data-building-id': b.id, d: outline(b) }, svg('title', {}, b.name));
      this.shapes.set(b.id, node);
      this.world.append(node);
    }
    this.over.append(this.start, this.pin, this.player);
    this.element = svg('svg', { class: 'tour-svg', role: 'presentation' }, this.world, this.routeLayer, this.names, this.over);
    this.makeLabels();
    this.listen();
    this.observer = new ResizeObserver(() => this.resize());
    this.observer.observe(this.element);
  }

  private drawRoads() {
    const groups = new Map<string, { kind: string; width: number; d: string }>();
    for (const r of this.layout.roads) {
      const width = r.kind === 'path' ? 1.6 : r.width, key = `${r.kind}${width}`, g = groups.get(key) ?? { kind: r.kind, width, d: '' };
      g.d += path(r.points, false);
      groups.set(key, g);
    }
    const list = [...groups.values()].sort((a, b) => (a.kind === b.kind ? a.width - b.width : a.kind === 'path' ? -1 : 1));
    for (const casing of [true, false]) for (const g of list) {
      if (casing && g.kind === 'path') continue;
      const node = svg('path', { class: casing ? 'tour-casing' : `tour-${g.kind}`, d: g.d });
      this.roads.push({ node, width: g.width + (casing ? 1.2 : 0), least: g.kind === 'path' ? 0.9 : casing ? 4 : 2.4 });
      this.world.append(node);
    }
  }

  private makeLabels() {
    const add = (at: Vec2, text: string, from: number, id: string, gate: boolean, eat = false) => {
      const lines = wrap(text);
      this.labels.push({ x: at[0], y: at[1], lines, width: Math.max(...lines.map(l => typeset.measureText(l).width)) + 6, from, id, gap: 0, gate, eat });
    };
    for (const g of this.layout.gates) add([g.x, g.y], shortName(g.name), 0, g.id, true);
    const size = (b: Building) => { const c = centre(b.footprint); return Math.max(...b.footprint.map(p => Math.hypot(p[0] - c[0], p[1] - c[1]))); };
    const list = this.layout.buildings.filter(b => !isUnnamed(b)).map(b => ({ b, from: /canteen|cafeteria/i.test(shortName(b.name)) ? LABEL_FROM.food : LABEL_FROM[b.kind] ?? 1.6, size: size(b) }));
    list.sort((a, b) => a.from - b.from || this.events.weight(b.b.id) - this.events.weight(a.b.id) || b.size - a.size);
    for (const { b, from } of list) add(centre(b.footprint), shortName(b.name), from, b.id, false, this.events.eat.has(b.id));
  }

  /** Places labels from most to least important and leaves out any that would touch another. */
  private placeLabels() {
    this.labelScale = this.s;
    this.names.replaceChildren();
    const taken: number[][] = [], s = this.s;
    const order = this.selected ? [...this.labels].sort((a, b) => Number(b.id === this.selected) - Number(a.id === this.selected)) : this.labels;
    const free = (r: number[]) => !taken.some(t => r[0] < t[2] + 5 && r[2] > t[0] - 5 && r[1] < t[3] + 4 && r[3] > t[1] - 4);
    const plate = (id: string, x: number, y: number) => this.names.append(svg('g', { class: 'tour-eat', 'data-eat': id, transform: `translate(${x.toFixed(1)} ${y.toFixed(1)})` }, svg('circle', { r: 9.5 }), svg('path', { d: EAT })));
    const unnamed: Label[] = [];
    for (const l of order) {
      const chosen = l.id === this.selected, x = l.x * s, sign = l.eat ? 19 : 0, height = l.lines.length * LINE + sign, middle = -l.y * s + (l.gate ? 11 : chosen ? 6 : -height / 2);
      const at = (y: number) => [x - l.width / 2, y, x + l.width / 2, y + height];
      // A canteen may move a little to find room for its name.
      const y = chosen ? middle : s < l.from ? undefined : (l.eat ? [0, 7, -7, 14] : [0]).map(d => middle + d).find(v => free(at(v)));
      if (y === undefined) {
        if (l.eat) unnamed.push(l);
        continue;
      }
      taken.push(at(y));
      if (l.gate) this.names.append(svg('rect', { class: 'tour-gate', x: x - 5, y: -l.y * s - 5, width: 10, height: 10 }));
      const text = svg('text', { class: chosen ? 'tour-chosen' : l.gate ? 'tour-gate-name' : null, 'data-label': l.id });
      l.lines.forEach((line, i) => text.append(svg('tspan', { x, y: y + sign + 12 + i * LINE }, line)));
      if (l.eat) plate(l.id, x, y + 8);
      this.names.append(text);
    }
    // No room for the name yet: the sign alone still shows where to eat.
    for (const l of unnamed) {
      const x = l.x * s, y = -l.y * s, r = [x - 8, y - 8, x + 8, y + 8];
      if (!free(r)) continue;
      taken.push(r);
      plate(l.id, x, y);
    }
  }

  private draw() {
    const { s } = this, tx = this.w / 2 - this.x * s, ty = this.hgt / 2 + this.y * s;
    if (!this.w || !s) return;
    this.world.setAttribute('transform', `matrix(${s} 0 0 ${-s} ${tx} ${ty})`);
    if (this.labelScale !== s) {
      for (const r of this.roads) r.node.style.strokeWidth = `${Math.max(r.least, r.width * s)}px`;
      this.placeLabels();
    }
    this.names.setAttribute('transform', `translate(${tx} ${ty})`);
    const at = (p: Point) => `${(tx + p.x * s).toFixed(1)} ${(ty - p.y * s).toFixed(1)}`;
    const d = this.route.length > 1 ? `M${this.route.map(at).join('L')}` : '';
    for (const line of this.routeLayer.querySelectorAll('path')) line.setAttribute('d', d);
    const move = (node: SVGElement, p: Point | null, more = '') => {
      node.style.display = p ? '' : 'none';
      if (p) node.setAttribute('transform', `translate(${at(p)})${more}`);
    };
    move(this.pin, this.pinAt);
    move(this.start, this.startAt);
    move(this.player, this.playerAt, this.playerAt ? ` rotate(${(this.playerAt.heading * 180) / Math.PI})` : '');
  }

  private get least() {
    const { x0, x1, y0, y1 } = this.box;
    return Math.min(this.w / (x1 - x0 + 40), this.hgt / (y1 - y0 + 40));
  }
  /** Room on the left that panels cover, in pixels. */
  inset = () => 0;

  private resize() {
    const w = this.element.clientWidth, height = this.element.clientHeight;
    if (!w || !height) return;
    this.w = w;
    this.hgt = height;
    if (this.wanted) this.show(this.wanted.points, this.wanted.most, false);
    else if (!this.s) this.whole(false);
    else this.go(this.x, this.y, this.s, false);
  }

  private go(x: number, y: number, s: number, smooth: boolean) {
    cancelAnimationFrame(this.animation);
    const { x0, x1, y0, y1 } = this.reach, pad = this.inset() / s;
    s = Math.min(MAX_ZOOM, Math.max(this.least * 0.8, s));
    x = Math.min(x1, Math.max(x0 - pad, x));
    y = Math.min(y1, Math.max(y0, y));
    if (!smooth || !this.s || matchMedia('(prefers-reduced-motion: reduce)').matches) {
      Object.assign(this, { x, y, s });
      return this.draw();
    }
    const from = { x: this.x, y: this.y, s: this.s }, begin = performance.now();
    const step = (now: number) => {
      const t = Math.min(1, Math.max(0, (now - begin) / 260)), e = 1 - (1 - t) ** 3;
      this.x = from.x + (x - from.x) * e;
      this.y = from.y + (y - from.y) * e;
      this.s = from.s * (s / from.s) ** e;
      this.draw();
      if (t < 1) this.animation = requestAnimationFrame(step);
    };
    this.animation = requestAnimationFrame(step);
  }

  /** Fits points on the screen, clear of the panels and zoom buttons. `most` limits how close it zooms, in pixels per metre. */
  show(points: Point[], most = 1.6, smooth = true) {
    if (!points.length) return;
    this.wanted = { points, most };
    if (!this.w) return;
    const xs = points.map(p => p.x), ys = points.map(p => p.y), left = this.inset(), right = most === MAX_ZOOM ? 0 : 60;
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const s = Math.min(most, Math.max(60, this.w - left - right - (most === MAX_ZOOM ? 64 : 108)) / Math.max(1, x1 - x0), Math.max(60, this.hgt - 110) / Math.max(1, y1 - y0));
    this.go((x0 + x1) / 2 - (left - right) / 2 / s, (y0 + y1) / 2, s, smooth);
  }
  whole(smooth = true) {
    const { x0, x1, y0, y1 } = this.box;
    this.show([{ x: x0, y: y0 }, { x: x1, y: y1 }], MAX_ZOOM, smooth);
  }
  zoom(factor: number, at: Point = { x: (this.w + this.inset()) / 2, y: this.hgt / 2 }, smooth = true) {
    if (!this.w) return;
    this.wanted = null;
    const s = Math.min(MAX_ZOOM, Math.max(this.least * 0.8, this.s * factor)), dx = at.x - this.w / 2, dy = at.y - this.hgt / 2;
    this.go(this.x + dx / this.s - dx / s, this.y - dy / this.s + dy / s, s, smooth);
  }
  pan(dx: number, dy: number, smooth = false) {
    this.wanted = null;
    this.go(this.x - dx / this.s, this.y + dy / this.s, this.s, smooth);
  }

  select(id: string | null, pinAt: Point | null) {
    if (this.selected) this.shapes.get(this.selected)?.removeAttribute('aria-current');
    const node = id ? this.shapes.get(id) : undefined;
    if (node) {
      node.setAttribute('aria-current', 'true');
      this.world.append(node);
    }
    this.selected = id;
    this.pinAt = pinAt;
    this.labelScale = 0;
    this.draw();
  }
  setRoute(ids: readonly string[], points: Point[]) {
    this.route = points;
    this.routeLayer.replaceChildren();
    if (points.length > 1) this.routeLayer.append(svg('g', { 'data-testid': 'map-route', 'data-nodes': ids.join(' ') }, svg('path', { class: 'tour-route-edge' }), svg('path', { class: 'tour-route' })));
    this.draw();
  }
  setStart(at: Point | null) { this.startAt = at; this.draw(); }
  setPlayer(p: (Point & { heading: number }) | null) {
    this.playerAt = p;
    if (p) {
      this.player.setAttribute('data-x', p.x.toFixed(2));
      this.player.setAttribute('data-y', p.y.toFixed(2));
    }
    this.draw();
  }

  private listen() {
    const el = this.element, down = new Map<number, Point>();
    let moved = false;
    const local = (e: MouseEvent): Point => { const b = el.getBoundingClientRect(); return { x: e.clientX - b.left, y: e.clientY - b.top }; };
    el.addEventListener('pointerdown', e => {
      if (e.button) return;
      if (!down.size) moved = false;
      down.set(e.pointerId, local(e));
    });
    el.addEventListener('pointermove', e => {
      const before = down.get(e.pointerId), now = local(e);
      if (!before) return;
      if (down.size === 1) {
        if (!moved && Math.hypot(now.x - before.x, now.y - before.y) < 6) return;
        if (!moved) { moved = true; el.setPointerCapture(e.pointerId); }
        this.pan(now.x - before.x, now.y - before.y);
      } else if (down.size === 2) {
        moved = true;
        const other = [...down].find(([id]) => id !== e.pointerId)![1];
        const gap = Math.hypot(before.x - other.x, before.y - other.y), next = Math.hypot(now.x - other.x, now.y - other.y);
        this.pan((now.x - before.x) / 2, (now.y - before.y) / 2);
        if (gap > 5) this.zoom(next / gap, { x: (now.x + other.x) / 2, y: (now.y + other.y) / 2 }, false);
      }
      down.set(e.pointerId, now);
    });
    const up = (e: PointerEvent) => { down.delete(e.pointerId); };
    for (const name of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) el.addEventListener(name, up);
    el.addEventListener('pointerleave', e => { if (!moved) up(e); });
    el.addEventListener('wheel', e => {
      e.preventDefault();
      const by = e.deltaMode ? e.deltaY * 16 : e.deltaY;
      this.zoom(Math.exp(-Math.max(-120, Math.min(120, by)) * (e.ctrlKey ? 0.012 : 0.0025)), local(e), false);
    }, { passive: false });
    el.addEventListener('click', e => {
      if (moved) return;
      const direct = (e.target as Element).closest('[data-building-id]')?.getAttribute('data-building-id');
      if (direct) return this.events.pick(direct);
      // Small buildings are hard to hit with a finger, so take the closest one nearby.
      const p = local(e), x = this.x + (p.x - this.w / 2) / this.s, y = this.y - (p.y - this.hgt / 2) / this.s;
      let best: string | null = null, reach = ((e as PointerEvent).pointerType === 'touch' ? 22 : 10) / this.s;
      for (const b of this.layout.buildings) {
        const d = distanceTo(b.footprint, x, y);
        if (d < reach) { best = b.id; reach = d; }
      }
      if (best) this.events.pick(best);
    });
  }

  dispose() {
    cancelAnimationFrame(this.animation);
    this.observer.disconnect();
  }
}
