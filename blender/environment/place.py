"""Writes typical positions of everyday things to placement.json.

blender/run.sh blender/environment/place.py      then run build.py and check.py
Entries with source "seen" (taken from photos or videos) are kept as they are, and typical ones make room for them.
To use a real position, add {"type", "x", "y", "angle", "source": "seen"} to placement.json; no code changes. Running this
script again is only needed to move the typical ones out of the way. If a type has seen entries that make the typical
ones wrong everywhere, add the type to "noTypical" in the file.
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build  # noqa: E402
import campus  # noqa: E402
import geom  # noqa: E402
import props  # noqa: E402

FILE = os.path.join(HERE, "placement.json")
HELP = ("x and y are campus metres (docs/DATA.md). angle is in degrees, counter-clockwise; 0 means that the front faces north. "
        "source is seen (from a photo or video) or typical (invented). Optional: width in metres for speed-bump, and height in "
        "metres above the ground for ac-unit. Types are listed in props.py.")


def main():
    rng, layout = random.Random(77), campus.load()
    old = {"items": []}
    if os.path.exists(FILE):
        with open(FILE, encoding="utf-8") as f:
            old = json.load(f)
    skip = old.get("noTypical", [])
    items = [i for i in old["items"] if i["source"] == "seen"]
    sp = build.Space(layout)
    build.fountain(layout, sp, build.Scene())
    for i in items:
        build.reserve(sp, i)
    build.lamps(layout, sp, build.Scene())

    def add(kind, q, angle, **more):
        """angle is in radians here."""
        if kind in skip:
            return False
        item = {"type": kind, "x": round(q[0], 2), "y": round(q[1], 2), "angle": round(math.degrees(angle) % 360, 1), "source": "typical", **more}
        items.append(item)
        build.reserve(sp, item)
        return True

    def fits(kind, q, turn, **k):
        _, _, half, deep, _ = props.TYPES[kind]
        return sp.clear(q, (math.cos(turn), math.sin(turn)), half, deep, **k)

    def count(kind):
        return sum(i["type"] == kind for i in items)
    roads = [r for r in layout["roads"] if r["kind"] == "road"]
    by = {b["id"]: b for b in layout["buildings"]}
    doors, seen = [], set()  # the main door of each building
    for e, n, b in sp.fronts:
        if b["id"] not in seen:
            seen.add(b["id"])
            doors.append((e, n, b, (-n[1], n[0]), math.atan2(n[1], n[0]) - math.pi / 2))

    def beside(kind, door, sides, outs, turn=0.0):
        """First free place beside a door, parallel to the front."""
        e, n, _, u, a = door
        first = rng.choice((1, -1))
        for k in sides:
            for s in (first, -first):
                for o in outs:
                    q = (e[0] + u[0] * s * k + n[0] * o, e[1] + u[1] * s * k + n[1] * o)
                    if fits(kind, q, a + turn):
                        return add(kind, q, a + turn)
        return False
    teaching = [d for d in doors if d[2]["kind"] in ("department", "lecture", "landmark", "food", "hostel")]
    # Electric poles along the smaller roads, all on one side.
    for r in sorted(roads, key=lambda r: r["id"]):
        pts = [tuple(p) for p in r["points"]]
        length = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
        if r["width"] > 6 or length < 150 or count("electric-pole") > 30:
            continue
        side, last = rng.choice((1, -1)), None
        for q, u in build.walk(pts, 4, 12):
            if last and math.dist(last, q) < 32:
                continue
            off = r["width"] / 2 + 1.25
            z, turn = (q[0] - u[1] * off * side, q[1] + u[0] * off * side), math.atan2(u[1], u[0]) - math.pi / 2
            if fits("electric-pole", z, turn, gap=.75, wall=1.6, door=5):
                add("electric-pole", z, turn)
                last = q
    # Speed bumps, covers and drains on the roads.
    crossings = [tuple(p) for r in layout["roads"] for p in (r["points"][0], r["points"][-1])]
    for r in roads:
        pts, w = [tuple(p) for p in r["points"]], r["width"]
        for k, (q, u) in enumerate(build.walk(pts, 9, 14)):
            turn = math.atan2(u[1], u[0])
            if not geom.inside(sp.ring, q) or geom.edge_dist(sp.ring, q) < 8 or min(math.dist(q, c) for c in crossings) < w / 2 + 6:
                continue
            here = [i for i in items if i["type"] in ("speed-bump", "manhole", "drain") and math.dist((i["x"], i["y"]), q) < 5]
            if here:
                continue
            near = min((math.dist(q, d[0]) for d in teaching), default=99)
            bumps = [i for i in items if i["type"] == "speed-bump"]
            if 4 <= w <= 6 and near < 22 and len(bumps) < 14 and all(math.dist((i["x"], i["y"]), q) > 70 for i in bumps):
                add("speed-bump", q, turn - math.pi / 2, width=round(w - .5, 1))
            elif w >= 4 and k % 5 == 2 and count("manhole") < 30:
                o = rng.choice((-1, 1)) * w * .22
                add("manhole", (q[0] - u[1] * o, q[1] + u[0] * o), turn)
            elif w >= 4 and k % 4 == 0 and count("drain") < 30:
                o = rng.choice((-1, 1)) * (w / 2 - .42)
                add("drain", (q[0] - u[1] * o, q[1] + u[0] * o), turn)
    # Beside the main doors.
    for d in teaching:
        kind = d[2]["kind"]
        if count("notice-board") < 24:
            beside("notice-board", d, (3.4, 4.2, 5.2), (1.5, 2.2))
        if count("bicycle-stand") < 14 and rng.random() < .5:
            beside("bicycle-stand", d, (6.5, 8, 10, 12), (2.0, 2.8))
        if count("water-cooler") < 12 and (kind in ("food", "hostel") or rng.random() < .25):
            beside("water-cooler", d, (5.2, 6.4, 7.6, 9), (1.1, 1.5))
        if count("planter") < 44 and (kind == "landmark" or rng.random() < .55):
            e, n, _, u, a = d
            for s in (1, -1):
                q = (e[0] + u[0] * 2.7 * s + n[0] * 1.15, e[1] + u[1] * 2.7 * s + n[1] * 1.15)
                if fits("planter", q, a):
                    add("planter", q, a)
        if kind in ("food", "hostel") or rng.random() < .16:
            beside("dustbin-wheelie", d, (4.5, 6, 7.5, 9), (1.2, 1.7))
    # Benches beside walkways, some with a bin.
    for r in layout["roads"]:
        if r["kind"] != "path":
            continue
        for q, u in build.walk([tuple(p) for p in r["points"]], 30, 11):
            s = rng.choice((1, -1))
            z, turn = (q[0] - u[1] * 1.75 * s, q[1] + u[0] * 1.75 * s), math.atan2(u[1], u[0]) + (math.pi if s > 0 else 0)
            if count("bench") < 78 and fits("bench", z, turn, gap=.5, wall=1.0, door=3) and add("bench", z, turn) and count("bench") % 3 == 0:
                e = (z[0] + u[0] * 1.6, z[1] + u[1] * 1.6)
                if fits("dustbin-square", e, turn, gap=.3, near=.5):
                    add("dustbin-square", e, turn)
    # Drums, and signs where roads meet.
    for r in roads:
        off = r["width"] / 2 + .95
        for q, u in build.walk([tuple(p) for p in r["points"]], 47, 20):
            s = rng.choice((1, -1))
            z, turn = (q[0] - u[1] * off * s, q[1] + u[0] * off * s), math.atan2(u[1], u[0]) + (math.pi if s > 0 else 0)
            if count("dustbin-drum") < 8 and rng.random() < .3 and fits("dustbin-drum", z, turn):
                add("dustbin-drum", z, turn)
            elif count("dustbin-square") < 44 and fits("dustbin-square", z, turn):
                add("dustbin-square", z, turn)
    for r in roads:
        for p, q in ((r["points"][0], r["points"][1]), (r["points"][-1], r["points"][-2])):
            l = math.dist(p, q)
            if count("direction-sign") >= 14 or l < 6 or any(i["type"] == "direction-sign" and math.dist((i["x"], i["y"]), p) < 45 for i in items):
                continue
            u = ((q[0] - p[0]) / l, (q[1] - p[1]) / l)
            for along, s in ((a, s) for a in (4, 6, 8) for s in (1, -1)):
                o = r["width"] / 2 + 1.35
                z = (p[0] + u[0] * along - u[1] * o * s, p[1] + u[1] * along + u[0] * o * s)
                turn = math.atan2(u[1], u[0]) - math.pi / 2
                if fits("direction-sign", z, turn, gap=.4):
                    add("direction-sign", z, turn)
                    break
    # Vehicles: rows on the car parks, and a few on the verge near the departments. None on a road.
    for a in layout["areas"]:
        if a["kind"] != "parking":
            continue
        p = geom.clean(a["polygon"])
        w = max(build.edges(p), key=lambda w: w.L)
        depth = max(-((x - w.a[0]) * w.n[0] + (y - w.a[1]) * w.n[1]) for x, y in p)
        for row in range(int(depth // 6)):
            for k in range(int(w.L // 2.7)):
                q = w.xy(1.4 + 2.7 * k, -(2.9 + 6 * row))
                turn = math.atan2(w.n[1], w.n[0]) - math.pi / 2 + (math.pi if rng.random() < .3 else 0) + rng.uniform(-.04, .04)
                kind = rng.choice(("car-small", "car-small", "car-sedan"))
                if count("car-small") + count("car-sedan") < 30 and rng.random() < .72 and geom.inside(p, q) and fits(kind, q, turn, gap=.2, wall=1, parking=False):
                    add(kind, q, turn)
    for d in teaching:
        e, n, b, u, a = d
        s = rng.choice((1, -1))
        spots = [(e[0] + u[0] * s * k + n[0] * o, e[1] + u[1] * s * k + n[1] * o) for k in (9, 12, 15, -9, -12) for o in (3.4, 5)]
        if rng.random() < .45 and count("car-small") + count("car-sedan") < 42:
            kind = rng.choice(("car-small", "car-sedan"))
            turn = a + math.pi / 2 * s + rng.uniform(-.06, .06)
            q = next((q for q in spots if fits(kind, q, turn, gap=.3)), None)
            if q:
                add(kind, q, turn)
        if rng.random() < .5 and count("motorbike") < 40:
            for k in range(rng.randint(2, 5)):
                q = (e[0] + u[0] * s * (7 + .95 * k) + n[0] * 2.1, e[1] + u[1] * s * (7 + .95 * k) + n[1] * 2.1)
                turn = a + math.pi + rng.uniform(-.12, .12)
                if fits("motorbike", q, turn, near=.55):
                    add("motorbike", q, turn)
    # Short railings in front of the canteens and the library car park side.
    for d in teaching:
        e, n, b, u, a = d
        if b["kind"] in ("food", "landmark"):
            for s in (1, -1):
                for k in range(4):
                    q = (e[0] + u[0] * s * (4.2 + 2 * k) + n[0] * 4.2, e[1] + u[1] * s * (4.2 + 2 * k) + n[1] * 4.2)
                    if fits("railing", q, a, near=.5):
                        add("railing", q, a)
    # AC units on the ends of walls, where the facades have no windows.
    for d in doors:
        b = d[2]
        if b["kind"] not in ("department", "lecture", "food", "hostel", "service") or count("ac-unit") >= 84:
            continue
        for w in build.edges(geom.clean(b["footprint"])):
            if w.L < 9 or rng.random() < .55 or math.dist(w.xy(w.L / 2), d[0]) < w.L / 2 + 1 and rng.random() < .6:
                continue
            q = w.xy(rng.choice((.62, w.L - .62)), .03)
            if any(sp.building((q[0] + w.u[0] * s + w.n[0] * .75, q[1] + w.u[1] * s + w.n[1] * .75), 2) < .5 for s in (-.5, 0, .5)):
                continue  # another building is in the way
            for level in range(min(2, b["levels"])):
                if rng.random() < .7 and b["height"] > 3.4 * (level + 1):
                    add("ac-unit", q, math.atan2(w.n[1], w.n[0]) - math.pi / 2, height=round(2.55 + 3.5 * level, 2))
    # Light litter: beside bins, at the canteens and here and there along a road. Swept leaves on the verges.
    bins = [(i["x"], i["y"]) for i in items if i["type"].startswith("dustbin")]
    rng.shuffle(bins)
    for c in bins[:18]:
        a = rng.uniform(0, math.tau)
        q = (c[0] + 1.25 * math.cos(a), c[1] + 1.25 * math.sin(a))
        if fits("rubbish", q, 0, gap=.05, wall=.1):
            add("rubbish", q, rng.uniform(0, 6))
    for e, n, b, u, a in teaching:
        for _ in range(4 if b["kind"] == "food" else 0):
            s, o = rng.uniform(-9, 9), rng.uniform(2.5, 8)
            q = (e[0] + u[0] * s + n[0] * o, e[1] + u[1] * s + n[1] * o)
            if fits("rubbish", q, 0, gap=.05, wall=.1):
                add("rubbish", q, rng.uniform(0, 6))
    for r in roads:
        for q, u in build.walk([tuple(p) for p in r["points"]], 38, 26):
            s, kind = rng.choice((1, -1)), rng.choice(("rubbish", "leaf-pile", "leaf-pile"))
            o = r["width"] / 2 + 1.05
            z = (q[0] - u[1] * o * s, q[1] + u[0] * o * s)
            if count(kind) < (44 if kind == "rubbish" else 34) and fits(kind, z, 0, gap=.05, wall=.3):
                add(kind, z, rng.uniform(0, 6))
    items.sort(key=lambda i: (i["type"], i["x"], i["y"]))
    with open(FILE + ".part", "w", encoding="utf-8") as f:
        f.write('{\n"note": ' + json.dumps(HELP) + ',\n"noTypical": ' + json.dumps(skip) + ',\n"items": [\n' + ",\n".join(json.dumps(i) for i in items) + "\n]\n}\n")
    os.replace(FILE + ".part", FILE)
    print("placed", {k: count(k) for k in props.TYPES})


main()
