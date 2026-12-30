import type { Layout, Vec2 } from '../types';

/** Both lanes of the main avenue, from the main gate to the roundabout. */
const LANES = ['osm-1042968598', 'osm-1042968599'], ENTER = 9, LEAVE = 18;

/** Metres from a point to a line of points. */
function away(line: Vec2[], x: number, y: number): number {
  let best = Infinity;
  for (let i = 1; i < line.length; i++) {
    const [ax, ay] = line[i - 1], ux = line[i][0] - ax, uy = line[i][1] - ay, t = Math.min(1, Math.max(0, ((x - ax) * ux + (y - ay) * uy) / (ux * ux + uy * uy || 1)));
    best = Math.min(best, Math.hypot(ax + ux * t - x, ay + uy * t - y));
  }
  return best;
}

/**
 * Tells whether the visitor is on the main avenue. It is the widest view of the campus and the heaviest to draw, so the
 * picture is made a little lighter there. One has to go farther away to leave than to enter, so it never flickers.
 */
export function avenue(layout: Pick<Layout, 'roads'>) {
  const lanes = layout.roads.filter(r => LANES.includes(r.id));
  let on = false;
  return (x: number, y: number): boolean => (on = lanes.some(r => away(r.points, x, y) < r.width / 2 + (on ? LEAVE : ENTER)));
}
