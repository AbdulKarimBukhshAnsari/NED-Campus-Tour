"""Trees, shrubs, hedges, street furniture, fountain, sports equipment and the boundary wall.

blender/run.sh blender/environment/build.py      then: python3 blender/environment/check.py
Writes two files to web/public/models/:
  environment.glb       everything, with the detailed plants. Complete on its own.
  environment-far.glb   only the plants, each with a light mesh (about a fifth of the triangles).

Level of detail. Plants are grouped by area: a square of AREA metres named by column a-d (west to east) and row 1-4
(south to north). Every plant node is called
  <group>-<species>-near-<area>-v<variant>   in environment.glb       for example tree-neem-near-b2-v1
  <group>-<species>-far-<area>-v<variant>    in environment-far.glb   for example tree-neem-far-b2-v1
Groups are tree (neem, mango, yard-tree, gulmohar, eucalyptus, date-palm, champa,
young-tree, fan-palm), shrub (bougainvillea and its -pink and -white forms, round, verge, flower-bed) and hedge (clipped). A near node and the far node of the same name hold the same plants in the same order, places and sizes, so
the app shows one of the two for each area: replace "-near-" by "-far-" in the name. Never show both.
Other nodes have no light version: prop-<name>, flat-<name> (speed bumps, covers and drains that people pass over),
wall-ac-unit, wires, litter-<area> and litter-a-<name>, boundary-wall, cricket-pitch.
sites.py builds the places with measured positions (fountain plaza, DMS garden, nets, planting at the Civil entrance, avenue strips, courts).
paving.json lists the paving of those places as polygons in campus metres, so that the app can keep grass off it.
Plants use the material "leaf-card": quads with TEXCOORD_0 and TEXCOORD_1 that the app cuts to leaf outlines (cards.py).
trunks.json, next to this file, lists every tree trunk as {x, y, r} in campus metres, so that the camera can avoid them.
prop-lamp-glow is the light under the lamp heads and is the only node with the material "lamp-glow". The app makes
everything with "lamp" in its name shine at night, so the poles are called prop-light-pole.

The ground, roads and paths are drawn by the app and are not in these files. Positions of plants and furniture are
invented; the roads, lawns, doors and sports areas they follow are from data/layout.json.
Benches, bins, poles, vehicles and other everyday things stand where placement.json says; props.py makes their shapes and
place.py fills in typical positions. Overhead wires join poles that are less than 46 m apart.
Copies share one mesh (EXT_mesh_gpu_instancing). To save draw calls, an area uses one variant of a species (two for neem).
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "landmarks"))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
sys.path.insert(0, HERE)
import campus  # noqa: E402
import foliage  # noqa: E402
import geom  # noqa: E402
import glb  # noqa: E402
import lane  # noqa: E402
import plants  # noqa: E402
import props  # noqa: E402
import sites  # noqa: E402
import west  # noqa: E402
from builder import Builder, Wall, edges  # noqa: E402
from gates import LANE, POST, gate_plan  # noqa: E402

AREA = 290  # metres
TREES = {  # species: (smallest size, largest size, crown radius, distance to the next tree, most lean in radians)
    "neem": (.84, 1.12, 5.5, 7.2, .03), "mango": (.85, 1.15, 4.2, 6.5, .02), "yard-tree": (.85, 1.2, 3.95, 5.6, .03),
    "gulmohar": (.8, 1.0, 5.5, 8, .03), "eucalyptus": (.85, 1.1, 4.15, 6.2, .03), "young-tree": (.95, 1.12, 2.0, 4.5, .04),
    "date-palm": (.85, 1.15, 2.9, 6.5, .04), "champa": (.8, 1.2, 1.95, 4.5, .04), "fan-palm": (.9, 1.1, 1.8, 4, .03)}
SHADE = ("neem", "mango", "yard-tree", "gulmohar", "eucalyptus")  # may be planted smaller where there is less room
TRUNK = {"neem": .3, "mango": .25, "yard-tree": .27, "gulmohar": .27, "date-palm": .26, "champa": .12, "eucalyptus": .2, "young-tree": .11, "fan-palm": .2}  # radius
SHRUBS = ("bougainvillea", "round", "verge", "flower-bed", "bougainvillea-pink", "bougainvillea-white")
AVENUE = ("osm-1042968598", "osm-1042968599")  # the two carriageways from the main gate to the roundabout
WEST = "osm-182032320"  # the avenue past the library and the Medical Centre
sites.KINDS |= west.KINDS
sites.FLAT += west.FLAT
sites.AWAY |= west.AWAY
OPEN = ("auditorium-plaza", "dms-garden")  # areas that sites.py furnishes: no other plants or props there
JUNCTION = (47, -24, 11.3)  # x, y, radius: open asphalt at the roundabout, as the app draws it
SEEN_DOORS = {"textile": sites.TEXTILE_DOOR, "csit-offices": (20.3, -175.0)}  # doors in the films that the map has on another side
FLOWERS = ("admin-block", "library", "mosque", "food-centre", "students-cafeteria", "auditorium", "medical", "cis-labs", "building-04")
GATE_PALM = (20.2, -413.2)  # in front of the slate wall at the south gate, outside the boundary
# Ground that the videos show without plants: the concrete street from the roundabout to the plaza, wall to wall; the paved strip in front
# of the CIS labs; the open lawn in front of the STEM centre; the
# corridor and the platform at the Civil entrance, which are a model of their own. sites.py puts there what was filmed.
APRON = [(-54.6, -73.2), (-50.4, -63.4), (-41.2, -54.9), (-23.3, -43.5), (-13.6, -37.8), (2.8, -27.3), (9.5, -17.5), (18, -22.6), (30, -26.4),
         (36.6, -27.5), (35.6, -31), (30.6, -35.6), (21.5, -46.5), (14.7, -47.7), (-23.1, -71), (-37, -74), (-48, -81)]
BARE = [APRON, [(-166, 34), (-221, 1), (-226, 10), (-171, 43)], [(-238, -13), (-226, -33), (-209, -20), (-222, 3)],
        [(-82.1, -155.0), (-79.9, -158.6), (-20.4, -121.4), (-22.6, -117.8)], [(-99.5, -162.0), (-93.6, -171.5), (-79.0, -162.4), (-85.0, -152.9)]]
LOW = [[(-316, 41), (-279, -17), (-255, -3), (-292, 56)]]  # no trees: the front of the administration block is in plain view
FILMED = (("mango", (21.6, 88.6)), ("yard-tree", (-58, 126)), ("yard-tree", (-54.5, 119.5)), ("yard-tree", (-50.5, 113)), ("yard-tree", (-46.5, 106.5)),
          ("neem", (-41, 97)), ("yard-tree", (-41, 118)), ("neem", (-52, 146)), ("yard-tree", (-158, -206)), ("neem", (-166, -219)),
          ("yard-tree", (-130, -201)), ("neem", (12.5, -1.5)), ("mango", (28.5, -10)), ("neem", (35.5, -9.5)), ("mango", (18, 3)),
          ("neem", (41, -147)), ("yard-tree", (36.5, -139.5)), ("neem", (31, -130)), ("yard-tree", (26.5, -122)))
# In the yard between Economics and Electronic, at Textile, in front of the students' facilities, round the shelter at the roundabout, in the
# dry court beside the civil labs.
GOALS = [(339.4, -84.7), (362.4, -177.9)]
FIELDS = [((-62, 222), 34)]  # (middle, reach) of open ground that the map does not mark as a lawn


class Space:
    """What is where. Distances are to edges, so 0 means touching."""

    def __init__(self, layout):
        self.layout = layout
        self.ring = geom.clean(layout["boundary"])
        self.buildings = [geom.clean(b["footprint"]) for b in layout["buildings"]]
        self.boxes = [(min(x for x, _ in p), min(y for _, y in p), max(x for x, _ in p), max(y for _, y in p)) for p in self.buildings]
        self.entrances = [(e["x"], e["y"]) for b in layout["buildings"] for e in b["entrances"]]
        self.fronts = []  # (door, direction out of the building)
        for b, p in zip(layout["buildings"], self.buildings):
            for e in b["entrances"]:
                q = (e["x"], e["y"])
                self.fronts.append((q, min(edges(p), key=lambda w: geom.seg_dist(q, w.a, w.b)[0]).n, b))
        for i, q in SEEN_DOORS.items():
            b, p = next((b, p) for b, p in zip(layout["buildings"], self.buildings) if b["id"] == i)
            self.entrances.append(q)
            self.fronts.append((q, min(edges(p), key=lambda w: geom.seg_dist(q, w.a, w.b)[0]).n, b))
        self.gates = [(g["x"], g["y"]) for g in layout["gates"]]
        nodes = {n["id"]: (n["x"], n["y"]) for n in layout["graph"]["nodes"]}
        self.cells = {}
        for r in layout["roads"]:
            for a, b in zip(r["points"], r["points"][1:]):
                self._add(tuple(a), tuple(b), r["width"] / 2, "road" if r["kind"] == "road" else "path")
        for a, b in layout["graph"]["edges"]:
            self._add(nodes[a], nodes[b], .3, "path")
        self._add(JUNCTION[:2], JUNCTION[:2], JUNCTION[2], "road")
        self.areas = {k: [geom.clean(a["polygon"]) for a in layout["areas"] if a["kind"] == k] for k in ("grass", "sports", "parking", "plaza")}
        self.open = [geom.clean(a["polygon"]) for a in layout["areas"] if a["id"] in OPEN]
        self.taken, self.fixed, self.porches = {}, {}, {}
        with open(os.path.join(HERE, "porches.json"), encoding="utf-8") as f:  # steps, porches and gardens of the building models
            for q in json.load(f):
                self.fix(tuple(q), 1.4)
                self.porches.setdefault((q[0] // 10, q[1] // 10), []).append(q)
        self.wires = []

    def kept_out(self, q, room=0):
        return any(geom.inside(p, q) or room and geom.edge_dist(p, q) < room for p in self.open)

    def fix(self, q, r):
        """Keeps trunks and posts at least r away from q, a part of something in sites.py. Crowns may reach over it."""
        self.fixed.setdefault((int(q[0] // 10), int(q[1] // 10)), []).append((q, r))

    def porch(self, q):
        """Distance to the closest porch, step or small garden that belongs to a building model."""
        c = (int(q[0] // 10), int(q[1] // 10))
        return min((math.dist(q, p) for i in (-1, 0, 1) for j in (-1, 0, 1) for p in self.porches.get((c[0] + i, c[1] + j), ())), default=10)

    def bumps(self, q, less=0.0):
        c = (int(q[0] // 10), int(q[1] // 10))
        return any(math.dist(q, p) < r - less for i in (-1, 0, 1) for j in (-1, 0, 1) for p, r in self.fixed.get((c[0] + i, c[1] + j), ()))

    def _add(self, a, b, half, kind):
        n = max(1, math.ceil(math.dist(a, b) / 8))
        done = set()
        for k in range(n + 1):
            x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    c = (int(x // 12) + i, int(y // 12) + j)
                    if c not in done:
                        done.add(c)
                        self.cells.setdefault(c, []).append((a, b, half, kind))

    def way(self, q, kind):
        """Distance to the closest road or walkway edge (at most about 12 m away)."""
        return min((geom.seg_dist(q, a, b)[0] - h for a, b, h, k in self.cells.get((int(q[0] // 12), int(q[1] // 12)), ()) if k == kind), default=12)

    def walkers(self, q):
        """Distance to the closest line of the walkway graph."""
        return min((geom.seg_dist(q, a, b)[0] for a, b, h, _ in self.cells.get((int(q[0] // 12), int(q[1] // 12)), ()) if h == .3), default=12)

    def building(self, q, reach=12):
        d = reach
        for p, (x0, y0, x1, y1) in zip(self.buildings, self.boxes):
            if x0 - d < q[0] < x1 + d and y0 - d < q[1] < y1 + d:
                d = min(d, 0 if geom.inside(p, q) else geom.edge_dist(p, q))
        return d

    def free(self, q, road, path, building, spacing, entrance=4, edge=2.0, sports=True, parking=True):
        if self.kept_out(q, 1) or self.bumps(q) or not geom.inside(self.ring, q) or geom.edge_dist(self.ring, q) < edge:
            return False
        if self.way(q, "road") < road or self.way(q, "path") < path or self.building(q) < building:
            return False
        if any(math.dist(q, e) < entrance for e in self.entrances) or any(math.dist(q, g) < 11 for g in self.gates):
            return False
        for kind, on in (("sports", sports), ("parking", parking)):
            if on and any(geom.inside(p, q) or geom.edge_dist(p, q) < 1.2 for p in self.areas[kind]):
                return False
        c = (int(q[0] // 10), int(q[1] // 10))
        return all(math.dist(q, p) >= max(spacing, r) for i in (-1, 0, 1) for j in (-1, 0, 1)
                   for p, r in self.taken.get((c[0] + i, c[1] + j), ()))

    def hides_front(self, q, crown):
        """True if a tree here would stand between a door and someone who looks at it from the road."""
        for e, n, _ in self.fronts:
            x, y = q[0] - e[0], q[1] - e[1]
            if -1 < x * n[0] + y * n[1] < 12 and abs(x * n[1] - y * n[0]) < 2 + crown * .5:
                return True
        return False

    def clear(self, q, u, half, deep, gap=.55, wall=.6, door=2.0, near=.8, parking=True):
        """True if a rectangle with half sizes half (along u) and deep is off all ways, buildings, doors and things."""
        for s in (-1, -.5, 0, .5, 1):
            for t in (-1, 0, 1):
                z = (q[0] + u[0] * half * s - u[1] * deep * t, q[1] + u[1] * half * s + u[0] * deep * t)
                if self.kept_out(z) or self.bumps(z, .4) or min(self.way(z, "road"), self.way(z, "path")) < gap or self.building(z) < wall or not geom.inside(self.ring, z) or \
                        geom.edge_dist(self.ring, z) < 1 or any(math.dist(z, e) < door for e in self.entrances) or \
                        any(math.dist(z, g) < 9 for g in self.gates) or \
                        any(math.dist(z, p) < near for i in (-1, 0, 1) for j in (-1, 0, 1)
                            for p, _ in self.taken.get((int(z[0] // 10) + i, int(z[1] // 10) + j), ())) or \
                        any(geom.inside(p, z) for k in (("sports", "parking") if parking else ("sports",)) for p in self.areas[k]):
                    return False
        return True

    def open_lawn(self, q):
        """True where a hedge may stand: inside the boundary, away from entrances, sports areas, parking and tree trunks."""
        return not self.kept_out(q, .5) and not self.bumps(q, .3) and self.porch(q) > 1.7 and geom.inside(self.ring, q) and geom.edge_dist(self.ring, q) > 1 and all(math.dist(q, e) > 3.2 for e in self.entrances) and \
            not any(geom.inside(p, q) for k in ("sports", "parking") for p in self.areas[k]) and \
            all(math.dist(q, p) > min(r, 1.0) for i in (-1, 0, 1) for j in (-1, 0, 1)
                for p, r in self.taken.get((int(q[0] // 10) + i, int(q[1] // 10) + j), ()))

    def take(self, q, r=1.0):
        self.taken.setdefault((int(q[0] // 10), int(q[1] // 10)), []).append((q, r))


class Scene:
    def __init__(self):
        self.copies = {}

    def put(self, kind, q, turn=0.0, size=1.0, tint=(1, 1, 1), lean=(0, 0), high=0):
        s = size if isinstance(size, tuple) else (size,) * 3
        self.copies.setdefault(kind, []).append((q[0], q[1], high, turn, s, tint, lean))


def walk(points, step, start=0.0):
    """Points every step metres along a line, with the direction there."""
    left = start
    for a, b in zip(points, points[1:]):
        l = math.dist(a, b)
        if l < 1e-6:
            continue
        u = ((b[0] - a[0]) / l, (b[1] - a[1]) / l)
        while left <= l:
            yield (a[0] + u[0] * left, a[1] + u[1] * left), u
            left += step
        left -= l


def tint(rng, k=.16):
    g = rng.uniform(1 - k, 1 + k * .5)
    return (g * rng.uniform(.95, 1.1), g, g * rng.uniform(.9, 1.04))


def leaf_tint(rng):
    """From the deep green of old trees to fresh yellow-green."""
    t, g = rng.random() ** 1.4, rng.uniform(.88, 1.06)
    return ((.86 + .42 * t) * g, (.9 + .2 * t) * g, (1.0 - .2 * t) * g)


def plant_tree(sc, sp, rng, kind, q, **k):
    """Plants a tree if its crown stays off the buildings and its trunk off everything else. Shade trees shrink to fit."""
    small, large, crown, gap, lean = TREES[kind]
    size = rng.uniform(small, large)
    if any(geom.inside(p, q) for p in LOW) and kind != "date-palm":
        return False
    for s in (size, .72, .6) if kind in SHADE else (size,):
        c = crown * s
        low = c + .3 if kind == "champa" or kind in SHADE and s < .9 else 0  # leaves at the height of a head
        need = dict(road=max(2.2 if kind == "date-palm" else 1.4, low), path=max(1.0, low), building=c + .1, spacing=gap * min(1, s + .1))
        if not sp.kept_out(q, c * .8) and sp.porch(q) > 1.2 and sp.free(q, **(need | k)) and not sp.hides_front(q, c) and \
                (kind == "champa" or all(geom.seg_dist(q, a[:2], b[:2])[0] > c * .25 + .3 for a, b in sp.wires)):
            break
    else:
        return False
    sp.take(q, {"champa": 4, "young-tree": 3}.get(kind, 5.2 * min(1, s + .15)))
    sc.put(kind, q, rng.uniform(0, 6.28), (s, s, s * rng.uniform(1, 1.12)), leaf_tint(rng), (rng.uniform(0, lean), rng.uniform(0, 6.28)))
    return True


def plant_shrub(sc, sp, rng, q):
    if sp.porch(q) < 2.5:
        return
    sp.take(q, 1)
    sc.put(rng.choice(("bougainvillea", "bougainvillea", "round")), q, rng.uniform(0, 6), rng.uniform(.75, 1.25), tint(rng))


def reserve(sp, item):
    """Keeps the place of an item from placement.json free of trees, hedges and other things."""
    if item["type"] not in props.TYPES:
        raise SystemExit(f"placement.json: unknown type {item['type']}")
    _, _, half, deep, room = props.TYPES[item["type"]]
    if room:
        a, (u, v) = math.radians(item["angle"]), (max(0, half - .3), max(0, deep - .3))
        for s in (-1, 0, 1) if u > .3 else (0,):
            for t in (-1, 0, 1) if v > .3 else (0,):
                sp.take((item["x"] + math.cos(a) * u * s - math.sin(a) * v * t, item["y"] + math.sin(a) * u * s + math.cos(a) * v * t), room)


def furnish(layout, sc, sp, rng):
    """Puts everything from placement.json in place and hangs wires between neighbouring poles. Lamps make room for
    what was seen, and typical things make room for lamps (place.py works in the same order)."""
    with open(os.path.join(HERE, "placement.json"), encoding="utf-8") as f:
        items = sorted(json.load(f)["items"], key=lambda i: i["source"] != "seen")
    poles, lit = [], False
    for i in items:
        if i["source"] != "seen" and not lit:
            lamps(layout, sp, sc)
            lit = True
        reserve(sp, i)
        q, turn, size, colour = (i["x"], i["y"]), math.radians(i["angle"]), (1, 1, 1), tint(rng, .1)
        if i["type"] == "speed-bump":
            size = (i.get("width", 5), 1, 1)
        elif i["type"].startswith("car-"):
            colour = rng.choice(((.8, .8, .78), (.78, .78, .77), (.42, .44, .46), (.5, .51, .52), (.03, .032, .035), (.2, .21, .22), (.6, .6, .58), (.075, .012, .012), (.02, .04, .08), (.36, .33, .27)))
        elif i["type"] == "motorbike":
            colour = rng.choice(((1, 1, 1), (1, 1, 1), (.5, .5, .55)))
        elif i["type"] == "electric-pole":
            poles.append((*q, turn))
        sc.put(i["type"], q, turn, size, colour, high=i.get("height", 0))
    if not lit:
        lamps(layout, sp, sc)
    # Shortest links that join the poles, none longer than a normal span or across a building.
    links = sorted((math.dist(a[:2], c[:2]), k, m) for k, a in enumerate(poles) for m, c in enumerate(poles) if k < m and math.dist(a[:2], c[:2]) < 46)
    group = list(range(len(poles)))
    for _, k, m in links:
        a, c = poles[k], poles[m]
        if group[k] != group[m] and all(sp.building((a[0] + (c[0] - a[0]) * t / 12, a[1] + (c[1] - a[1]) * t / 12), 3) > 1.2 for t in range(13)):
            group = [group[k] if g == group[m] else g for g in group]
            sp.wires.append((a, c))


def lamps(layout, sp, sc):
    """Street lamps along the roads, on alternating sides."""
    done = []
    for r in sorted((r for r in layout["roads"] if r["kind"] == "road" and r["id"] not in AVENUE), key=lambda r: -r["width"]):
        off = r["width"] / 2 + .95
        for k, (q, u) in enumerate(walk([tuple(q) for q in r["points"]], 27, 9)):
            for s in ((1, -1) if k % 2 else (-1, 1)):
                z = (q[0] - u[1] * off * s, q[1] + u[0] * off * s)
                if all(math.dist(z, p) > 14 for p in done) and sp.free(z, .55, .7, 1.2, 0, entrance=3, edge=.8, sports=False, parking=False):
                    done.append(z)
                    sp.take(z, 2.6)
                    sc.put("lamp", z, math.atan2(u[1], u[0]) + (math.pi if s > 0 else 0))
                    break


def line_gap(q, line):
    return min(geom.seg_dist(q, m, n)[0] for m, n in zip(line, line[1:]))


def median_side(q, u, other):
    """1 if the median lies to the left of the direction u, otherwise -1."""
    return 1 if line_gap((q[0] - u[1], q[1] + u[0]), other) < line_gap(q, other) else -1


def avenue(layout, sc, sp, rng):
    """Plants of the main avenue as in the videos: clipped shrubs, flowering bushes and a few small trees on the median,
    shade trees and bushes between kerb and footpath, more trees behind the footpath. The strips are in sites.py."""
    a, c = ([tuple(p) for p in next(r for r in layout["roads"] if r["id"] == i)["points"]] for i in AVENUE)
    for line, other in ((a, c), (c, a)):
        for q, u in walk(line, 1, 3):
            s = median_side(q, u, other)

            def out(o):
                return (q[0] + u[1] * o * s, q[1] - u[0] * o * s)
            if line is a and rng.random() < .1:
                plant_tree(sc, sp, rng, "young-tree", out(-line_gap(q, other) / 2), road=1.5, entrance=0, spacing=rng.uniform(6, 9))
            if rng.random() < .3:
                plant_tree(sc, sp, rng, rng.choice(("neem", "neem", "mango", "yard-tree")), out(3 + rng.uniform(1.0, 2.4)), spacing=rng.uniform(6, 8))
            if rng.random() < .25:
                plant_tree(sc, sp, rng, rng.choice(("neem", "yard-tree", "eucalyptus")), out(3 + rng.uniform(8, 10)), spacing=rng.uniform(6.5, 8.5))
        for row, step, chance in ((1.7, 1.2, .92), (3.1, 2.1, .5), (7.7, 1.9, .7)):
            for q, u in walk(line, step, 4):
                s = median_side(q, u, other)
                o, k = 3 + row + rng.uniform(-.1, .2), rng.uniform(.75, 1.25)
                z = (q[0] + u[1] * o * s, q[1] - u[0] * o * s)
                if rng.random() < chance and all(math.dist(z, e) > 5 for e in sp.entrances) and all(math.dist(z, g) > 20 for g in sp.gates) and \
                        sp.clear(z, u, .55 * k, .55 * k, .75, .8, near=.75):
                    sp.take(z, .9)
                    sc.put("verge", z, rng.uniform(0, 6.28), (k, k, k * rng.uniform(.8, 1.35)), tint(rng))
    for n, (q, u) in enumerate(walk(a, 1.35, 4)):
        o, s = line_gap(q, c) / 2, median_side(q, u, c)
        z = (q[0] - u[1] * o * s, q[1] + u[0] * o * s)
        if all(math.dist(z, g) > 12 for g in sp.gates) and sp.clear(z, u, .4, .4, .55, .8, near=.8):
            sp.take(z, .9)
            sc.put(("round", "round", "bougainvillea-pink", "round", "round", "bougainvillea-white")[n // 3 % 6], z, rng.uniform(0, 6.28), .62 if n // 3 % 3 == 2 else (.68, .68, .8), tint(rng, .08))


def beds(sc, sp, rng):
    """Flower beds beside the doors of the best known buildings and inside the main gate."""
    def bed(q, u):
        if sp.clear(q, u, .8, .45, .4, .5, door=2.4, near=1.0):
            for x in (-.5, .5):
                sp.take((q[0] + u[0] * x, q[1] + u[1] * x), .6)
            sc.put("flower-bed", q, math.atan2(u[1], u[0]) + rng.choice((0, math.pi)), (1, 1, rng.uniform(.85, 1.15)), tint(rng, .08))
    for e, n, b in sp.fronts:
        if b["id"] in FLOWERS:
            u = (-n[1], n[0])
            for s in (1, -1):
                for k in range(5):
                    o = 3.6 + 1.55 * k
                    bed((e[0] + u[0] * o * s + n[0] * 1.15, e[1] + u[1] * o * s + n[1] * 1.15), u)
    for i in AVENUE:
        pts = [tuple(p) for p in next(r for r in sp.layout["roads"] if r["id"] == i)["points"]]
        g = sp.gates[0]
        for q, u in walk(pts, 1.6, .5):
            if 10 < math.dist(q, g) < 34:
                for s in (1, -1):
                    bed((q[0] - u[1] * 4.1 * s, q[1] + u[0] * 4.1 * s), u)


def field(sc, sp, rng, c, reach):
    """Garden on open ground: shade trees round it, a clipped hedge along the ways that border it, some bushes. Its benches
    are in placement.json."""
    spots = [(c[0] + x, c[1] + y) for x in range(-reach, reach + 1, 3) for y in range(-reach, reach + 1, 3) if math.hypot(x, y) < reach]
    rng.shuffle(spots)
    for q in spots:
        q = (q[0] + rng.uniform(-1.3, 1.3), q[1] + rng.uniform(-1.3, 1.3))
        if math.dist(q, c) > 7 and plant_tree(sc, sp, rng, rng.choice(("neem", "yard-tree", "gulmohar", "champa", "mango")), q, spacing=8):
            continue
        if rng.random() < .16 and sp.free(q, 1.3, 1.3, 1.5, 2.5):
            plant_shrub(sc, sp, rng, q)
    for r in sp.layout["roads"]:
        for q, u in walk([tuple(p) for p in r["points"]], 1.5, .8):
            for s in (1, -1):
                o = r["width"] / 2 + 1.0
                z = (q[0] - u[1] * o * s, q[1] + u[0] * o * s)
                if math.dist(z, c) < reach + 4 and sp.clear(z, u, .85, .3, .45, .8, door=3.2, near=.9) and sp.open_lawn(z):
                    sc.put("clipped", z, math.atan2(u[1], u[0]), (.98, 1, rng.uniform(.95, 1.05)), tint(rng, .05))


def place_sites(layout, sp, sc):
    """Everything from sites.py, minus the pieces that would stand in a way. Call this before anything else is placed."""
    rng, mine, area = random.Random(12), Scene(), {a["id"]: a["polygon"] for a in layout["areas"]}
    a, c = ([tuple(p) for p in next(r for r in layout["roads"] if r["id"] == i)["points"]] for i in AVENUE)
    sites.paved.clear()
    sites.plaza(mine, sp, area["auditorium-plaza"])
    sites.nets(mine, sp)
    sites.bed(mine)
    sites.garden(mine, sp, rng)
    sites.terrace(mine, sp, layout)
    sites.avenue_strips(mine, sp, a, c, median_side, walk, False)
    sites.avenue_strips(mine, sp, c, a, median_side, walk, True)
    sites.courts(mine, sp, area["sports-court"])
    sites.library_walk(mine, sp)
    sites.lawns(mine, sp, rng)
    sites.car_shade(mine, sp, rng)
    sites.hostel_lane(mine, sp, [tuple(p) for p in next(r for r in layout["roads"] if r["id"] == "osm-803327763")["points"]], rng)
    sites.textile_entrance(mine)
    west.entrance(mine, sp, layout, walk, rng)
    west.canteen(mine, layout, rng)
    west.car_park_way(mine, sp, layout, walk)
    sites.parking_street(mine, rng)
    sites.yards(mine, rng)
    sites.civil(mine, rng)
    west.civil_board(mine)
    west.shelter(mine)
    sites.labs_court(mine)
    mine.put("date-palm", GATE_PALM, 1, 1.05)
    sp.open += [geom.clean(q) for q in sites.courtyards(mine, sp, rng)]
    for q, u in walk(a, 27, 14):  # tall lamps on the median
        o, s = line_gap(q, c) / 2, median_side(q, u, c)
        mine.put("lamp-double", (q[0] - u[1] * o * s, q[1] + u[0] * o * s), math.atan2(u[1], u[0]))
    shapes = {k: make() for k, (make, _) in sites.KINDS.items()}
    lost = sites.settle(sp, mine, shapes, sc)
    sp.open += [geom.clean(p) for p in BARE]
    return shapes, lost


def boundary_wall(layout, sp, out):
    """Wall pieces along the boundary, open at the gates and wherever a road, walkway or building is in the way. `out` is the
    middle of the north-west lane, which has walls of its own until it is clear of the boundary."""
    ring, pieces = sp.ring, []
    marks = []  # (point, unit, length of the sample)
    for w in edges(ring):
        n = max(1, round(w.L / .5))
        marks += [(w.xy(w.L * (k + .5) / n), w, w.L * k / n, w.L * (k + 1) / n) for k in range(n)]
    room = .75  # half a sample, half a pier and a little air
    ok = [min(sp.way(q, "road"), sp.way(q, "path"), sp.building(q, 3)) > room for q, *_ in marks]
    size = len(marks)
    for g in layout["gates"]:
        plan = gate_plan(layout, g)
        gw, posts, q0 = plan["wall"], plan["posts"], plan["q"]
        if not plan["skew"]:
            for i, (q, *_) in enumerate(marks):
                s, d = (q[0] - gw.a[0]) * gw.u[0] + (q[1] - gw.a[1]) * gw.u[1], abs((q[0] - gw.a[0]) * gw.n[0] + (q[1] - gw.a[1]) * gw.n[1])
                if d < 3 and posts[0] - POST - .2 < s < posts[-1] + POST + .2:
                    ok[i] = False
            continue
        # The road runs almost along the boundary: join both posts to the wall with short pieces.
        i0 = min(range(size), key=lambda i: math.dist(marks[i][0], q0))
        d = plan["dir"]
        ahead = 1 if (marks[(i0 + 4) % size][0][0] - q0[0]) * d[0] + (marks[(i0 + 4) % size][0][1] - q0[1]) * d[1] > 0 else -1

        def side(q):
            return (q[0] - q0[0]) * gw.u[0] + (q[1] - q0[1]) * gw.u[1]
        i, back = i0, i0
        while abs(side(marks[i][0])) < LANE - .7 and abs(i - i0) < 120:
            ok[i % size] = False
            i += ahead
            i %= size
        beside = g["id"] == "gate-ku"
        while lane.apart(out, marks[back][0]) < lane.LEFT + 2 * lane.THICK + .3 if beside else math.dist(marks[back][0], q0) < plan["join"]:
            ok[back] = False
            back = (back - ahead) % size
        for m in (marks[i][0], marks[back][0])[:1 if beside else 2]:
            s = LANE if side(m) > 0 else -LANE
            p, start = gw.xy(s + math.copysign(POST * .5, s)), None
            for q, _ in list(walk([p, m], .25)) + [(m, 0)]:  # open where a way crosses the short piece
                free = sp.way(q, "path") > .5
                if free and q != m:
                    start = start or q
                elif start:
                    if math.dist(start, q) > .5:
                        pieces.append((start, q))
                    start = None
    # Join samples that follow each other on the same edge.
    run = None
    for good, (q, w, a, c) in zip(ok + [False], marks + [marks[0]]):
        if run and (not good or w is not run[0]):
            if run[2] - run[1] > .8:
                pieces.append((run[0].xy(run[1]), run[0].xy(run[2])))
            run = None
        if good:
            run = [w, run[1] if run else a, c]
    return pieces, 1 - sum(ok) / size


def wall_mesh(pieces):
    """Cream rendered wall: piers with caps, and between them panels that are never quite the same height, depth or tone."""
    b, rng = Builder("boundary-wall"), random.Random(40)
    for p, q in pieces:
        w = Wall(p, q)
        n = max(1, round(w.L / 3.4))
        for k in range(n):
            s0, s1 = w.L * k / n, w.L * (k + 1) / n
            off, top, tone = rng.uniform(-.012, .012), 1.92 + rng.uniform(-.035, .035), rng.choice(("wall0", "wall1", "wall2", "wall1", "wall3"))
            m = s0 + (s1 - s0) * rng.uniform(.35, .65)
            for x0, x1 in ((s0, m), (m, s1)):  # the render was put on in two goes
                d = off + rng.uniform(-.006, .006)
                b.box(tone, w, x0, x1, -.1 + d, .1 + d, .34, top, "tblr")
                tone = tone if rng.random() < .7 else "wall1"
            b.box("plinth", w, s0, s1, -.15, .15, 0, .34 + rng.uniform(-.02, .02), "blr")
            b.box("coping", w, s0, s1, -.17 + off, .17 + off, top, top + .09, "lr")
            for side in (-1, 1):
                for _ in range(rng.randint(0, 2)):  # rain marks below the coping, patches of new render
                    x, h, v = rng.uniform(s0 + .4, s1 - .6), rng.uniform(.3, 1.1), rng.uniform(.1, .5)
                    y, z = side * .121 + off, top - h if rng.random() < .6 else rng.uniform(.4, 1.0)
                    f = [w.p(x, y, z), w.p(x + v, y, max(.37, z + rng.uniform(-.05, .1))), w.p(x + v * .9, y, min(top, z + h)), w.p(x + .04, y, min(top, z + h))]
                    b.face(rng.choice(("stain", "stain", "patch")), *(f if side > 0 else f[::-1]))
        for k in range(n + 1):
            s = min(max(w.L * k / n, .17), max(.17, w.L - .17))
            h = 2.16 + rng.uniform(-.02, .02)
            b.box("pier", w, s - .17, s + .17, -.19, .19, 0, h, "bt")
            b.box("coping", w, s - .23, s + .23, -.25, .25, h, h + .07, "")
            b.box("pier", w, s - .13, s + .13, -.15, .15, h + .07, h + .13, "b")
    return b


WALL = {k: foliage.rgb(v) for k, v in {"wall0": "CDBD9F", "wall1": "C7B699", "wall2": "BFAE92", "wall3": "D1C4A9", "pier": "C2B294", "coping": "9A8D78",
                                      "plinth": "9C8E77", "stain": "AB9C81", "patch": "BDB4A2"}.items()}


def main():
    rng = random.Random(1921)
    layout = campus.load()
    north_west, layout = lane.lane(layout), lane.without(layout)
    sp, sc = Space(layout), Scene()
    shapes, lost = place_sites(layout, sp, sc)
    print("  left out, and what is in the way:", {" ".join(k): v if len(v) < 8 else len(v) for k, v in lost.items()})
    singles = []
    furnish(layout, sc, sp, rng)
    # Sports areas.
    for a in layout["areas"]:
        if a["kind"] != "sports":
            continue
        q = geom.clean(a["polygon"])
        c = (sum(x for x, _ in geom.grid(q, 3)) / len(geom.grid(q, 3)), sum(y for _, y in geom.grid(q, 3)) / len(geom.grid(q, 3)))
        if a["id"] == "cricket-ground":
            c, turn = sites.middle(q), 0  # the app paints the pitch there, from north to south
            singles.append(("cricket-pitch", plants.cricket_pitch(), c, turn))
        elif a["id"] == "football-ground":
            # Ends of the pitch that the app paints inside the running track, about 53 x 96 m.
            for z, o in ((GOALS[0], GOALS[1]), (GOALS[1], GOALS[0])):
                sc.put("goal", z, math.atan2(o[1] - z[1], o[0] - z[0]) - math.pi / 2)
        elif a["id"] == "sports-court":  # two courts; where the hoops stand is a guess
            (x, y), (co, si), half = sites.frame(q)
            print(f"  courts: middle ({x:.1f}, {y:.1f}), half width {half:.1f}")
            for m in (-8.3, 8.3):
                for k in (-12.98, 12.98):  # as the app paints them: 25.4 m long, 8.3 m to each side of the middle
                    sc.put("hoop", (x + co * k - si * m, y + si * k + co * m), math.atan2(si, co) + (math.pi / 2 if k > 0 else -math.pi / 2))
    beds(sc, sp, rng)
    avenue(layout, sc, sp, rng)
    for kind, q in FILMED + tuple(("neem", q) for q in sites.CIVIL_TREES):
        if not any(plant_tree(sc, sp, rng, kind, (q[0] + d * math.cos(a), q[1] + d * math.sin(a)), spacing=4.6) for d in (0, 1, 2, 3, 4) for a in range(0, 6)):
            print("  no room for the filmed", kind, q)
    # Trees along the roads.
    roads = sorted((r for r in layout["roads"] if r["kind"] == "road"), key=lambda r: -r["width"])
    for n, r in enumerate(roads):
        pts = [tuple(q) for q in r["points"]]
        if r["id"] in AVENUE:
            continue
        kinds = ["eucalyptus", "eucalyptus", "neem", "mango"] if r["id"] == WEST else ["neem", "neem", "neem", "mango", "yard-tree", "yard-tree", "gulmohar"]
        for s in (1, -1):
            for q, u in walk(pts, 4.6, 5 + (s > 0) * 2):
                if rng.random() < .85:
                    along, off = rng.uniform(-1.2, 1.2), r["width"] / 2 + 1.6 + rng.uniform(0, 2.2)
                    plant_tree(sc, sp, rng, rng.choice(kinds), (q[0] + u[0] * along - u[1] * off * s, q[1] + u[1] * along + u[0] * off * s), spacing=rng.uniform(6, 7.6) if r["width"] >= 6 else rng.uniform(7, 9.5))
    # Hedges along the lawns, then shade trees and flowering bushes on them.
    for q in sp.areas["grass"]:
        for w in edges(geom.offset(q, -.7)):
            n = max(1, round(w.L / 1.5))
            good = [all(sp.way(z, "road") > .5 and sp.way(z, "path") > .75 and sp.building(z) > .6 and sp.open_lawn(z)
                        for t in (0, .5, 1) for d in (-.35, .35) for z in [w.xy(w.L * (k + t) / n, d)]) for k in range(n)]
            k = 0
            while k < n:
                m = k
                while m < n and good[m] and m - k < 5:
                    m += 1
                if m - k > 1:
                    high = rng.uniform(.95, 1.08)
                    for i in range(k, m):  # pieces are 1.6 m long and overlap a little
                        sc.put("clipped", w.xy(w.L * (i + .5) / n), math.atan2(w.u[1], w.u[0]) + rng.choice((0, math.pi)), (w.L / n / 1.55, 1, high), tint(rng, .05))
                k = max(m, k + 1)
        spots = geom.grid(q, 4)
        rng.shuffle(spots)
        for z in spots:
            z = (z[0] + rng.uniform(-1, 1), z[1] + rng.uniform(-1, 1))
            if geom.inside(q, z) and geom.edge_dist(q, z) > 2:
                if not plant_tree(sc, sp, rng, rng.choice(["neem", "yard-tree", "mango", "gulmohar", "champa"]), z) and rng.random() < .4 and sp.free(z, 1.5, 1.7, 1.4, 2.5):
                    plant_shrub(sc, sp, rng, z)
    for c, reach in FIELDS:
        field(sc, sp, rng, c, reach)
    # Shade trees and bushes beside the buildings, to the side of the doors.
    for e, n, b in sp.fronts:
        u = (-n[1], n[0])
        for s in (1, -1):
            for along, out in ((9, 5.5), (17, 6), (25, 6)):
                along, out = along + rng.uniform(-1.5, 1.5), out + rng.uniform(-.8, 1.5)
                q = (e[0] + u[0] * along * s + n[0] * out, e[1] + u[1] * along * s + n[1] * out)
                if rng.random() < .48:
                    plant_tree(sc, sp, rng, rng.choice(("neem", "neem", "yard-tree", "mango", "yard-tree")), q)
            for along in (5, 6.6, 8.2, 11, 12.8):
                q = (e[0] + u[0] * along * s + n[0] * 1.6, e[1] + u[1] * along * s + n[1] * 1.6)
                if rng.random() < .5 and sp.free(q, 1.5, 1.7, 1.3, 1.5):
                    plant_shrub(sc, sp, rng, q)
    # A loose scatter on the open ground, and a line inside the boundary wall.
    pts = sp.ring + [sp.ring[0]]
    for q, u in walk(pts, 95, 6):
        d = rng.uniform(4.2, 6)
        plant_tree(sc, sp, rng, rng.choice(["neem", "yard-tree", "eucalyptus"]), (q[0] - u[1] * d, q[1] + u[0] * d), edge=3.4)
    spots = geom.grid(sp.ring, 6)
    rng.shuffle(spots)
    spots.sort(key=lambda z: sp.building(z, 22) >= 22)  # first between the buildings, where people walk
    room = 0
    for z in spots:
        z = (z[0] + rng.uniform(-2, 2), z[1] + rng.uniform(-2, 2))
        if room and rng.random() < .85 and plant_tree(sc, sp, rng, rng.choice(["neem", "neem", "yard-tree", "yard-tree", "mango", "champa"]), z, spacing=6.5):
            room -= 1
        elif rng.random() < .018 and sp.free(z, 1.5, 1.7, 1.4, 3):
            plant_shrub(sc, sp, rng, z)
    # Dry leaves and stones under some trees, kept off roads and paths.
    for kind in ("neem", "mango", "gulmohar"):
        for c in list(sc.copies.get(kind, ())):
            room = min(sp.way(c[:2], "road"), sp.way(c[:2], "path")) - .1
            if room > .75 and rng.random() < .5:
                sc.put("litter", c, rng.uniform(0, 6.28), min(1.5, room, rng.uniform(1, 1.5)))
    # The outline and the north-west lane cross at a flat angle, so a few plants of the line along the wall stand in the lane.
    for kind, copies in sc.copies.items():
        kept = [c for c in copies if lane.apart(north_west, c[:2]) > lane.LEFT + 1]
        if len(kept) < len(copies):
            print(f"  {kind}: {len(copies) - len(kept)} left out for the north-west lane")
            copies[:] = kept
    export(layout, sp, sc, singles, shapes, north_west)


def export(layout, sp, sc, singles, shapes, out):
    plain = {"lamp": ("prop-light-pole", plants.lamp()), "goal": ("prop-goal", plants.goal())}
    plain |= {k: (name, make()) for k, (make, name, *_) in props.TYPES.items() if k in sc.copies}
    plain |= {k: (sites.KINDS[k][1], shapes[k]) for k in shapes if k in sc.copies}
    plain["bench-white"] = ("prop-bench-white", plants.bench())
    trunks = [{"x": round(c[0], 2), "y": round(c[1], 2), "r": round(TRUNK[k] * c[4][0], 2)} for k in TREES for c in sc.copies.get(k, ())]
    with open(os.path.join(HERE, "trunks.json"), "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(map(json.dumps, trunks)) + "\n]\n")
    west, south = min(x for x, _ in sp.ring), min(y for _, y in sp.ring)
    near, far, meshes = [], [], {}
    for kind, copies in sorted(sc.copies.items()):
        if kind in plain:
            name, shape = plain[kind]
            near.append(dict(name=name, mesh=shape.arrays(), copies=copies, double=kind in ("rubbish", "leaf-pile", "planter", "dustbin-drum", "pot", "clay-pot", "bowl", "ground-fence", "mesh-fence", "yellow-shrub", "canteen-roof", "cage-net", "cage-top")))
            if kind == "lamp":
                near.append(dict(name="prop-lamp-glow", mesh=plants.lamp(True).arrays(), copies=copies, glow=True))
            if kind == "lamp-double":
                near.append(dict(name="prop-lamp-glow-double", mesh=sites.double_lamp(True).arrays(), copies=copies, glow=True))
            print(f"  {kind}: {len(copies)} copies x {len(shape.idx) // 3} triangles")
            continue
        group = "tree" if kind in TREES else "shrub" if kind in SHRUBS else "hedge"
        areas = {}
        for i, c in enumerate(copies):
            col, row = min(3, int((c[0] - west) // AREA)), min(3, int((c[1] - south) // AREA))
            if kind == "litter":
                areas.setdefault(("abcd"[col // 2 * 2] + str(row // 2 * 2 + 1), 1), []).append(c)
                continue
            count = foliage.NEAR_FAR[kind][1]
            v = (col + 2 * row + (i % 2 if kind == "neem" else 0)) % count + 1
            areas.setdefault(("abcd"[col] + str(row + 1), v), []).append(c)
        total = [0, 0]
        for (area, v), some in sorted(areas.items()):
            if kind == "litter":
                mesh = meshes.setdefault(kind, foliage.litter(1).arrays())
                near.append(dict(name=f"litter-{area}", mesh=mesh, copies=some, double=True))
                total[0] += len(mesh[3]) // 3 * len(some)
                continue
            for k, (level, nodes) in enumerate((("near", near), ("far", far))):
                if (kind, v, level) not in meshes:
                    meshes[kind, v, level] = foliage.NEAR_FAR[kind][0](v, level == "near").arrays()
                mesh = meshes[kind, v, level]
                nodes.append(dict(name=f"{group}-{kind}-{level}-{area}-v{v}", kind=f"{kind}-{level}-v{v}", mesh=mesh, copies=some, double=True))
                total[k] += len(mesh[3]) // 3 * len(some)
        print(f"  {kind}: {len(copies)} copies, {total[0]} triangles near, {total[1]} far, {len(areas)} draw calls")
    with open(os.path.join(HERE, "paving.json"), "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(map(json.dumps, sites.paved)) + "\n]\n")
    pieces, open_part = boundary_wall(layout, sp, out)
    near.append(dict(name="boundary-wall", mesh=glb.arrays(wall_mesh(pieces), WALL)))
    print(f"  boundary wall: {len(pieces)} pieces, {open_part:.1%} of the boundary left open")
    if sp.wires:
        near.append(dict(name="wires", mesh=props.wires(sp.wires).arrays()))
    for name, b, q, turn in singles:
        near.append(dict(name=name, mesh=glb.arrays(b, plants.PAINT), copies=[(*q, 0, turn, (1, 1, 1), (1, 1, 1))]))
    glb.write(os.path.join(campus.MODELS, "environment.glb"), "environment", near)
    glb.write(os.path.join(campus.MODELS, "environment-far.glb"), "environment-far", far)


if __name__ == "__main__":
    main()
