/** Things to do on the way: ask a student, look at a building, greet a cat, and collect the places you have visited. */
import './interact.css';
import type { Store } from '../state';
import type { Layout, Places } from '../types';
import { isTyping } from './input';
import type { Life } from './life';

const KEY = 'ned-tour-visited', REACH = { person: 2.6, cat: 2.2, building: 9 };
type Target = { kind: 'person' | 'cat' | 'building'; id: string; label: string };

export class Interact {
  private near = document.createElement('div');
  private say = document.createElement('div');
  private button = document.createElement('button');
  private found = document.createElement('div');
  private off = new AbortController();
  private target: Target | null = null;
  private visited = new Set<string>();
  private doors: { id: string; name: string; x: number; y: number }[];
  private wait = 0;
  private quiet = 0;
  private tip = Math.floor(Math.random() * 1000);

  constructor(container: HTMLElement, layout: Layout, private places: Places, private store: Store, private life: Life) {
    // Buildings whose name is not known are left out: there would be nothing to tell.
    this.doors = layout.buildings.filter(b => !/name not confirmed/i.test(b.name)).flatMap(b => b.entrances.map(e => ({ id: b.id, name: b.name, x: e.x, y: e.y })));
    const known = new Set(this.doors.map(d => d.id));
    try { for (const id of JSON.parse(localStorage.getItem(KEY) ?? '[]')) if (known.has(id)) this.visited.add(id); } catch { /* start again */ }
    this.near.className = 'near';
    this.say.className = 'near-say';
    this.say.setAttribute('role', 'status');
    this.button.className = 'near-do';
    this.button.type = 'button';
    this.found.className = 'found';
    this.say.hidden = this.button.hidden = true;
    this.near.append(this.say, this.button);
    container.append(this.near, this.found);
    this.count();
    this.button.onclick = () => { this.act(); this.button.blur(); };
    addEventListener('keydown', e => {
      if (e.code !== 'KeyF' || e.repeat || e.ctrlKey || e.metaKey || e.altKey || isTyping(e.composedPath()[0] ?? null) || store.get().mapOpen) return;
      this.act();
    }, { signal: this.off.signal });
  }

  private count() { this.found.textContent = `Places visited: ${this.visited.size} of ${new Set(this.doors.map(d => d.id)).size}`; }

  private speak(text: string, seconds = 7) {
    this.say.textContent = text;
    this.say.hidden = false;
    this.quiet = seconds;
  }

  private act() {
    const t = this.target;
    if (!t) return;
    if (t.kind === 'building') this.store.select({ buildingId: t.id });
    else if (t.kind === 'cat') this.speak('The cat purrs.', 3);
    else {
      // Only what the campus data says, so that nobody is sent to the wrong office.
      const tasks = this.places.tasks.filter(k => this.places.places.some(p => p.id === k.placeId));
      const task = tasks[this.tip++ % tasks.length], place = this.places.places.find(p => p.id === task.placeId)!;
      this.speak(`${task.title}? Go to ${place.name}. Search for it to see the way.`);
    }
  }

  update(dt: number, x: number, y: number) {
    if (this.quiet > 0 && (this.quiet -= dt) <= 0) this.say.hidden = true;
    // Someone who was bumped does not interrupt a tip.
    const line = this.life.heard();
    if (line && this.quiet <= 0) this.speak(line, 2.2);
    if ((this.wait -= dt) > 0) return;
    this.wait = 0.2;
    const away = (o: { x: number; y: number }) => Math.hypot(o.x - x, o.y - y), { people, cats } = this.life.state();
    const door = this.doors.reduce<(typeof this.doors)[number] | null>((a, d) => (away(d) < (a ? away(a) : REACH.building) ? d : a), null);
    this.target = cats.some(c => away(c) < REACH.cat) ? { kind: 'cat', id: 'cat', label: 'Pet the cat' }
      : people.some(p => p.fade > 0.6 && away(p) < REACH.person) ? { kind: 'person', id: 'person', label: 'Ask for a campus tip' }
        : door ? { kind: 'building', id: door.id, label: `About ${door.name}` } : null;
    const label = this.target ? `F  ${this.target.label}` : '';
    if (this.button.textContent !== label) this.button.textContent = label;
    this.button.hidden = !this.target;
    if (door && !this.visited.has(door.id)) {
      this.visited.add(door.id);
      try { localStorage.setItem(KEY, JSON.stringify([...this.visited])); } catch { /* not remembered */ }
      this.count();
      this.speak(`New place found: ${door.name}`, 4);
    }
  }

  dispose() {
    this.off.abort();
    this.near.remove();
    this.found.remove();
  }
}
