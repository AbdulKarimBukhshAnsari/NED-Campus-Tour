"""Trees, shrubs, hedges, street furniture, fountain, sports equipment and the boundary wall.

blender/run.sh blender/environment/build.py      then: python3 blender/environment/check.py
Writes two files to web/public/models/:
  environment.glb       everything, with the detailed plants. Complete on its own.
  environment-far.glb   only the plants, each with a light mesh (about a fifth of the triangles).

Level of detail. Plants are grouped by area: a square of AREA metres named by column a-d (west to east) and row 1-4
(south to north). Every plant node is called
  <group>-<species>-near-<area>-v<variant>   in environment.glb       for example tree-neem-near-b2-v1
  <group>-<species>-far-<area>-v<variant>    in environment-far.glb   for example tree-neem-far-b2-v1
Groups are tree (neem, date-palm, coconut-palm, gulmohar, ashoka, champa), shrub (bougainvillea, round) and hedge
(clipped). A near node and the far node of the same name hold the same plants in the same order, places and sizes, so
the app shows one of the two for each area: replace "-near-" by "-far-" in the name. Never show both.
Other nodes have no light version: prop-<name>, flat-<name> (speed bumps, covers and drains that people pass over),
wall-ac-unit, wires, litter-<area> and litter-a-<name>, boundary-wall, fountain, cricket-pitch.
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
import plants  # noqa: E402
import props  # noqa: E402
from builder import Builder, Wall, edges  # noqa: E402
from gates import LANE, POST, gate_plan  # noqa: E402

AREA = 215  # metres
TREES = {  # species: (smallest size, largest size, crown radius, distance to the next tree, most lean in radians)
    "neem": (.85, 1.18, 4.0, 8, .035), "gulmohar": (.85, 1.15, 4.5, 8.5, .03), "ashoka": (.8, 1.12, 1.0, 3.2, .012),
    "date-palm": (.85, 1.15, 2.9, 6.5, .04), "coconut-palm": (.85, 1.1, 3.6, 6.5, .06), "champa": (.8, 1.2, 1.7, 4.5, .04)}
SHRUBS = ("bougainvillea", "round")
FOUNTAIN_FRONT = 16  # metres in front of the auditorium's wide end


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
        self.gates = [(g["x"], g["y"]) for g in layout["gates"]]
        nodes = {n["id"]: (n["x"], n["y"]) for n in layout["graph"]["nodes"]}
        self.cells = {}
        for r in layout["roads"]:
            for a, b in zip(r["points"], r["points"][1:]):
                self._add(tuple(a), tuple(b), r["width"] / 2, "road" if r["kind"] == "road" else "path")
        for a, b in layout["graph"]["edges"]:
            self._add(nodes[a], nodes[b], .3, "path")
        self.areas = {k: [geom.clean(a["polygon"]) for a in layout["areas"] if a["kind"] == k] for k in ("grass", "sports", "parking", "plaza")}
        self.taken = {}
        self.wires = []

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

    def building(self, q, reach=12):
        d = reach
        for p, (x0, y0, x1, y1) in zip(self.buildings, self.boxes):
            if x0 - d < q[0] < x1 + d and y0 - d < q[1] < y1 + d:
                d = min(d, 0 if geom.inside(p, q) else geom.edge_dist(p, q))
        return d

    def free(self, q, road, path, building, spacing, entrance=4, edge=2.0, sports=True, parking=True):
        if not geom.inside(self.ring, q) or geom.edge_dist(self.ring, q) < edge:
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
            if -1 < x * n[0] + y * n[1] < 15 and abs(x * n[1] - y * n[0]) < 2 + crown * .75:
                return True
        return False

    def clear(self, q, u, half, deep, gap=.55, wall=.6, door=2.0, near=.8, parking=True):
        """True if a rectangle with half sizes half (along u) and deep is off all ways, buildings, doors and things."""
        for s in (-1, -.5, 0, .5, 1):
            for t in (-1, 0, 1):
                z = (q[0] + u[0] * half * s - u[1] * deep * t, q[1] + u[1] * half * s + u[0] * deep * t)
                if min(self.way(z, "road"), self.way(z, "path")) < gap or self.building(z) < wall or not geom.inside(self.ring, z) or \
                        geom.edge_dist(self.ring, z) < 1 or any(math.dist(z, e) < door for e in self.entrances) or \
                        any(math.dist(z, g) < 9 for g in self.gates) or \
                        any(math.dist(z, p) < near for i in (-1, 0, 1) for j in (-1, 0, 1)
                            for p, _ in self.taken.get((int(z[0] // 10) + i, int(z[1] // 10) + j), ())) or \
                        any(geom.inside(p, z) for k in (("sports", "parking") if parking else ("sports",)) for p in self.areas[k]):
                    return False
        return True

    def open_lawn(self, q):
        """True where a hedge may stand: inside the boundary, away from entrances, sports areas, parking and tree trunks."""
        return geom.inside(self.ring, q) and geom.edge_dist(self.ring, q) > 1 and all(math.dist(q, e) > 3.2 for e in self.entrances) and \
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


def plant_tree(sc, sp, rng, kind, q, **k):
    small, large, crown, gap, lean = TREES[kind]
    s = rng.uniform(small, large)
    crown *= s
    low = crown + .2 if kind == "champa" else 0  # its leaves hang where people walk
    need = dict(road=max(.9, low), path=max(.8, low, crown + .25 if kind == "ashoka" else 0), building=crown + .9, spacing=gap)
    if not sp.free(q, **(need | k)) or sp.hides_front(q, crown) or \
            kind != "champa" and any(geom.seg_dist(q, a[:2], c[:2])[0] < crown * .6 + .6 for a, c in sp.wires):
        return False
    sp.take(q, {"ashoka": 3.2, "champa": 4}.get(kind, 5.5))
    sc.put(kind, q, rng.uniform(0, 6.28), (s, s, s * rng.uniform(.94, 1.1)), tint(rng), (rng.uniform(0, lean), rng.uniform(0, 6.28)))
    return True


def plant_shrub(sc, sp, rng, q):
    sp.take(q, 1)
    sc.put(rng.choice(("bougainvillea", "round", "round")), q, rng.uniform(0, 6), rng.uniform(.75, 1.25), tint(rng))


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
    for r in sorted((r for r in layout["roads"] if r["kind"] == "road"), key=lambda r: -r["width"]):
        off = r["width"] / 2 + .95
        for k, (q, u) in enumerate(walk([tuple(q) for q in r["points"]], 27, 9)):
            for s in ((1, -1) if k % 2 else (-1, 1)):
                z = (q[0] - u[1] * off * s, q[1] + u[0] * off * s)
                if all(math.dist(z, p) > 14 for p in done) and sp.free(z, .55, .7, 1.2, 0, entrance=3, edge=.8, sports=False, parking=False):
                    done.append(z)
                    sp.take(z, 2.6)
                    sc.put("lamp", z, math.atan2(u[1], u[0]) + (math.pi if s > 0 else 0))
                    break


def fountain(layout, sp, sc):
    """Fountain in front of the auditorium's wide end, with benches round it. Returns its place."""
    hall = next(b for b in layout["buildings"] if b["id"] == "auditorium")["footprint"]
    p = geom.clean(hall)
    wide = edges(p)[max((1, 3), key=lambda i: math.dist(p[i], p[(i + 1) % 4]))]
    f = wide.xy(wide.L / 2, FOUNTAIN_FRONT)
    assert sp.free(f, 5.3, 5.3, 6, 0), "no room for the fountain"
    for k in range(6):
        a = 2 * math.pi * (k + .5) / 6
        q = (f[0] + 7.2 * math.cos(a), f[1] + 7.2 * math.sin(a))
        if sp.free(q, 1.3, 1.1, 1.5, 0):
            sc.put("bench", q, a + math.pi / 2)
            sp.take(q, 2)
    sp.take(f, 9.5)
    return f


def boundary_wall(layout, sp):
    """Wall pieces along the boundary, open at the gates and wherever a road, walkway or building is in the way."""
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
        while math.dist(marks[back][0], q0) < 7.5:
            ok[back] = False
            back = (back - ahead) % size
        for m in (marks[i][0], marks[back][0]):
            s = LANE if side(m) > 0 else -LANE
            pieces.append((gw.xy(s + math.copysign(POST * .5, s)), m))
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
    b = Builder("boundary-wall")
    for p, q in pieces:
        w = Wall(p, q)
        b.box("wall", w, 0, w.L, -.12, .12, 0, 2.0, "tb")
        b.box("coping", w, -.03, w.L + .03, -.2, .2, 2.0, 2.12, "")
        n = max(1, round(w.L / 6))
        for k in range(n + 1):
            s = w.L * k / n
            b.box("coping", w, s - .2, s + .2, -.2, .2, 0, 2.28, "b")
    return b


def main():
    rng = random.Random(1921)
    layout = campus.load()
    sp, sc = Space(layout), Scene()
    f = fountain(layout, sp, sc)
    singles = [("fountain", plants.fountain(), f, 0)]
    furnish(layout, sc, sp, rng)
    # Sports areas.
    for a in layout["areas"]:
        if a["kind"] != "sports":
            continue
        q = geom.clean(a["polygon"])
        c = (sum(x for x, _ in geom.grid(q, 3)) / len(geom.grid(q, 3)), sum(y for _, y in geom.grid(q, 3)) / len(geom.grid(q, 3)))
        if a["id"] == "cricket-ground":
            turn = max((math.pi * k / 24 for k in range(24)), key=lambda t: min(
                min(sp.way(s, "road"), sp.way(s, "path"), sp.building(s)) for m in range(-6, 7)
                for s in [(c[0] - math.sin(t) * 2 * m, c[1] + math.cos(t) * 2 * m)]))
            singles.append(("cricket-pitch", plants.cricket_pitch(), c, turn))
        elif a["id"] == "football-ground":
            best = max((math.pi * k / 36 for k in range(36)), key=lambda t: sum(geom.inside(q, (c[0] + math.cos(t) * m, c[1] + math.sin(t) * m)) for m in range(-100, 101, 2)))
            d = (math.cos(best), math.sin(best))
            for s in (1, -1):
                r = next(r for r in range(70, 10, -1) if all(
                    geom.inside(q, z) and geom.edge_dist(q, z) > .8 and min(sp.way(z, "road"), sp.way(z, "path"), sp.building(z)) > .8
                    for x in (-3.8, 0, 3.8) for y in (0, 2.2) for z in [(c[0] + s * d[0] * (r + y) - d[1] * x, c[1] + s * d[1] * (r + y) + d[0] * x)]))
                sc.put("goal", (c[0] + s * d[0] * r, c[1] + s * d[1] * r), best + (math.pi / 2 if s > 0 else -math.pi / 2))
    # Trees along the roads.
    roads = sorted((r for r in layout["roads"] if r["kind"] == "road"), key=lambda r: -r["width"])
    for n, r in enumerate(roads):
        pts = [tuple(q) for q in r["points"]]
        palms = r["width"] >= 11 or n % 3 == 0
        kinds = [("date-palm", "date-palm", "coconut-palm")[n // 3 % 3]] if palms else ["neem", "neem", "gulmohar"]
        for s in (1, -1):
            for k, (q, u) in enumerate(walk(pts, 10 if palms else 14.5, 5 + (s > 0) * 4)):
                off = r["width"] / 2 + 2.1 + rng.uniform(-.2, .3)
                if rng.random() < .14:  # a tree that died and was not replaced
                    continue
                along = rng.uniform(-.7, .7) if palms else rng.uniform(-3, 3)
                off += rng.uniform(0, .5 if palms else 1.8)
                kind = kinds[k % len(kinds)] if palms else rng.choice(kinds)
                plant_tree(sc, sp, rng, kind, (q[0] + u[0] * along - u[1] * off * s, q[1] + u[1] * along + u[0] * off * s))
    # Mast trees along the longer walkways.
    for r in layout["roads"]:
        pts = [tuple(q) for q in r["points"]]
        if r["kind"] == "path" and sum(math.dist(a, b) for a, b in zip(pts, pts[1:])) > 22:
            for s in (1, -1):
                for q, u in walk(pts, 7, 4):
                    if len(sc.copies.get("ashoka", ())) < 130 and rng.random() < .5:
                        off = r["width"] / 2 + 1.5
                        plant_tree(sc, sp, rng, "ashoka", (q[0] - u[1] * off * s, q[1] + u[0] * off * s))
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
                if not plant_tree(sc, sp, rng, rng.choice(["neem", "neem", "gulmohar", "date-palm", "champa", "champa"]), z) and rng.random() < .4 and sp.free(z, 1.1, 1.2, 1.4, 2.5):
                    plant_shrub(sc, sp, rng, z)
    # A loose scatter on the open ground, and a line inside the boundary wall.
    pts = sp.ring + [sp.ring[0]]
    for q, u in walk(pts, 19, 6):
        d = rng.uniform(4.2, 6)
        plant_tree(sc, sp, rng, rng.choice(["neem", "neem", "neem", "coconut-palm"]), (q[0] - u[1] * d, q[1] + u[0] * d), edge=3.4)
    spots = geom.grid(sp.ring, 9)
    rng.shuffle(spots)
    room = 34
    for z in spots:
        z = (z[0] + rng.uniform(-3, 3), z[1] + rng.uniform(-3, 3))
        if room and rng.random() < .5 and plant_tree(sc, sp, rng, rng.choice(["neem", "neem", "gulmohar", "ashoka", "champa"]), z, spacing=9):
            room -= 1
        elif rng.random() < .055 and sp.free(z, 1.2, 1.2, 1.4, 3):
            plant_shrub(sc, sp, rng, z)
    # Dry leaves and stones under some trees, kept off roads and paths.
    for kind in ("neem", "gulmohar", "date-palm"):
        for c in list(sc.copies.get(kind, ())):
            room = min(sp.way(c[:2], "road"), sp.way(c[:2], "path")) - .1
            if room > .75 and rng.random() < .5:
                sc.put("litter", c, rng.uniform(0, 6.28), min(1.5, room, rng.uniform(1, 1.5)))
    export(layout, sp, sc, singles)


def export(layout, sp, sc, singles):
    plain = {"lamp": ("prop-light-pole", plants.lamp()), "goal": ("prop-goal", plants.goal())}
    plain |= {k: (name, make()) for k, (make, name, *_) in props.TYPES.items() if k in sc.copies}
    west, south = min(x for x, _ in sp.ring), min(y for _, y in sp.ring)
    near, far, meshes = [], [], {}
    for kind, copies in sorted(sc.copies.items()):
        if kind in plain:
            name, shape = plain[kind]
            near.append(dict(name=name, mesh=shape.arrays(), copies=copies, double=kind in ("rubbish", "leaf-pile", "planter", "dustbin-drum")))
            if kind == "lamp":
                near.append(dict(name="prop-lamp-glow", mesh=plants.lamp(True).arrays(), copies=copies, glow=True))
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
    pieces, open_part = boundary_wall(layout, sp)
    near.append(dict(name="boundary-wall", mesh=glb.arrays(wall_mesh(pieces), plants.PAINT)))
    print(f"  boundary wall: {len(pieces)} pieces, {open_part:.1%} of the boundary left open")
    if sp.wires:
        near.append(dict(name="wires", mesh=props.wires(sp.wires).arrays()))
    for name, b, q, turn in singles:
        near.append(dict(name=name, mesh=glb.arrays(b, plants.PAINT), copies=[(*q, 0, turn, (1, 1, 1), (1, 1, 1))]))
    glb.write(os.path.join(campus.MODELS, "environment.glb"), "environment", near)
    glb.write(os.path.join(campus.MODELS, "environment-far.glb"), "environment-far", far)


if __name__ == "__main__":
    main()
