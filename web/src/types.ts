// Mirrors docs/DATA.md.
export type Vec2 = [number, number];
export type Confidence = 'confirmed' | 'likely' | 'approximate';

export interface Entrance { id: string; x: number; y: number; node: string }
export interface Building {
  id: string; name: string; kind: string; footprint: Vec2[];
  levels: number; height: number; entrances: Entrance[];
  confidence: { position: Confidence; look: Confidence };
  sources: string[]; note: string;
}
export interface Road { id: string; kind: 'road' | 'path'; width: number; points: Vec2[] }
export interface Gate { id: string; name: string; x: number; y: number; node: string; confidence: Confidence }
export interface Area { id: string; kind: string; polygon: Vec2[] }
export interface Layout {
  meta: { origin: { lat: number; lon: number }; attribution: string; updated: string };
  boundary: Vec2[]; buildings: Building[]; roads: Road[]; gates: Gate[]; areas: Area[];
  graph: { nodes: { id: string; x: number; y: number }[]; edges: [string, string][] };
}
export interface Place {
  id: string; name: string; aliases: string[]; type: string; buildingId: string | null;
  floor: string | number | null; room: string | null; confidence: Confidence;
  sources: string[]; checked: string; note: string;
}
export interface Task {
  id: string; title: string; keywords: string[]; placeId: string;
  bring: string[]; note: string; sources: string[];
}
export interface Places { places: Place[]; tasks: Task[]; firstDay: string[] }

/** Everything the app loads at build time; see vite.config.ts. */
export interface CampusData { layout: Layout; places: Places; fixture: boolean; models: string[] }
