"""Trees, hedges, lamps, benches, fountain, sports equipment and the boundary wall -> web/public/models/environment.glb.

blender/run.sh blender/environment/build.py      then: python3 blender/environment/check.py
The ground, roads and paths are drawn by the app and are not in this file. Positions of trees, lamps, benches and
hedges are invented; the roads, lawns and sports areas they follow are from data/layout.json.
Copies share one mesh (EXT_mesh_gpu_instancing) and are grouped in squares, so the app can skip those out of view.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "landmarks"))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
sys.path.insert(0, HERE)
import campus  # noqa: E402
import geom  # noqa: E402
import glb  # noqa: E402
import plants  # noqa: E402
from builder import Builder, Wall, edges  # noqa: E402
from gates import LANE, POST, gate_plan  # noqa: E402

CELL = 300  # metres
FOUNTAIN_FRONT = 16  # metres in front of the auditorium's wide end


class Space:
    """What is where. Distances are to edges, so 0 means touching."""

    def __init__(self, layout):
        self.layout = layout
        self.ring = geom.clean(layout["boundary"])
        self.buildings = [geom.clean(b["footprint"]) for b in layout["buildings"]]
        self.boxes = [(min(x for x, _ in p), min(y for _, y in p), max(x for x, _ in p), max(y for _, y in p)) for p in self.buildings]
        self.entrances = [(e["x"], e["y"]) for b in layout["buildings"] for e in b["entrances"]]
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

    def put(self, kind, q, turn=0.0, size=1.0, tint=(1, 1, 1)):
        s = size if isinstance(size, tuple) else (size,) * 3
        self.copies.setdefault(kind, []).append((q[0], q[1], 0, turn, s, tint))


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


def tint(rng, k=.14):
    g = rng.uniform(1 - k, 1 + k * .5)
    return (g * rng.uniform(.93, 1.08), g, g * rng.uniform(.88, 1.02))


def plant_tree(sc, sp, rng, kind, q, **k):
    size = {"neem": (.8, 1.2), "gulmohar": (.8, 1.1), "ashoka": (.85, 1.15), "palm": (.85, 1.2)}[kind]
    s = rng.uniform(*size)
    crown = {"neem": 3.5, "gulmohar": 4.2, "ashoka": .95, "palm": 2.9}[kind] * s
    need = dict(road=.9, path=.8, building=crown + .3, spacing={"ashoka": 3.2, "palm": 6}.get(kind, 7.5))
    if not sp.free(q, **(need | k)):
        return False
    sp.take(q, 3.2 if kind == "ashoka" else 5.5)
    sc.put(f"neem-{rng.randint(1, 2)}" if kind == "neem" else kind, q, rng.uniform(0, 6.28), (s, s, s * rng.uniform(.94, 1.08)), tint(rng))
    return True


def boundary_wall(layout, sp):
    """Wall pieces along the boundary, open at the gates and wherever a road, walkway or building is in the way."""
    ring, pieces = sp.ring, []
    marks = []  # (point, unit, length of the sample)
    for w in edges(ring):
        n = max(1, round(w.L / .5))
        marks += [(w.xy(w.L * (k + .5) / n), w, w.L * k / n, w.L * (k + 1) / n) for k in range(n)]
    ok = [sp.way(q, "road") > .45 and sp.way(q, "path") > .45 and sp.building(q, 3) > .45 for q, *_ in marks]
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
    # Fountain in front of the auditorium's wide end, with benches round it.
    hall = next(b for b in layout["buildings"] if b["id"] == "auditorium")["footprint"]
    p = geom.clean(hall)
    wide = edges(p)[max((1, 3), key=lambda i: math.dist(p[i], p[(i + 1) % 4]))]
    f = wide.xy(wide.L / 2, FOUNTAIN_FRONT)
    assert sp.free(f, 5.3, 5.3, 6, 0), "no room for the fountain"
    singles = [("fountain", plants.fountain(), f, 0)]
    for k in range(6):
        a = 2 * math.pi * (k + .5) / 6
        q = (f[0] + 7.2 * math.cos(a), f[1] + 7.2 * math.sin(a))
        if sp.free(q, 1.3, 1.1, 1.5, 0):
            sc.put("bench", q, a + math.pi / 2)
            sp.take(q, 2)
    sp.take(f, 9.5)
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
    # Lamps, then trees, along the roads.
    roads = sorted((r for r in layout["roads"] if r["kind"] == "road"), key=lambda r: -r["width"])
    for r in roads:
        pts = [tuple(q) for q in r["points"]]
        off = r["width"] / 2 + .95
        for k, (q, u) in enumerate(walk(pts, 27, 9)):
            for s in ((1, -1) if k % 2 else (-1, 1)):
                z = (q[0] - u[1] * off * s, q[1] + u[0] * off * s)
                if sp.free(z, .55, .7, 1.2, 14, entrance=3, edge=.8, sports=False, parking=False):
                    sp.take(z, 2.6)
                    sc.put("lamp", z, math.atan2(u[1], u[0]) + (math.pi if s > 0 else 0))
                    break
    for n, r in enumerate(roads):
        pts = [tuple(q) for q in r["points"]]
        kinds = (["palm"] if r["width"] >= 11 or n % 3 == 0 else ["neem", "neem", "gulmohar"])
        for s in (1, -1):
            for k, (q, u) in enumerate(walk(pts, 9 if kinds == ["palm"] else 12, 5 + (s > 0) * 4)):
                off = r["width"] / 2 + 2.1 + rng.uniform(-.2, .3)
                plant_tree(sc, sp, rng, kinds[k % len(kinds)], (q[0] - u[1] * off * s, q[1] + u[0] * off * s))
    # Mast trees along the longer walkways.
    for r in layout["roads"]:
        pts = [tuple(q) for q in r["points"]]
        if r["kind"] == "path" and sum(math.dist(a, b) for a, b in zip(pts, pts[1:])) > 22:
            for s in (1, -1):
                for q, u in walk(pts, 7, 4):
                    if len(sc.copies.get("ashoka", ())) < 210 and rng.random() < .55:
                        off = r["width"] / 2 + 1.5
                        plant_tree(sc, sp, rng, "ashoka", (q[0] - u[1] * off * s, q[1] + u[0] * off * s))
    # Benches beside walkways, facing them.
    for r in layout["roads"]:
        if r["kind"] != "path":
            continue
        for q, u in walk([tuple(q) for q in r["points"]], 24, 11):
            s = rng.choice((1, -1))
            z = (q[0] - u[1] * 1.75 * s, q[1] + u[0] * 1.75 * s)
            if len(sc.copies.get("bench", ())) < 90 and sp.free(z, 1.3, .95, 1.0, 2.2, entrance=3) and \
                    all(sp.way(e, "path") > .15 for t in (-.9, .9) for v in (-.3, .3) for e in [(z[0] + u[0] * t - u[1] * v, z[1] + u[1] * t + u[0] * v)]):
                sp.take(z, 2)
                sc.put("bench", z, math.atan2(u[1], u[0]) + (math.pi if s > 0 else 0))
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
                    sc.put("hedge", w.xy(w.L * (k + m) / 2 / n), math.atan2(w.u[1], w.u[0]), (w.L * (m - k) / n, 1, rng.uniform(.95, 1.05)), tint(rng, .06))
                k = max(m, k + 1)
        spots = geom.grid(q, 4)
        rng.shuffle(spots)
        for z in spots:
            z = (z[0] + rng.uniform(-1, 1), z[1] + rng.uniform(-1, 1))
            if geom.inside(q, z) and geom.edge_dist(q, z) > 2:
                if not plant_tree(sc, sp, rng, rng.choice(["neem", "neem", "gulmohar", "palm"]), z) and rng.random() < .5 and sp.free(z, 1, 1.2, 1.2, 2.5):
                    sp.take(z, 1)
                    sc.put("bush", z, rng.uniform(0, 6), rng.uniform(.8, 1.3), tint(rng))
    # A loose scatter on the open ground, and a line inside the boundary wall.
    pts = sp.ring + [sp.ring[0]]
    for q, u in walk(pts, 13, 6):
        d = rng.uniform(4.2, 6)
        plant_tree(sc, sp, rng, rng.choice(["neem", "neem", "neem", "palm"]), (q[0] - u[1] * d, q[1] + u[0] * d), edge=3.4)
    spots = geom.grid(sp.ring, 9)
    rng.shuffle(spots)
    room = 70
    for z in spots:
        z = (z[0] + rng.uniform(-3, 3), z[1] + rng.uniform(-3, 3))
        if room and rng.random() < .5 and plant_tree(sc, sp, rng, rng.choice(["neem", "neem", "gulmohar", "ashoka"]), z, spacing=9):
            room -= 1
        elif rng.random() < .12 and sp.free(z, 1.2, 1.2, 1.3, 3):
            sp.take(z, 1)
            sc.put("bush", z, rng.uniform(0, 6), rng.uniform(.7, 1.3), tint(rng))
    export(layout, sp, sc, singles)


def export(layout, sp, sc, singles):
    col = {k: glb.linear(v) for k, v in plants.COLOURS.items()}
    make = {"neem-1": plants.neem(1), "neem-2": plants.neem(2), "gulmohar": plants.gulmohar(), "ashoka": plants.ashoka(), "palm": plants.palm(),
            "bush": plants.bush(), "hedge": plants.hedge(), "lamp": plants.lamp(), "bench": plants.bench(), "goal": plants.goal()}
    leaves = {"neem", "gulmohar", "flower", "ashoka", "bush", "bloom", "hedge", "palm"}

    def shader(b):
        top = max(v[2] for v in b.v)
        low = min(v[2] for f, m in zip(b.f, b.m) if b.mats[m] in leaves for v in (b.v[i] for i in f)) if leaves & set(b.mats) else 0
        # Leaves get darker towards the bottom, as if the crown shaded itself.
        return lambda x, y, z, m: .58 + .52 * (z - low) / (top - low) if m in leaves else 1
    nodes = []
    for kind, copies in sorted(sc.copies.items()):
        mesh = glb.arrays(make[kind], col, shader(make[kind]))
        cells = {}
        for c in copies:
            cells.setdefault((c[0] // CELL, c[1] // CELL) if len(copies) > 12 else 0, []).append(c)
        for n, (_, group) in enumerate(sorted(cells.items())):
            nodes.append(dict(name=f"{kind}.{n}", kind=kind, mesh=mesh, copies=group, double=kind == "palm"))
        print(f"  {kind}: {len(copies)} copies x {len(mesh[3]) // 3} triangles")
    pieces, open_part = boundary_wall(layout, sp)
    nodes.append(dict(name="boundary-wall", mesh=glb.arrays(wall_mesh(pieces), col)))
    print(f"  boundary wall: {len(pieces)} pieces, {open_part:.1%} of the boundary left open")
    for name, b, q, turn in singles:
        nodes.append(dict(name=name, mesh=glb.arrays(b, col), copies=[(*q, 0, turn, (1, 1, 1), (1, 1, 1))]))
    glb.write(os.path.join(campus.MODELS, "environment.glb"), "environment", nodes)


if __name__ == "__main__":
    main()
