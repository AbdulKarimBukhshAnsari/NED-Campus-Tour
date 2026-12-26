import type { Building, Confidence, Place, Vec2 } from '../types';

/** Buildings nobody has matched to a name yet. They are drawn quietly and get no label. */
export const isUnnamed = (b: Building) => /name not confirmed/i.test(b.name);

/** A name short enough for the map. The card always shows the full one. */
export const shortName = (name: string) => name
  .replace(/\s*\([^)]*\)/g, '').replace(/^Department of /, '').replace(/^Engr\. /, '').replace(/ and Audio Visual$/, '')
  .replace(/, University Road$/, '').replace(/Computer and Information Systems/, 'CIS').replace(/ Engineering(?= (Lab|Lecture|Class))/, '')
  .replace(/, NED Branch$/, '').replace(/ Department$/, '');

const LEVELS: Confidence[] = ['approximate', 'likely', 'confirmed'];
export const lower = (a: Confidence, b: Confidence) => LEVELS[Math.min(LEVELS.indexOf(a), LEVELS.indexOf(b))];
export const placeConfidence = (p: Place, b?: Building) => (b ? lower(p.confidence, b.confidence.position) : p.confidence);

export function centre(polygon: Vec2[]): Vec2 {
  let area = 0, x = 0, y = 0;
  polygon.forEach(([ax, ay], i) => {
    const [bx, by] = polygon[(i + 1) % polygon.length], c = ax * by - bx * ay;
    area += c; x += (ax + bx) * c; y += (ay + by) * c;
  });
  return area ? [x / (3 * area), y / (3 * area)] : polygon[0];
}

export function contains(polygon: Vec2[], x: number, y: number): boolean {
  let hit = false;
  polygon.forEach(([ax, ay], i) => {
    const [bx, by] = polygon[(i + 1) % polygon.length];
    if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) hit = !hit;
  });
  return hit;
}

/** Distance to the edge of a polygon, or 0 inside it. */
export function distanceTo(polygon: Vec2[], x: number, y: number): number {
  if (contains(polygon, x, y)) return 0;
  return Math.min(...polygon.map(([ax, ay], i) => {
    const [bx, by] = polygon[(i + 1) % polygon.length], dx = bx - ax, dy = by - ay, l = dx * dx + dy * dy;
    const t = l ? Math.min(1, Math.max(0, ((x - ax) * dx + (y - ay) * dy) / l)) : 0;
    return Math.hypot(ax + dx * t - x, ay + dy * t - y);
  }));
}
