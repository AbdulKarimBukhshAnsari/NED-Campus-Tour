"""The walled lane from the campus to the north-west gate on Abul Hasan Isphahani Road, as filmed in 6LDZPm5lzkk (120 to 177 s):
a pale wall and a raised footpath with a black and yellow kerb on the left of someone who leaves, a white wall with lamps beside
it and big trees behind it on the right. Outside the gate the walls curve away to the road.

blender/run.sh blender/environment/lane.py      writes web/public/models/north-west-lane.glb and prints the outline for solids.ts

It is a file of its own, so that the campus scenery does not change with it. Node names mean the same as in environment.glb, but
near and far plants are both in this file. The walls are not solid by themselves: the printed outline runs along their faces.
How many trees and lamps there are and where they stand is invented.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("landmarks", "lib", "environment"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
import campus  # noqa: E402
import foliage  # noqa: E402
import geom  # noqa: E402
import glb  # noqa: E402
import plants  # noqa: E402
from builder import Builder, Wall, edges  # noqa: E402

ROAD = 3.5                   # half the width of the road
LEFT, RIGHT = 5.2, 4.7       # from the middle of the road to the faces of the walls
THICK = .2                   # from the face of a wall to its middle
BAY = [(5.2, .5), (5.6, 3.2), (6.9, 5.8), (9.6, 7.9), (13.4, 8.7), (30, 8.7)]  # face of the walls outside the gate: beside it, before it


def offset(line, d):
    """The line moved d metres to the left, with mitred corners."""
    out = []
    for i, p in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
        ways = [((q[0] - o[0]) / math.dist(o, q), (q[1] - o[1]) / math.dist(o, q)) for o, q in ((a, p), (p, b)) if o != q]
        n = [sum(-u[1] for u in ways), sum(u[0] for u in ways)]
        l = math.hypot(*n)
        n = [x / l for x in n]
        k = d / (n[0] * -ways[0][1] + n[1] * ways[0][0])
        out.append((p[0] + n[0] * k, p[1] + n[1] * k))
    return out


def lane(layout):
    return [tuple(p) for p in next(r for r in layout["roads"] if r["id"].endswith("-lane"))["points"]]


def without(layout):
    """The campus as it was before the lane, for everything that follows the campus outline."""
    way = lane(layout)
    return layout | {"roads": [r for r in layout["roads"] if not r["id"].endswith("-lane") and r["id"] != "isphahani-road"],
                     "gates": [g | {"x": way[0][0], "y": way[0][1]} if g["id"] == "gate-ku" else g for g in layout["gates"]]}


def apart(line, q):
    return min(geom.seg_dist(q, a, b)[0] for a, b in zip(line, line[1:]))


def before_gate(line, s, d):
    """A point s metres to the left of the gate, d metres outside it."""
    a, g = line[-2:]
    l = math.dist(a, g)
    u = ((g[0] - a[0]) / l, (g[1] - a[1]) / l)
    return g[0] - u[1] * s + u[0] * d, g[1] + u[0] * s + u[1] * d


def outlines(layout):
    """Where one can walk and where the camera can be; see PORCHES in web/src/engine/solids.ts."""
    line, ring = lane(layout), geom.clean(layout["boundary"])
    i, _ = geom.nearest_edge(ring, line[0])
    e = Wall(ring[i], ring[(i + 1) % len(ring)])
    at = (line[0][0] - e.a[0]) * e.u[0] + (line[0][1] - e.a[1]) * e.u[1]
    u = ((line[1][0] - line[0][0]) / math.dist(*line[:2]), (line[1][1] - line[0][1]) / math.dist(*line[:2]))
    back = (at - k * .1 for k in range(400))
    start = next(e.xy(s) for s in back if abs((e.xy(s)[0] - line[0][0]) * u[1] - (e.xy(s)[1] - line[0][1]) * u[0]) > 4)
    end = next(e.xy(at + k * .1) for k in range(1000) if k > 50 and apart(line, e.xy(at + k * .1)) > LEFT + 2 * THICK + .1)
    left, right = offset(line, LEFT), offset(line, -RIGHT)
    outer = [q for q in offset(line, LEFT + 2 * THICK + .1) if (q[0] - end[0]) * u[0] + (q[1] - end[1]) * u[1] < 0]
    out = {}
    for name, wide, far in (("walk", 24, 13.5), ("sight", 29, 21)):
        bay = [q for q in BAY if q[0] < wide] + [(wide, BAY[-1][1])]
        out[name] = [start, *right[:-1], *(before_gate(line, -s + (LEFT - RIGHT if d < 1 else 0), d) for s, d in [(LEFT, 0), *bay]), before_gate(line, -wide, far),
                     before_gate(line, wide, far), *(before_gate(line, s, d) for s, d in reversed([(LEFT, 0), *bay])), *left[:-1][::-1], *outer, end]
    out["floor"] = [before_gate(line, s, d) for s, d in [(-LEFT, -.6), *((-s, d) for s, d in BAY), (-30, 17), (30, 17), *reversed(BAY), (LEFT, -.6)]]
    return out


def walls(line, side, face):
    """Middle lines of one wall: along the lane, and outside the gate. Seen from the lane, its face is on the inside."""
    along = offset(line, side * (face + THICK))
    along[-1] = before_gate(line, side * (face + THICK), -.45)
    bay = [before_gate(line, side * (s + THICK * (d < 7)), d - THICK * (d > 3)) for s, d in BAY]
    return along, bay


def points(line, step, start, stop):
    """(point, direction) every step metres, leaving out start metres at the campus and stop metres at the gate."""
    total, done = sum(math.dist(a, b) for a, b in zip(line, line[1:])), 0
    for a, b in zip(line, line[1:]):
        l = math.dist(a, b)
        u = ((b[0] - a[0]) / l, (b[1] - a[1]) / l)
        k = math.ceil((done - start) / step - 1e-9)
        s = start + max(0, k) * step
        while s < done + l - 1e-6 and s <= total - stop:
            yield (a[0] + u[0] * (s - done), a[1] + u[1] * (s - done)), u
            s += step
        done += l


def wire(b, line):
    """Leaning posts on top of a wall with two strands between them."""
    tops = [((q[0], q[1], 2.2), (q[0], q[1], 2.72)) for q, _ in points(line, 3.4, 0, 0)]
    for p, q in tops:
        b.free_box("steel", p[:2], (1, 0), .02, .02, p[2], q[2], "b")
    for (p, q), (r, s) in zip(tops, tops[1:]):
        for k in (.45, .92):
            z = 2.2 + .52 * k
            b.face("strand", (p[0], p[1], z), (r[0], r[1], z), (r[0], r[1], z + .012), (p[0], p[1], z + .012))


PAINT = plants.PAINT | {k: foliage.rgb(v) for k, v in {"slab0": "A7A296", "slab1": "9E998D", "slab2": "AEA99D", "kyellow": "B8963F", "kblack": "35342F", "strand": "6B6A66",
                                                       "door": "4A2C2F", "frame": "3A2325", "cabinet": "D9DAD6", "vent": "9FA19D"}.items()}
WHITE = {"wall0": "DAD6CB", "wall1": "D3CEC2", "wall2": "CBC6B9", "wall3": "DFDBD1", "pier": "D0CBBE", "coping": "ABA698", "plinth": "A8A292", "stain": "B9B3A4", "patch": "C9C6BD"}


def main():
    from build import TREES, WALL, leaf_tint, tint, wall_mesh  # here, because build.py uses this module too
    layout, rng = campus.load(), random.Random(414)
    line = lane(layout)
    nodes = []
    wires = Builder("lane-wire")
    for name, side, face, colours, high in (("left", 1, LEFT, WALL, 1.16), ("right", -1, RIGHT, {k: foliage.rgb(v) for k, v in WHITE.items()}, 1)):
        along, bay = walls(line, side, face)
        pieces = [*zip(along, along[1:]), *zip(bay, bay[1:])]
        pos, *rest = glb.arrays(wall_mesh(pieces), colours)
        nodes.append(dict(name=f"lane-wall-{name}", mesh=([(x, round(y * high, 3), z) for x, y, z in pos], *rest)))
        wire(wires, along)
    nodes.append(dict(name="lane-wire", mesh=glb.arrays(wires, PAINT), double=True))

    # Footpath on the left, up to the leaf of the gate.
    b, n = Builder("flat-lane-footpath"), 0
    spots = [q for q, _ in points(line, 1, 4, 7)]
    inner, outer = [offset(spots, d) for d in (ROAD + .1, LEFT)]
    kerb = offset(spots, ROAD + .28)
    for i in range(len(spots) - 1):
        a, c, d, e = inner[i], inner[i + 1], kerb[i], kerb[i + 1]
        m = ("kyellow", "kblack")[i % 2]
        b.face(m, *((*q, z) for q, z in ((c, 0), (a, 0), (a, .15), (c, .15))))
        b.face(m, *((*q, .15) for q in (c, a, d, e)))
        b.face(f"slab{(i // 2 * 7) % 3}", *((*q, .145) for q in (e, d, outer[i], outer[i + 1])))
    for i, turn in ((0, 1), (-1, -1)):
        b.face("kblack", *((*q, z) for q, z in ((inner[i], 0), (outer[i], 0), (outer[i], .145), (inner[i], .145))[::turn]))
    once = [(0, 0, 0, 0, (1, 1, 1), (1, 1, 1), (0, 0))]
    nodes.append(dict(name="flat-lane-footpath", mesh=glb.arrays(b, PAINT), copies=once, double=True))

    # Painted hump before the gate.
    b = Builder("flat-lane-hump")
    for k in range(10):
        s0, s1 = ROAD * (k / 5 - 1), ROAD * ((k + 1) / 5 - 1)
        for (d0, z0), (d1, z1) in (((-.45, .004), (-.18, .055)), ((-.18, .055), (.18, .055)), ((.18, .055), (.45, .004))):
            b.face(("kyellow", "kblack")[k % 2], *((*before_gate(line, s, d - 14), z) for s, d, z in ((s0, d0, z0), (s0, d1, z1), (s1, d1, z1), (s1, d0, z0))))
    nodes.append(dict(name="flat-lane-hump", mesh=glb.arrays(b, PAINT), copies=once, double=True))

    # Steel door in the right-hand wall, a few steps before the gate.
    b = Builder("lane-door")
    w = Wall(before_gate(line, -RIGHT + .02, -21), before_gate(line, -RIGHT + .02, -22.2))
    w = w if (w.n[0] * -(line[-1][1] - line[-2][1]) + w.n[1] * (line[-1][0] - line[-2][0])) > 0 else Wall(w.b, w.a)
    b.box("frame", w, -.06, w.L + .06, 0, .05, 0, 2.08)
    b.box("door", w, 0, w.L, .05, .08, .04, 2.02)
    b.box("frame", w, w.L * .5 - .01, w.L * .5 + .01, .08, .085, .04, 2.02)
    nodes.append(dict(name="lane-door", mesh=glb.arrays(b, PAINT)))

    b = Builder("cabinet")
    b.free_box("cabinet", (0, 0), (1, 0), .36, .18, .1, 1.2, "")
    b.free_box("vent", (0, 0), (1, 0), .3, .2, .1, .1 + .06, "")
    b.free_box("concrete", (0, 0), (1, 0), .42, .23, 0, .1)
    q, u = list(points(offset(line, -RIGHT + .27), 1, 150, 5))[0]
    nodes.append(dict(name="prop-lane-cabinet", mesh=glb.arrays(b, PAINT), copies=[(*q, 0, math.atan2(u[1], u[0]), (1, 1, 1), (1, 1, 1), (0, 0))]))

    lamps = [(*q, 0, math.atan2(u[1], u[0]), (1.12,) * 3, (1, 1, 1), (0, 0)) for q, u in points(offset(line, -RIGHT + .35), 34, 20, 14)]
    nodes.append(dict(name="prop-light-pole-lane", mesh=plants.lamp().arrays(), copies=lamps))
    nodes.append(dict(name="prop-lamp-glow-lane", mesh=plants.lamp(True).arrays(), copies=lamps, glow=True))

    # Trees behind both walls. On the left the campus itself is behind the first part.
    buildings, planted = [geom.clean(o["footprint"]) for o in layout["buildings"]], []
    ring = geom.clean(layout["boundary"])
    trees = {}
    for side, step, start, face in ((-1, 7.4, 10, RIGHT), (1, 11.5, 95, LEFT)):
        for q, u in points(line, step, start, 9):
            kind = rng.choice(("neem", "neem", "yard-tree", "mango"))
            small, large, crown, gap, lean = TREES[kind]
            size = rng.uniform(small, large) * (1.08 if side < 0 else .95)
            d, s = side * (face + rng.uniform(2.6, 5.2)), rng.uniform(-1.6, 1.6)
            z = (q[0] + u[0] * s - u[1] * d, q[1] + u[1] * s + u[0] * d)
            if geom.inside(ring, z) or any(geom.edge_dist(p, z) < crown for p in buildings) or any(math.dist(z, o) < 5 for o in planted):
                continue
            planted.append(z)
            # Leaning a little over the wall, towards the light.
            trees.setdefault((kind, "ab"[z[0] < -540]), []).append((*z, 0, rng.uniform(0, 6.28), (size,) * 3, leaf_tint(rng), (rng.uniform(0, .05), math.atan2(-side * u[0], side * u[1]))))
    for q, u in points(offset(line, -RIGHT + .45), 5.3, 26, 24):
        if rng.random() < .4 and all(math.dist(q, l[:2]) > 1.6 for l in lamps):
            trees.setdefault(("verge", "ab"[q[0] < -540]), []).append((*q, 0, rng.uniform(0, 6.28), (rng.uniform(.4, .6),) * 3, tint(rng), (0, 0)))
    made = {}
    for (kind, area), copies in sorted(trees.items()):
        for level in ("near", "far"):
            mesh = made.setdefault((kind, level), foliage.NEAR_FAR[kind][0](1, level == "near").arrays())
            nodes.append(dict(name=f"{'shrub' if kind == 'verge' else 'tree'}-{kind}-{level}-lane-{area}-v1", kind=f"{kind}-{level}-v1", mesh=mesh, copies=copies, double=True))
    path = os.path.join(campus.MODELS, "north-west-lane.glb")
    glb.write(path, "north-west-lane", nodes)
    for n in nodes:
        print(f"  {n['name']}: {len(n.get('copies', [0]))} x {len(n['mesh'][3]) // 3} triangles")
    print(os.path.getsize(path), "bytes")
    for name, p in outlines(layout).items():
        print(f"    {name}: [" + ", ".join(f"[{round(x, 1):g}, {round(y, 1):g}]" for x, y in p) + "],")


if __name__ == "__main__":
    main()
