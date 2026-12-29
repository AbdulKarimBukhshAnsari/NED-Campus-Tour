"""Reads the finished models and fails if anything stands where people walk or drive.

python3 blender/environment/check.py      (needs numpy, but not Blender)
Checks both levels of detail. Tests the real triangles below head height against roads, paths, walkway graph edges, building footprints and
entrances, and the parts above against building footprints. Independent of the rules used for placing.
"""
import collections
import json
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
sys.path.insert(0, HERE)
import geom  # noqa: E402  (plain Python)
import glb  # noqa: E402

ROOT = os.path.join(HERE, "..", "..")
HEAD, STEP = 2.3, .25
JUNCTION = (47, -24, 11)  # open asphalt; the flower island in its middle is the only thing on it
CLEAR, LEAVES = .88, .7  # solid things keep this far from the walkway graph; the app makes bushes and hedges narrower than their leaves
FLAT = .08  # nothing named flat- may be higher than this


def points(tris):
    """Points no more than STEP apart on every triangle, enough to catch thin roads crossing it. In blocks, to save memory."""
    a, ab, ac = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    longest = np.sqrt(np.max([(ab ** 2).sum(1), (ac ** 2).sum(1), ((ab - ac) ** 2).sum(1)], axis=0))
    count = np.maximum(1, np.ceil(longest / np.where(tris[:, :, 2].min(1) < HEAD, STEP, 1))).astype(int)
    for n in np.unique(count):
        uv = np.array([(i / n, j / n) for i in range(n + 1) for j in range(n + 1 - i)])
        some, block = np.flatnonzero(count == n), max(1, 200000 // len(uv))
        for k in range(0, len(some), block):
            t = some[k:k + block]
            yield (a[t, None] + ab[t, None] * uv[None, :, :1] + ac[t, None] * uv[None, :, 1:]).reshape(-1, 3)


def pieces(tris):
    """Halves long triangles (walls, wires) across their longest side until every side is under 4 m."""
    done = []
    while len(tris):
        side = np.linalg.norm(tris - np.roll(tris, -1, 1), axis=2)  # side k runs from corner k to the next one
        far = side.max(1) > 4
        done.append(tris[~far])
        k, tris = side[far].argmax(1), tris[far]
        a, b, c = (tris[np.arange(len(tris)), (k + i) % 3] for i in range(3))
        m = (a + b) / 2
        tris = np.concatenate([np.stack((a, m, c), 1), np.stack((m, b, c), 1)])
    return np.concatenate(done)


def on_way(q, a, b, reach):
    """True if one of the points q is closer than reach to the segment ab."""
    a, u = np.array(a), np.subtract(b, a)
    t = np.clip((q - a) @ u / max(u @ u, 1e-18), 0, 1)
    return bool((((q - a - t[:, None] * u) ** 2).sum(1) < reach ** 2).any())


def in_wall(p, q):
    """True if one of the points q is inside the polygon p."""
    x, y, r = q[:, 0], q[:, 1], np.zeros(len(q), bool)
    for i in range(len(p)):
        (x0, y0), (x1, y1) = p[i - 1], p[i]
        if y0 != y1:
            r ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return bool(r.any())


def touched(q, roads, walls, ways, hits, slack=0, solid=0, roof=False):
    """Adds what the points q stand on to hits. roof: posts of a covered walk stand on the edge of the path itself, clear of its middle."""
    hits |= {w for p, w in walls if w not in hits and in_wall(p, q)}
    q = q[q[:, 2] < HEAD, :2]
    if len(q):
        hits |= {w for a, b, h, w in roads if w not in hits and on_way(q, a, b, solid if solid and (w.startswith("walkway") or roof and w.startswith("path")) else h - slack)}
        hits |= {w for p, w in ways if w not in hits and on_way(q, p, p, 1.5)}


def main():
    with open(os.path.join(ROOT, "data", "layout.json"), encoding="utf-8") as f:
        layout = json.load(f)
    nodes = {n["id"]: (n["x"], n["y"]) for n in layout["graph"]["nodes"]}
    lines = [(tuple(a), tuple(b), r["width"] / 2, r["kind"] + " " + r["id"]) for r in layout["roads"] for a, b in zip(r["points"], r["points"][1:])]
    lines += [(nodes[a], nodes[b], .25, f"walkway {a}-{b}") for a, b in layout["graph"]["edges"]]
    lines.append((JUNCTION[:2], JUNCTION[:2], JUNCTION[2], "road junction"))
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
    models = ["environment", "environment-far"] + [g["id"] for g in layout["gates"]]
    for model in models:
        for name, tris in glb.read(os.path.join(ROOT, "web", "public", "models", model + ".glb")) if model.startswith("environment") else gate(model):
            count[name.split("-near-")[0].split("-far-")[0] + (" far" if "far" in model else "")] += 1
            tris = np.asarray(tris, float)
            low = tris[tris[:, :, 2].min(1) < HEAD]
            slack = .12 if "kerb" in name else 0  # kerb stones touch the edge of their own road
            solid = LEAVES if name.startswith(("hedge", "shrub")) else CLEAR if name.startswith("prop-") and "goal" not in name else 0
            if name.startswith("flat-") and "kerb" not in name:  # speed bumps, covers and drains belong on roads, so only their height matters there
                top = tris[:, :, 2].max()
                if top > FLAT:
                    bad[f"{name} is {top:.2f} m high"] += 1
                low = low[:0]
            # Things that cannot be reached from the middle of this copy need no closer look. Most copies stop here.
            flat = tris[:, :, :2].reshape(-1, 2)
            cx, cy = map(float, (flat.min(0) + flat.max(0)) / 2)
            wide, foot = (float(np.hypot(*(t[:, :, :2].reshape(-1, 2) - (cx, cy)).T).max(initial=0)) for t in (tris, low))
            hits, roof = set(), name.startswith("prop-canopy")
            if wide < size:
                cell = [near[int(cx // size) + i, int(cy // size) + j] for i in (-1, 0, 1) for j in (-1, 0, 1)]
                paved = name.startswith("flat-") and "kerb" not in name
                roads = set() if paved or name.startswith("prop-flower") and math.dist(JUNCTION[:2], (cx, cy)) < 2.2 else {l for c in cell for l in c[0] if geom.seg_dist((cx, cy), l[0], l[1])[0] < max(l[2], CLEAR) + foot}
                ways = set() if paved else {d for c in cell for d in c[2] if math.dist(d[0], (cx, cy)) < 1.5 + foot}
                walls = {w: p for c in cell for p, w in c[1] if geom.inside(p, (cx, cy)) or geom.edge_dist(p, (cx, cy)) < wide}
                if roads or ways or walls:
                    for q in points(tris if walls else low):
                        touched(q, roads, [(p, w) for w, p in walls.items()], ways, hits, slack, solid, roof)
            else:
                for q in points(pieces(tris)):
                    cells, of = np.unique((q[:, :2] // size).astype(int), axis=0, return_inverse=True)
                    order = np.argsort(of, kind="stable")
                    for c, part in zip(cells, np.split(q[order], np.flatnonzero(np.diff(of[order])) + 1)):
                        if tuple(c) in near:
                            touched(part, *near[tuple(c)], hits, slack, solid, roof)
            for h in hits:
                bad[f"{name} on {h}"] += 1
    print("checked", dict(count))
    for k, n in bad.most_common(40):
        print("  BAD", k)
    print("placement check:", "FAILED, " + str(len(bad)) + " problems" if bad else "passed, 0 problems")
    sys.exit(bool(bad))


def gate(name):
    """Gates are written by Blender: one object, several materials, 16-bit positions on a grid that the node scales."""
    with open(os.path.join(ROOT, "web", "public", "models", name + ".glb"), "rb") as f:
        f.read(12)
        n, _ = struct.unpack("<II", f.read(8))
        g = json.loads(f.read(n))
        f.read(8)
        raw = f.read()
    node = next(n for n in g["nodes"] if "mesh" in n)
    if "rotation" in node or "matrix" in node:
        sys.exit(f"{name}: a turned node is not supported here")

    def rows(i, width):
        a, kind = g["accessors"][i], {5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
        v, t = g["bufferViews"][a["bufferView"]], np.dtype(kind[a["componentType"]])
        at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.ndarray((a["count"], width), t, raw, at, (v.get("byteStride", width * t.itemsize), t.itemsize)).astype(float if width > 1 else int)
    tris = []
    for p in g["meshes"][node["mesh"]]["primitives"]:
        x, y, z = (rows(p["attributes"]["POSITION"], 3) * node.get("scale", (1, 1, 1)) + node.get("translation", (0, 0, 0))).T
        tris.append(np.stack((x, -z, y), 1)[rows(p["indices"], 1).reshape(-1, 3)])
    tris = np.concatenate(tris)
    return [(name, tris[tris[:, :, 2].max(1) > FLAT])]  # the gate stops lie flat in the road on purpose


if __name__ == "__main__":
    main()
