/** The suggested first-day route: which stops, which step, and remembering it on this device. No DOM. */
import type { Place, Places } from '../types';

const KEY = 'ned-tour-first-day';
/** A stop without a place is the main gate, where the route begins. `skipped` lists stops left out just before this one. */
export interface Stop { place: Place | null; skipped: Place[] }
export const located = (p: Place) => p.buildingId !== null;

export class Guide {
  active = false;
  index = 0;
  department: string | null = null;
  stops: Stop[] = [];
  /** Unlocated places after the last stop. */
  missed: Place[] = [];
  readonly departments: Place[];

  constructor(private places: Places) {
    this.departments = places.places.filter(p => p.type === 'department');
    let saved: { at?: unknown; department?: unknown } | null = null;
    try { saved = JSON.parse(localStorage.getItem(KEY) ?? 'null'); } catch { /* storage is off or damaged */ }
    if (this.departments.some(p => p.id === saved?.department)) this.department = saved!.department as string;
    this.plan();
    if (!saved) return;
    const index = this.stops.findIndex(s => (s.place?.id ?? 'gate') === saved.at);
    if (index >= 0) { this.active = true; this.index = index; }
  }

  private plan() {
    const list = this.places.firstDay.map(id => this.places.places.find(p => p.id === id)).filter(p => p !== undefined);
    const own = this.departments.find(p => p.id === this.department);
    if (own && !list.includes(own)) list.splice(list.findIndex(p => p.id === 'auditorium') + 1 || 1, 0, own);
    this.stops = [{ place: null, skipped: [] }];
    this.missed = [];
    for (const place of list) {
      if (!located(place)) { this.missed.push(place); continue; }
      this.stops.push({ place, skipped: this.missed });
      this.missed = [];
    }
  }

  get stop() { return this.stops[this.index]; }
  get last() { return this.index === this.stops.length - 1; }

  private save() {
    try {
      if (this.active) localStorage.setItem(KEY, JSON.stringify({ at: this.stop.place?.id ?? 'gate', department: this.department }));
      else localStorage.removeItem(KEY);
    } catch { /* it still works, but is not remembered */ }
  }
  begin() { this.active = true; this.index = 0; this.save(); }
  go(by: number) { this.index = Math.min(this.stops.length - 1, Math.max(0, this.index + by)); this.save(); }
  choose(id: string | null) { this.department = id || null; this.plan(); this.go(0); }
  exit() { this.active = false; this.index = 0; this.save(); }
}
