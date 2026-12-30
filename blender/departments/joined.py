"""Wings that belong to one block. Walls that touch another wing get no windows, equal roofs run through without a parapet
between them, and the few places where the mapped outlines leave a gap get a closed bridge above an open passage."""
import math

import geom
from builder import Wall, edges

GROUPS = [
    {"electronic-1", "electronic-2", "electronic-labs", "electronic-west", "electronic-spine", "electronic-north"},
    {"textile", "textile-west", "textile-east", "textile-2", "petroleum-1", "petroleum-2", "petroleum-3", "petroleum-4"},
    {"automotive", "automotive-south"},
]
# wing that carries the bridge, the wing it reaches, footprint edge it starts from, widest gap in metres
BRIDGES = [
    ("electronic-spine", "electronic-1", 3, 2.5), ("electronic-spine", "electronic-2", 3, 2.5), ("electronic-north", "electronic-labs", 0, 4.6),
    ("textile-west", "textile", 0, 5), ("textile-east", "textile", 3, 4.2), ("textile-2", "textile-east", 1, 5), ("automotive-south", "automotive", 1, 8),
]


def _hit(poly, a, n, far):
    """Distance along n from a to the polygon, or None."""
    best = None
    for e in edges(poly):
        den = n[0] * e.n[0] + n[1] * e.n[1]
        if den > -.2:  # only walls that face the ray
            continue
        d = ((e.a[0] - a[0]) * e.n[0] + (e.a[1] - a[1]) * e.n[1]) / den
        q = (a[0] + n[0] * d, a[1] + n[1] * d)
        s = (q[0] - e.a[0]) * e.u[0] + (q[1] - e.a[1]) * e.u[1]
        if -.01 <= d <= far and -.01 <= s <= e.L + .01 and (best is None or d < best):
            best = d
    return best


def bridge_poly(poly, other, i, far):
    """Outline (counter-clockwise) that fills the gap in front of edge i, up to the other wing."""
    w = Wall(poly[i], poly[(i + 1) % len(poly)])
    n, run, best = max(8, round(w.L / .1)), [], []
    for k in range(n + 1):
        s = w.L * k / n
        d = _hit(other, w.xy(s), w.n, far)
        if d is None:
            run = []
            continue
        run.append((s, d))
        best = run if len(run) > len(best) else best
    if len(best) < 8 or max(d for _, d in best) < .05:
        return None
    keep = [best[0]]
    for a, b, c in zip(best, best[1:], best[2:]):
        if abs((b[1] - a[1]) - (c[1] - b[1])) > .012:
            keep.append(b)
    keep.append(best[-1])
    return [w.xy(best[-1][0]), w.xy(best[0][0]), *(w.xy(s, d) for s, d in keep)]


def snapped(poly, k, reach=.45):
    """Outline k with corners that nearly touch a corner of another wing moved to the shared middle, so no slit stays open."""
    r = []
    for q in poly[k]:
        near = [c for o, p in poly.items() if o != k for c in p if math.dist(c, q) < reach]
        r.append(tuple(sum(c[i] for c in (q, *near)) / (len(near) + 1) for i in (0, 1)))
    return r


def prepare(t, layout):
    """Splits the outline where another wing of the group begins or ends. t.tags: edge -> same, low or high (the other roof)."""
    t.tags, t.bridges = {}, []
    group = next((g for g in GROUPS if t.id in g), None)
    if not group:
        return
    raw = {b["id"]: b for b in layout["buildings"]}
    poly = {k: geom.clean(raw[k]["footprint"]) for k in group}
    poly = {k: snapped(poly, k) for k in poly}
    t.poly = poly[t.id]
    near = [(poly[k], raw[k]["height"]) for k in group if k != t.id]
    for own, other, i, far in BRIDGES:
        if own in group:
            q = bridge_poly(poly[own], poly[other], i, far)
            if q:
                near.append((q, raw[own]["height"]))
                if own == t.id:
                    t.bridges.append(q)
    pts, tags = [], []
    for w in edges(t.poly):
        spans = []
        for q, h in near:
            for e in edges(q):
                if e.u[0] * w.u[0] + e.u[1] * w.u[1] > -.97:
                    continue
                s = sorted((p[0] - w.a[0]) * w.u[0] + (p[1] - w.a[1]) * w.u[1] for p in (e.a, e.b))
                d = [abs((p[0] - w.a[0]) * w.n[0] + (p[1] - w.a[1]) * w.n[1]) for p in (e.a, e.b)]
                a, c = max(0, s[0]), min(w.L, s[1])
                if max(d) < .4 and c - a > .5:
                    spans.append((a if a > .45 else 0, c if c < w.L - .45 else w.L, "same" if abs(h - t.H) < .1 else "low" if h < t.H else "high"))
        at = 0
        for a, c, tag in sorted(spans):
            a = max(a, at)
            if c - a < .3:
                continue
            if a > at + .01:
                pts.append(w.xy(at)), tags.append(None)
            pts.append(w.xy(a)), tags.append(tag)
            at = c
        if at < w.L - .01:
            pts.append(w.xy(at)), tags.append(None)
    t.tags = {i: k for i, k in enumerate(tags) if k}
    t.reshape(pts)


def body_walls(poly, back):
    """One wall line for every edge after moving some of them in (back: edge -> metres), and short walls that close the steps
    between two edges in one line."""
    n, ends, extra = len(poly), [[None, None] for _ in poly], []
    e = edges(poly)
    for k in range(n):
        p, w0, w1, d0, d1 = poly[k], e[k - 1], e[k], -back.get((k - 1) % n, 0), -back.get(k, 0)
        cross = w0.u[0] * w1.u[1] - w0.u[1] * w1.u[0]
        if abs(cross) < .08:
            a, b = (p[0] + w0.n[0] * d0, p[1] + w0.n[1] * d0), (p[0] + w1.n[0] * d1, p[1] + w1.n[1] * d1)
            if d0 != d1:
                extra.append(Wall(a, b))
        else:
            x, y = (d0 * w1.n[1] - d1 * w0.n[1]) / cross, (d1 * w0.n[0] - d0 * w1.n[0]) / cross
            a = b = (p[0] + x, p[1] + y)
        ends[k - 1][1], ends[k][0] = a, b
    return [Wall(*q) for q in ends], extra


def roof(t, wall, mat="roof-flat", trim="concrete-trim"):
    """Flat roof with a parapet along the free edges only."""
    b, z, top, n = t.b, t.roof, t.H, len(t.poly)
    b.polygon(mat, t.poly, z)
    free = {i for i in range(n) if t.tags.get(i) != "same"}

    def line(d):
        ws, _ = body_walls(t.poly, {i: -d for i in free})
        return ws
    inner, out, coping = line(-.18), line(.07), line(-.25)
    for i in free:
        a, c = inner[i], out[i]
        k = coping[i]
        b.face(wall, (*a.b, z), (*a.a, z), (*a.a, top), (*a.b, top))
        b.face(trim, (*c.a, top + .08), (*c.b, top + .08), (*k.b, top + .08), (*k.a, top + .08))
        b.face(trim, (*c.a, top - .04), (*c.b, top - .04), (*c.b, top + .08), (*c.a, top + .08))
        b.face(trim, (*k.b, top - .02), (*k.a, top - .02), (*k.a, top + .08), (*k.b, top + .08))
        for j, x, y in (((i - 1) % n, k.a, c.a), ((i + 1) % n, c.b, k.b)):  # close the ends beside a roof that runs through
            if j not in free:
                b.face(trim, (*x, top - .04), (*y, top - .04), (*y, top + .08), (*x, top + .08))
                b.face(wall, (*x, z), (*y, z), (*y, top - .04), (*x, top - .04))


def bridges(t, wall, mat="roof-flat", trim="concrete-trim"):
    """Upper floors over the gap to the next wing; the ground stays open, so nobody walks into an unmapped wall."""
    b = t.b
    z0 = t.floors[1] - .38
    for k, q in enumerate(t.bridges):
        if k in getattr(t, "own_bridge", {}):
            t.own_bridge[k](t, q)
            continue
        b.polygon("concrete-soffit", q, z0, up=False)
        b.polygon(mat, q, t.roof)
        e = edges(q)
        for w in (e[1], e[-1]):  # the two free sides
            c = w.L / 2
            ops = [dict(s0=c - .6, s1=c + .6, z0=z + .95, z1=z + 2.3, depth=.18) for z in t.floors[1:]] if w.L > 2.6 else []
            b.wall(wall, w, z0, t.H, ops)
            for o in ops:
                b.sill(w, o["s0"], o["s1"], o["z0"])
            for z in t.floors[1:]:
                b.box(trim, w, 0, w.L, 0, .1, z - .36, z - .04, "k")
            b.box(wall, w, 0, w.L, -.18, -.17, t.roof, t.H, "ftblr")
            b.box(trim, w, 0, w.L, -.25, .07, t.H - .04, t.H + .08, "")
