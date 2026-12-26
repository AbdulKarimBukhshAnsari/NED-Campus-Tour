"""Hand-made landmark buildings, exported to web/public/models/<id>.glb.

blender/run.sh blender/landmarks/build.py                 all five
blender/run.sh blender/landmarks/build.py library,mosque  some of them
What is sourced and what is assumed: looks.json. Everything stays inside the layout footprint.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import Kit, Plan, finish  # noqa: E402  (sets up blender/lib)
import campus  # noqa: E402
import geom  # noqa: E402
import parts  # noqa: E402
from builder import Wall, edges  # noqa: E402


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def along(w, q):
    """Distance along wall w of the point closest to q."""
    return (q[0] - w.a[0]) * w.u[0] + (q[1] - w.a[1]) * w.u[1]


def without(a, c, cuts):
    """Interval a-c without the cut intervals."""
    r = [(a, c)]
    for x, y in cuts:
        r = [q for u, v in r for q in ((u, min(v, x)), (max(u, y), v)) if q[1] - q[0] > .05]
    return r


def windows(at, floors, width, sill, head, fill="glass", **k):
    return [dict(s0=s - width / 2, s1=s + width / 2, z0=z + sill, z1=z + head, fill=fill, **k) for s in at for z in floors]


# --- Administration Block -------------------------------------------------------------------------
def admin_block(b, p, door, around, info):
    """Storeys and height come from the layout; the towers rise above it."""
    i, s0 = geom.nearest_edge(p, door)
    pl = Plan(p[i], p[(i + 1) % len(p)])
    L, e, D, base = pl.L, .75, 44.6, .45
    top = max(info["height"], base + .85 + 3.1 * info["levels"])
    roof = top - .85
    fh = (roof - base) / info["levels"]
    floors = [base + k * fh for k in range(info["levels"])]
    F, B1, W = 5.0, 17.5, 11.5  # front line, back of the front block, wing width
    body = pl.poly((e, F), (L - e, F), (L - e, D), (L - e - W, D), (L - e - W, B1), (s0 + 5.5, B1), (s0 + 5.5, D - 8),
                   (s0 - 5.5, D - 8), (s0 - 5.5, B1), (e + W, B1), (e + W, D), (e, D))
    walls = edges(body)
    T, tw = 7.0, 6.4  # towers: distance from the end, width
    # Front: small deep windows, taller glazing over the entrance.
    w = walls[0]
    c = s0 - e
    ops = [dict(s0=c - 3, s1=c + 3, z0=base, z1=base + 2.75, cols=5, fill="glass-green", reveal="white", depth=.5)]
    ops += windows([c - 4.4, c - 1.5, c + 1.5, c + 4.4], floors[1:], 1.7, .75, 2.5, "glass-green", reveal="white", depth=.5, cols=2)
    a0, a1 = T + tw - e + .5, c - 6.2
    n = max(1, int((a1 - a0) / 2.4))
    at = [a0 + (a1 - a0) * (j + .5) / n for j in range(n)]
    at += [2 * c - s for s in at] + [1.9, 4.4, w.L - 1.9, w.L - 4.4]
    ops += windows(at, floors, 1.15, .95, 2.3, reveal="white", depth=.5)
    b.wall("white", w, 0, top, ops)
    for s in at:
        for z in floors:
            b.box("pale-grey", w, s - .72, s + .72, 0, .1, z + .78, z + .95, "k")
        for z in floors[1:]:
            b.box("pale-grey", w, s - .58, s + .58, 0, .07, z - .85, z + .78, "ktb")
    # Sides: sloping shades on the wings, and the tall round-topped outline on the front block.
    for k in (1, 11):
        w = walls[k]
        near = (lambda y: y) if k == 1 else (lambda y, w=w: w.L - y)
        mid = near((B1 - F) / 2)
        at = [near(15.0 + 2.8 * j) for j in range(9)]
        b.wall("white", w, 0, top, windows(at, floors, 1.5, .95, 2.35, reveal="white", depth=.4, cols=2))
        for z in floors:
            b.awning("pale-grey", w, min(at) - 1.0, max(at) + 1.0, z + 2.8, .72, .45)
        b.arch_outline("concrete", w, mid - 1.5, mid + 1.5, .5, top - 3.6)
        b.box("concrete", w, mid - .28, mid + .28, 0, .1, .5, top - 3.4, "k")
    # Courts and wing ends.
    for k in range(2, 11):
        w = walls[k]
        at = parts.bays(w, 1.2, 1.2, 3.1)
        b.wall("white", w, 0, top, windows(at, floors, 1.5, .95, 2.35, reveal="white", depth=.3, cols=2))
        for s in at:
            for z in floors:
                parts.shade(b, "pale-grey", w, s - .95, s + .95, z + 2.55, .5)
    b.ring("concrete", body, 0, .1, 0, base)
    parts.roof(b, "white", body, roof, top, "pale-grey")
    # Two towers with grey panels and tall green glass strips.
    h = top + 2.4
    for t0 in (T, L - T - tw):
        q = pl.rect(t0, t0 + tw, F - 1.7, F - 1.7 + tw)
        for k, w in enumerate(edges(q)):
            strips = [(1.35, 2.55), (tw - 2.55, tw - 1.35)] if k == 0 else []
            low = roof if k == 2 else 0
            b.wall("dark-concrete", w, low, h, [dict(s0=x0, s1=x1, z0=1.1, z1=h - 1.3, rows=9, fill="glass-green",
                                                    reveal="dark-concrete", depth=.4) for x0, x1 in strips])
            z = max(low, .1)
            while z < h - .3:
                z1 = min(z + 1.62, h)
                for x0, x1 in without(0, w.L, strips):
                    n = max(1, round((x1 - x0) / 2.2))
                    for j in range(n):
                        b.box("tower-panel", w, x0 + (x1 - x0) * j / n + .03, x0 + (x1 - x0) * (j + 1) / n - .03,
                              0, .07, z + .03, z1 - .03)
                z = z1
        b.polygon("roof", q, h)
        b.ring("concrete", q, -.3, .16, h, h + .4, "")
    # Flat-roofed car porch on thick square posts.
    f = pl.w
    b.box("white", f, s0 - 7.6, s0 + 7.6, -F, -.3, 3.55, 4.4, "k")
    b.box("pale-grey", f, s0 - 7.75, s0 + 7.75, -F, -.15, 4.15, 4.45, "k")
    for s in (-6.7, -3.6, 3.6, 6.7):
        b.box("concrete", f, s0 + s - .45, s0 + s + .45, -1.35, -.45, 0, 3.55, "tb")
    parts.steps(b, "concrete", walls[0], c - 4.4, c + 4.4, 1.3, base, 3, .32)
    # Planted strips beside the porch, and lawns in the open courts.
    for x0, x1 in ((s0 - 13.4, s0 - 8.4), (s0 + 8.4, s0 + 13.4)):
        b.box("concrete", f, x0, x1, -3.0, -1.2, 0, .4, "b")
        b.box("leaf", f, x0 + .2, x1 - .2, -2.8, -1.4, .4, .95, "b")
    for x0, x1 in ((e + W, s0 - 5.5), (s0 + 5.5, L - e - W)):
        b.polygon("paving", pl.rect(x0, x1, B1, D), .04)
        b.polygon("lawn", pl.rect(x0 + 1.4, x1 - 1.4, B1 + 1.6, D - 1), .08)
        for y in range(5):
            c0 = pl.pt((x0 + x1) / 2 + (-1) ** y * 1.6, B1 + 4 + y * 5)
            b.lathe("leaf", c0, [(.5, .08), (1.1, .8), (.8, 1.7), (0, 2.1)], 7)
    sp = parts.RoofSpace(body, random.Random(4))
    for s in (s0, e + 6, L - e - 6):
        parts.stair_head(b, sp, roof, "white", "pale-grey", near=pl.pt(s, 20))
    for s in (e + 6, L - e - 6):
        parts.water_tank(b, sp, roof, "box", near=pl.pt(s, 34))
    parts.ac_units(b, sp, roof, 8)


# --- Library ---------------------------------------------------------------------------------------
def free_wall(w, around, reach=1.8):
    """False for walls that stand against the building next door."""
    return all(around.clear(w, w.L * t, reach) for t in (.1, .3, .5, .7, .9))


def library(b, p, door, around, info):
    """Reference building: tall concrete fins over a cream ground floor, wide steps under a deep grey beam."""
    H, base = 11.4, .6
    body = geom.offset(p, -.65)
    front, _ = geom.nearest_edge(p, door)
    floors, roof = [base, 4.3, 7.5], 10.7
    for i, w in enumerate(edges(body)):
        n = max(1, round((w.L - 1.6) / 2.3))
        bay = (w.L - 1.6) / n
        mids = [.8 + (j + .5) * bay for j in range(n)]
        open_side = free_wall(w, around) and w.L > 4
        ops = []
        if open_side:
            for z in floors[1:]:
                ops += [dict(s0=s - bay / 2 + .32, s1=s + bay / 2 - .32, z0=z + .75, z1=z + 2.75, fill="glass", reveal="cream", depth=.3) for s in mids]
        if i == front:
            s0 = along(w, door)
            half = min(s0, w.L - s0) - .7
            ops.append(dict(s0=s0 - half, s1=s0 + half, z0=0, z1=3.55, depth=3.3, fill="glass", reveal="cream"))
        elif open_side:
            ops += windows(mids, [base], 1.5, .9, 2.4, reveal="cream", cols=2)
            for s in mids:
                parts.shade(b, "concrete", w, s - .95, s + .95, base + 2.58, .5)
        b.wall("cream", w, 0, H, ops)
        if open_side:
            for j in range(n + 1):
                s = .8 + j * bay
                b.box("concrete", w, s - .13, s + .13, 0, .6, 4.1, 10.35)
            b.box("concrete", w, .4, w.L - .4, 0, .62, 10.35, 10.8)
            if i != front:
                b.box("concrete", w, .4, w.L - .4, 0, .62, 3.75, 4.1)
        if i != front:
            b.box("concrete", w, 0, w.L, 0, .08, 0, base, "kb")
            continue
        # Entrance: glass wall 3.3 m back, wide steps, handrails, deep beam.
        r = -3.3
        b.box("concrete", w, .35, w.L - .35, 0, .6, 3.3, 4.75)
        b.box("dark-concrete", w, s0 - 5.2, s0 + 5.2, .6, .64, 3.75, 4.3)  # plain name panel, no letters
        for k in range(4):
            b.box("paving", w, s0 - half, s0 + half, r, -.35 * k, base * k / 4, base * (k + 1) / 4, "kblr")
        for k in range(1, 10):
            s = s0 - half + 2 * half * k / 10
            if abs(s - s0) > 1.4:
                b.box("metal", w, s - .05, s + .05, r, r + .12, base, 3.55, "ktb")
        b.box("metal", w, s0 - half, s0 + half, r, r + .1, 2.85, 2.97)
        for s in (-1.35, 1.35):
            b.box("concrete", w, s0 + s - .15, s0 + s + .15, r, r + .5, base, 3.55, "ktb")
        b.box("concrete", w, s0 - 1.2, s0 + 1.2, r, r + .5, 2.85, 3.55, "kt")
        for s in (-1.2, .02):
            b.box("wood", w, s0 + s, s0 + s + 1.18, r, r + .06, base, 2.85, "kb")
        for s in (-.14, .14):
            b.box("tank", w, s0 + s - .03, s0 + s + .03, r + .06, r + .13, 1.5, 2.1)
        for s in (-half + .8, -3.0, 3.0, half - .8):
            b.rail(w, s0 + s, -1.15, base, -.05, 0)
        for s in (-half * .55, half * .55):
            b.box("concrete", w, s0 + s - .28, s0 + s + .28, -.55, .05, 0, 3.35, "tb")
    parts.roof(b, "cream", body, roof, H, "concrete")
    sp = parts.RoofSpace(body, random.Random(2))
    parts.stair_head(b, sp, roof, near=lerp(p[0], p[1], .3))
    parts.water_tank(b, sp, roof, "box", near=lerp(p[0], p[1], .2))
    parts.roof_monitor(b, sp, roof, 5)
    parts.ac_units(b, sp, roof, 6)


def library_circulation(b, p, door, around, info):
    """Circulation building: same colours, deep concrete window boxes and a two-storey glazed entrance bay."""
    H, base = 11.4, .45
    body = geom.offset(p, -.65)
    front, _ = geom.nearest_edge(p, door)
    floors, roof = [base, 4.05, 7.35], 10.7
    for i, w in enumerate(edges(body)):
        ops = []
        s0 = along(w, door) if i == front else None
        if free_wall(w, around) and w.L > 5:
            for s in parts.bays(w, .9, .9, 3.05, s0):
                for k, z in enumerate(floors):
                    if s0 is not None and abs(s - s0) < 5.6 and k < 2:
                        continue
                    z0, z1 = z + (.95 if k == 0 else .7), z + 2.55
                    ops.append(dict(s0=s - 1, s1=s + 1, z0=z0, z1=z1, fill="glass", reveal="cream", depth=.3, cols=2))
                    if k:
                        parts.surround(b, "concrete", w, s - 1, s + 1, z0, z1, .55, .16)
                    else:
                        parts.shade(b, "concrete", w, s - 1.2, s + 1.2, z1 + .2, .55, .14)
        if i == front:
            ops.append(dict(s0=s0 - 4.4, s1=s0 + 4.4, z0=0, z1=6.7, depth=2.6, fill="glass-green", reveal="cream"))
        b.wall("cream", w, 0, H, ops)
        if w.L > 5:
            b.box("concrete", w, 0, w.L, 0, .3, 10.25, 10.75)
        for a, c in without(0, w.L, [(s0 - 4.4, s0 + 4.4)] if i == front else []):
            b.box("concrete", w, a, c, 0, .08, 0, base, "kb")
        if i != front:
            continue
        r = -2.6
        for s in (-4.75, 4.2):
            b.box("concrete", w, s0 + s, s0 + s + .55, 0, .6, 0, 7.3, "kb")
        b.box("concrete", w, s0 - 4.2, s0 + 4.2, 0, .6, 6.55, 7.3, "klr")
        for k in range(3):
            b.box("paving", w, s0 - 4.4, s0 + 4.4, r, -.35 * k, .15 * k, .15 * (k + 1), "kblr")
        for k in range(1, 8):
            s = s0 - 4.4 + 1.1 * k
            b.box("metal", w, s - .05, s + .05, r, r + .14, base if abs(s - s0) > .9 else 3.0, 6.7, "ktb")
        for z in (3.0, 4.8):
            b.box("metal", w, s0 - 4.4, s0 + 4.4, r, r + .12, z - .06, z + .06, "klr")
        b.box("concrete", w, s0 - 2, s0 + 2, r, r + 1.3, 3.06, 3.3)
        for s in (-1.1, .02):
            b.box("wood", w, s0 + s, s0 + s + 1.08, r, r + .06, base, 2.94, "kb")
        for s in (-4.0, 4.0):
            b.rail(w, s0 + s, -.75, base, -.05, 0)
    parts.roof(b, "cream", body, roof, H, "concrete")
    sp = parts.RoofSpace(body, random.Random(5))
    parts.stair_head(b, sp, roof, near=p[7])
    parts.water_tank(b, sp, roof, "round", near=p[8])
    parts.roof_monitor(b, sp, roof, 6)
    parts.roof_monitor(b, sp, roof, 6)
    parts.ac_units(b, sp, roof, 6)


# --- Auditorium ------------------------------------------------------------------------------------
def auditorium(b, p, door, around, info):
    """Fan plan with a pointed front. A plain many-sided mass leans out over a glazed ground floor on slim columns."""
    n = len(p)
    f = max((1, 3), key=lambda i: math.dist(p[i], p[(i + 1) % n]))  # wide end of the fan
    a, c, d, e = p[(f + 1) % n], p[(f + 2) % n], p[(f + 3) % n], p[f]  # side a-c, narrow end c-d, side d-e, front e-a
    pf = Plan(e, a)
    fan = [lerp(a, c, .14), lerp(a, c, .93), lerp(c, d, .17), lerp(c, d, .83), lerp(d, e, .07), lerp(d, e, .86),
           pf.pt(pf.L * .2, 1.7), pf.pt(pf.L * .5, .1), pf.pt(pf.L * .8, 1.7)]
    lift, top, base = 3.9, 9.4, .36
    lo, hi = geom.offset(fan, -.95), geom.offset(fan, .55)
    b.prism("paving", geom.offset(fan, -.3), 0, base / 2)
    b.prism("paving", geom.offset(fan, -.7), base / 2, base)
    # Leaning upper part, made of large panels with fine joints.
    for i in range(len(fan)):
        j = (i + 1) % len(fan)
        q = [(*lo[i], lift), (*lo[j], lift), (*hi[j], top), (*hi[i], top)]
        b.face("concrete", *q)
        w = Wall(lo[i], lo[j])
        k, rows, g = max(1, round(w.L / 2.9)), 3, .035

        def at(u, v):
            x = [q[0][m] * (1 - u) * (1 - v) + q[1][m] * u * (1 - v) + q[2][m] * u * v + q[3][m] * (1 - u) * v for m in range(3)]
            return (x[0] + w.n[0] * .06, x[1] + w.n[1] * .06, x[2] - .015)
        for x in range(k):
            for y in range(rows):
                u0, u1 = x / k + g / w.L, (x + 1) / k - g / w.L
                v0, v1 = y / rows + g / 5.5, (y + 1) / rows - g / 5.5
                b.face("white", at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1))
    b.polygon("pale-grey", lo, lift, up=False)
    b.ring("concrete", lo, -.05, .12, lift - .12, lift + .16)
    parts.roof(b, "white", hi, top, top + .55, "concrete", out=.12)
    b.prism("pale-grey", geom.offset(fan, -2.4), top, top + 1.0, "roof")
    cd = Plan(c, d)
    b.prism("white", cd.rect(1.6, cd.L - 1.6, 1.4, 7.4), top, top + 2.6, "roof")  # stage tower
    b.ring("concrete", cd.rect(1.6, cd.L - 1.6, 1.4, 7.4), -.2, .12, top + 2.6, top + 2.85, "")
    # Ground floor, set back behind slim columns.
    ground = geom.offset(fan, -2.7)
    m = len(ground)
    entry = min(range(m), key=lambda k: geom.seg_dist(door, ground[k], ground[(k + 1) % m])[0])

    def glazing(x0, x1):
        k = max(1, round((x1 - x0) / 5))
        return [dict(s0=x0 + (x1 - x0) * j / k + .1, s1=x0 + (x1 - x0) * (j + 1) / k - .1, z0=base + .35, z1=3.55, cols=3,
                     fill="glass", reveal="dark-concrete", depth=.12) for j in range(k)]

    for i, w in enumerate(edges(ground)):
        glazed = i != 2 and w.L > 1.2
        ops = []
        if i == entry:
            s0 = along(w, door)
            for x in without(.25, w.L - .25, [(s0 - 1.9, s0 + 1.9)]):
                ops += glazing(*x)
            ops.append(dict(s0=s0 - 1.5, s1=s0 + 1.5, z0=base, z1=3.0, cols=4, fill="glass-green", reveal="wood", depth=.3))
            for s in (-1.9, 1.55):
                b.box("wood", w, s0 + s, s0 + s + .35, 0, 1.5, base, 3.35, "kb")
            b.box("wood", w, s0 - 1.55, s0 + 1.55, 0, 1.5, 3.0, 3.35, "klr")
        elif glazed:
            ops = glazing(.2, w.L - .2)
        b.wall("dark-concrete" if glazed else "pale-grey", w, 0, lift, ops)
    for w in edges(geom.offset(fan, -1.2)):
        k = max(1, round(w.L / 3.3))
        for j in range(k):
            s = w.L * j / k
            if math.dist(w.xy(s), door) < 3.0:  # keep the way to the door open
                s += 1.6 if along(w, door) < s else -1.6
            b.cylinder("white", w.xy(s), .17, base, lift, 10, top=False)


# --- Mosque ----------------------------------------------------------------------------------------
def mosque(b, p, door, around, info):
    """White prayer hall with an arcade on the entrance side, one dome and one minaret. The look is assumed."""
    i, s0 = geom.nearest_edge(p, door)
    pl = Plan(p[i], p[(i + 1) % len(p)])
    L, base, H = pl.L, .45, 9.4
    f = pl.w
    hall = pl.rect(.75, L - .75, 4.4, 22.0)
    # Hall: tall arched windows, small round-topped ones above, as described for the inside.
    for k, w in enumerate(edges(hall)):
        n = 9 if k in (0, 2) else 5
        bay = (w.L - 1.2) / n
        at = [.6 + (j + .5) * bay for j in range(n)]
        ops = []
        for j, s in enumerate(at):
            middle = j == n // 2
            if k == 0 and middle:
                ops.append(dict(s0=s - 1.3, s1=s + 1.3, z0=base, z1=3.9, arch=1.6, fill="wood", reveal="white", depth=.4, cols=2))
            elif not (k == 3 and middle):  # prayer niche in the west wall
                ops.append(dict(s0=s - .8, s1=s + .8, z0=1.35, z1=5.0, arch=1.05, fill="glass", reveal="white", depth=.35, cols=2, rows=4))
            if k != 0 or not middle:
                ops.append(dict(s0=s - .45, s1=s + .45, z0=6.6, z1=8.0, arch=.45, fill="glass", reveal="white", depth=.3))
        b.wall("white", w, 0, H, ops)
        for j in range(n + 1):
            s = .6 + j * bay
            b.box("white", w, s - .22, s + .22, 0, .22, base, 8.55, "kb")
        b.box("pale-grey", w, 0, w.L, 0, .3, 8.55, 8.8)
        b.box("concrete", w, 0, w.L, 0, .25, 0, base, "kb")
        if k == 3:
            s = at[n // 2]
            b.box("white", w, s - 1.7, s + 1.7, 0, .5, 0, 6.2, "kb")
            b.arch_outline("teal", w.out(.5), s - 1.0, s + 1.0, .8, 4.2, .12, .04)
    parts.roof(b, "white", hall, 8.7, H, "pale-grey")
    # Arcade across the entrance side with a taller central arch.
    y0, y1, top = .85, 4.4, 5.35
    front = Plan(pl.pt(.75, y0), pl.pt(L - .75, y0)).w
    c = along(front, door)
    half, corner = 2.9, 4.0  # half the central bay, width of the solid corners
    left = [(corner + (c - half - corner) * j / 3, corner + (c - half - corner) * (j + 1) / 3) for j in range(3)]
    for x0, x1 in left + [(2 * c - v, 2 * c - u) for u, v in left]:
        m, h = (x0 + x1) / 2, (x1 - x0) / 2 - .35
        b.arch_panel("white", front, x0, x1, 0, top, m - h, m + h, 2.55, h * 1.12, -.5, 0, 7, back=True, sill=False)
    b.arch_panel("white", front, c - half, c + half, 0, 7.6, c - 1.95, c + 1.95, 3.5, 2.5, -.7, .35, 9, back=True, sill=False)
    b.box("white", front, c - half, c + half, -.7, .35, 0, 7.6, "fktb")
    b.box("pale-grey", front, c - half - .12, c + half + .12, -.8, .47, 7.6, 7.85, "")
    b.arch_outline("teal", front.out(.35), c - 2.3, c + 2.3, .5, 3.6, .16, .05)
    for x0, x1 in ((0, corner), (2 * c - corner, front.L)):  # solid corners
        b.box("white", front, x0, x1, -1.2, 0, 0, top, "tb")
        b.arch_outline("pale-grey", front, x0 + 1.1, x1 - 1.1, .6, 2.6, .14, .05)
    for x0, x1 in ((0, .4), (front.L - .4, front.L)):
        b.box("white", front, x0, x1, y0 - y1, -1.2, 0, top, "tbfk")
    b.box("roof", front, 0, front.L, y0 - y1, 0, top - .12, top)
    for x0, x1 in ((0, c - half), (c + half, front.L)):
        b.box("pale-grey", front, x0, x1, -.35, .1, top, top + .3, "")
    b.box("paving", front, 0, front.L, y0 - y1, -.9, 0, base, "kb")
    b.box("paving", front, corner, front.L - corner, -.9, -.5, 0, base / 2, "kb")
    # Lower rear part, over the footprint's narrow end.
    x = [along(f, q) for q in (p[0], p[8])]
    depth = min(-((q[0] - f.a[0]) * f.n[0] + (q[1] - f.a[1]) * f.n[1]) for q in (p[0], p[8]))
    for k, w in enumerate(edges(pl.rect(min(x) + .75, max(x) - .75, 22.0, depth - .75))):
        if k == 0:
            continue
        n = max(1, round((w.L - 1) / 3.1))
        bay = (w.L - 1) / n
        b.wall("white", w, 0, 4.9, [dict(s0=.5 + (j + .5) * bay - .7, s1=.5 + (j + .5) * bay + .7, z0=1.35, z1=3.5, arch=.9,
                                         fill="glass", reveal="white", depth=.3, cols=2) for j in range(n)])
        b.box("concrete", w, 0, w.L, 0, .25, 0, base, "kb")
    parts.roof(b, "white", pl.rect(min(x) + .75, max(x) - .75, 22.0, depth - .75), 4.3, 4.9, "pale-grey")
    # Drum with small round-topped windows, then the dome.
    m, r, n = pl.pt(s0, 13.2), 6.1, 16
    ring = [(m[0] + r * math.cos(2 * math.pi * k / n), m[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    b.prism("white", geom.offset(ring, .5), 8.7, 9.7)
    for w in edges(ring):
        h = w.L / 2
        b.wall("white", w, 9.7, 12.2, [dict(s0=h - .42, s1=h + .42, z0=10.25, z1=11.75, arch=.42, fill="glass", reveal="white", depth=.25)])
    b.ring("pale-grey", ring, -.4, .25, 12.2, 12.5, "")
    b.ring("teal", ring, -.4, .1, 12.5, 12.68, "")
    b.lathe("dome", m, [(5.95, 12.6), (6.15, 13.3), (6.2, 14.1), (6.05, 15.0), (5.65, 15.95), (5.0, 16.85), (4.1, 17.65),
                        (3.05, 18.3), (1.95, 18.8), (.95, 19.2), (.3, 19.55), (0, 19.75)], 32)
    finial(b, m, 19.6, 1)
    # Minaret on the entrance corner.
    q = pl.pt(L - 2.7, 2.75)
    b.free_box("white", q, f.u, 1.6, 1.6, 0, 9.4)
    b.free_box("pale-grey", q, f.u, 1.78, 1.78, 9.4, 9.75, "")
    turn = math.atan2(f.u[1], f.u[0]) + math.pi / 8
    b.lathe("white", q, [(1.42, 9.75), (1.42, 10.4), (1.22, 10.7), (1.08, 19.6), (1.75, 20.5)], 8, turn)
    for z in (13.4, 16.6):
        b.lathe("teal", q, [(1.1, z), (1.27, z + .05), (1.27, z + .25), (1.05, z + .3)], 8, turn)
    b.lathe("pale-grey", q, [(1.75, 20.5), (1.85, 20.5), (1.85, 20.75), (0, 20.75)], 8, turn)
    b.lathe("white", q, [(1.72, 20.75), (1.72, 21.6), (1.6, 21.6), (1.6, 20.75)], 8, turn)
    b.lathe("white", q, [(.85, 20.75), (.85, 23.9), (1.15, 24.15), (1.15, 24.35), (0, 24.35)], 8, turn)
    for w in edges([(q[0] + .85 * math.cos(turn + k * math.pi / 4), q[1] + .85 * math.sin(turn + k * math.pi / 4)) for k in range(8)]):
        b.arch_outline("teal", w, w.L / 2 - .17, w.L / 2 + .17, 21.0, 23.0, .05, .02)
    b.lathe("dome", q, [(.95, 24.35), (1.02, 24.8), (.92, 25.35), (.6, 25.85), (.2, 26.2), (0, 26.4)], 16)
    finial(b, q, 26.3, .6)


def finial(b, c, z, k):
    b.lathe("gold", c, [(.12 * k, z), (.1 * k, z + .5 * k), (.3 * k, z + .75 * k), (.1 * k, z + 1.0 * k), (.05 * k, z + 1.8 * k), (0, z + 1.9 * k)], 8)


MAKE = {"admin-block": admin_block, "library": library, "library-circulation": library_circulation,
        "auditorium": auditorium, "mosque": mosque}


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    layout = campus.load()
    info = {x["id"]: x for x in layout["buildings"]}
    for bid in args[0].split(",") if args else MAKE:
        campus.reset()
        p = [tuple(map(float, q)) for q in info[bid]["footprint"]]
        assert geom.area(p) > 0
        b, e = Kit(bid), info[bid]["entrances"][0]
        MAKE[bid](b, p, (e["x"], e["y"]), campus.Surroundings(layout, bid).near(p), info[bid])
        assert b.tris <= 20000, f"{bid}: {b.tris} triangles"
        finish(b, p)


main()
