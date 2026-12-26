"""Reads the finished models and fails if anything stands where people walk or drive.

python3 blender/environment/check.py      (no Blender needed)
Tests the real triangles below head height against roads, paths, walkway graph edges, building footprints and
entrances, and the parts above against building footprints. Independent of the rules used for placing.
"""
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
sys.path.insert(0, HERE)
import geom  # noqa: E402  (plain Python)
import glb  # noqa: E402

ROOT = os.path.join(HERE, "..", "..")
HEAD, STEP = 2.3, .25


def points(tri):
    """Points no more than STEP apart on the part of a triangle, enough to catch thin roads crossing it."""
    a, b, c = tri
    n = max(1, math.ceil(max(math.dist(a, b), math.dist(b, c), math.dist(c, a)) / (STEP if min(a[2], b[2], c[2]) < HEAD else 1)))
    for i in range(n + 1):
        for j in range(n + 1 - i):
            u, v = i / n, j / n
            yield tuple(a[k] + (b[k] - a[k]) * u + (c[k] - a[k]) * v for k in range(3))


def main():
    with open(os.path.join(ROOT, "data", "layout.json"), encoding="utf-8") as f:
        layout = json.load(f)
    nodes = {n["id"]: (n["x"], n["y"]) for n in layout["graph"]["nodes"]}
    lines = [(a, b, r["width"] / 2, r["kind"] + " " + r["id"]) for r in layout["roads"] for a, b in zip(r["points"], r["points"][1:])]
    lines += [(nodes[a], nodes[b], .25, f"walkway {a}-{b}") for a, b in layout["graph"]["edges"]]
    houses = [(geom.clean(b["footprint"]), b["id"]) for b in layout["buildings"]]
    doors = [((e["x"], e["y"]), e["id"]) for b in layout["buildings"] for e in b["entrances"]]
    size, near = 10, collections.defaultdict(lambda: ([], [], []))

    def spread(k, item, x0, y0, x1, y1):
        for i in range(int((x0 - 2) // size), int((x1 + 2) // size) + 1):
            for j in range(int((y0 - 2) // size), int((y1 + 2) // size) + 1):
                near[i, j][k].append(item)
    for l in lines:
        (ax, ay), (bx, by), h, _ = l
        spread(0, l, min(ax, bx) - h, min(ay, by) - h, max(ax, bx) + h, max(ay, by) + h)
    for h in houses:
        spread(1, h, min(p[0] for p in h[0]), min(p[1] for p in h[0]), max(p[0] for p in h[0]), max(p[1] for p in h[0]))
    for d in doors:
        spread(2, d, *d[0], *d[0])

    bad, count = collections.Counter(), collections.Counter()
    models = ["environment"] + [g["id"] for g in layout["gates"]]
    for model in models:
        for name, tris in glb.read(os.path.join(ROOT, "web", "public", "models", model + ".glb")) if model == "environment" else gate(model):
            count[name.split(".")[0]] += 1
            seen, hits = set(), set()
            for t in tris:
                for x, y, z in points(t):
                    key = (round(x, 1), round(y, 1), z < HEAD)
                    if key in seen:
                        continue
                    seen.add(key)
                    roads, walls, ways = near[int(x // size), int(y // size)]
                    hits |= {w for p, w in walls if geom.inside(p, (x, y))}
                    if z < HEAD:
                        hits |= {w for a, b, h, w in roads if geom.seg_dist((x, y), a, b)[0] < h}
                        hits |= {w for p, w in ways if math.dist(p, (x, y)) < 1.5}
            for h in hits:
                bad[f"{name} on {h}"] += 1
    print("checked", dict(count))
    for k, n in bad.most_common(40):
        print("  BAD", k)
    print("placement check:", "FAILED, " + str(len(bad)) + " problems" if bad else "passed, 0 problems")
    sys.exit(bool(bad))


def gate(name):
    """Gates are written by Blender: one object, several materials."""
    import struct
    with open(os.path.join(ROOT, "web", "public", "models", name + ".glb"), "rb") as f:
        f.read(12)
        n, _ = struct.unpack("<II", f.read(8))
        g = json.loads(f.read(n))
        f.read(8)
        raw = f.read()
    tris = []
    for p in g["meshes"][0]["primitives"]:
        a, i = g["accessors"][p["attributes"]["POSITION"]], g["accessors"][p["indices"]]
        v = struct.unpack_from(f"<{a['count'] * 3}f", raw, g["bufferViews"][a["bufferView"]]["byteOffset"])
        k = struct.unpack_from(f"<{i['count']}{'H' if i['componentType'] == 5123 else 'I'}", raw, g["bufferViews"][i["bufferView"]]["byteOffset"])
        q = [(v[3 * j], -v[3 * j + 2], v[3 * j + 1]) for j in k]
        tris += [q[j:j + 3] for j in range(0, len(q), 3)]
    return [(name, tris)]


main()
