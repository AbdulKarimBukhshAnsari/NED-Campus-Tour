"""Hand-made landmark buildings, exported to web/public/models/<id>.glb.

blender/run.sh blender/landmarks/build.py                 all five
blender/run.sh blender/landmarks/build.py library,mosque  some of them
Shapes and colours follow research/looks.json; what is still assumed: looks.json beside this file.
Nothing below head height leaves the layout footprint.
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import Kit, Plan, finish  # noqa: E402  (sets up blender/lib)
import campus  # noqa: E402
import facade  # noqa: E402
import geom  # noqa: E402
import parts  # noqa: E402
from builder import Wall, edges  # noqa: E402
from facade import cut  # noqa: E402


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def along(w, q):
    """Distance along wall w of the point closest to q."""
    return (q[0] - w.a[0]) * w.u[0] + (q[1] - w.a[1]) * w.u[1]


def spread(a, c, bay):
    """Centres of equal bays between a and c."""
    n = max(1, round((c - a) / bay))
    return [a + (c - a) * (j + .5) / n for j in range(n)]


def free_wall(w, around, reach=1.8):
    """False for walls that stand against the building next door."""
    return all(around.clear(w, w.L * t, reach) for t in (.1, .3, .5, .7, .9))


# --- Administration Block ("White House") -----------------------------------------------------------
def admin_block(b, p, door, around):
    """Long plain three-storey front with small dark windows, the centre raised a little, a small porch on square
    posts, a panelled stair tower near each end, and wings round open courts."""
    i, s0 = geom.nearest_edge(p, door)
    pl = Plan(p[i], p[(i + 1) % len(p)])
    L, e, D, base, fh = pl.L, .75, 44.6, .45, 3.4
    roof, floors = base + 3 * fh, [base + k * fh for k in range(3)]
    top = roof + .85
    F, B1, W = 5.0, 17.5, 11.5  # front line, back of the front block, wing width
    body = pl.poly((e, F), (L - e, F), (L - e, D), (L - e - W, D), (L - e - W, B1), (s0 + 5.5, B1), (s0 + 5.5, D - 8),
                   (s0 - 5.5, D - 8), (s0 - 5.5, B1), (e + W, B1), (e + W, D), (e, D))
    walls = edges(body)
    T, tw = 5.2, 5.4  # towers: distance from the end, width
    w, c, wall = walls[0], s0 - e, "plaster-wall"
    # Front: a larger ground row, then two rows of small windows; glazed doors in the middle.
    a0, a1 = T + tw - e + .5, c - 6.6
    side = spread(a0, a1, 2.55)
    at = side + [2 * c - s for s in side] + [1.3, 3.3, w.L - 1.3, w.L - 3.3]
    mid = [c - 5.1, c - 2.55, c, c + 2.55, c + 5.1]
    entry = [dict(s0=c - 2.9, s1=c + 2.9, z0=base, z1=base + 2.75, cols=6, fill="glass-window", kind="door", depth=.45),
             *(dict(s0=c + x - .8, s1=c + x + .8, z0=base + .9, z1=base + 2.5, depth=.3) for x in (-5.1, 5.1))]
    small = [dict(s0=s - .55, s1=s + .55, z0=z + 1.05, z1=z + 2.25, depth=.32, ajar=b.rng.random() < .1) for s in at for z in floors[1:]]
    small += [dict(s0=s - .8, s1=s + .8, z0=z + .95, z1=z + 2.45, depth=.32, ajar=b.rng.random() < .1) for s in mid for z in floors[1:]]
    ground = [dict(s0=s - .75, s1=s + .75, z0=base + .95, z1=base + 2.45, depth=.32, grille="bars") for s in at]
    b.wall(wall, w, 0, top, entry + small + ground)
    for s in at:
        for z in floors:
            h = .75 if z == base else .55
            b.sill(w, s - h, s + h, z + (.95 if z == base else 1.05))
            parts.shade(b, "concrete-trim", w, s - h - .15, s + h + .15, z + (2.62 if z == base else 2.42), .32, .08)
    for s in mid:
        for z in floors[1:]:
            b.sill(w, s - .8, s + .8, z + .95)
    b.box("concrete-trim", w, 0, w.L, 0, .06, floors[1] - .28, floors[1] - .16, "k")
    # Raised centre with a flat cap; it runs back over the front block.
    up = pl.rect(s0 - 7.4, s0 + 7.4, F - .18, F + 7.5)
    for k, f in enumerate(edges(up)):
        b.wall(wall, f, top - .85 if k else floors[1] - .16, top + 1.15,
               [dict(s0=7.4 + s - c - .8, s1=7.4 + s - c + .8, z0=z + .95, z1=z + 2.45, depth=.4, ajar=b.rng.random() < .15)
                for s in mid for z in floors[1:]] if k == 0 else [])
    b.box(wall, pl.w, s0 - 7.4, s0 + 7.4, -F, -F + .18, floors[1] - .17, floors[1] - .16, "tkflr")
    facade.flat_roof(b, wall, up, top + .55, top + 1.15)
    # Sides, courts and wing ends.
    for k in range(1, 12):
        w = walls[k]
        outer = k in (1, 11)
        if outer:
            near = (lambda y: y) if k == 1 else (lambda y, w=w: w.L - y)
            at = [near(14.6 + 2.8 * j) for j in range(9)]
            facade.window_wall(b, w, wall, 0, top, floors, at, 1.5, .95, 1.45, hood="slope", hood_out=.72, ac=.2, depth=.25)
            m = near((B1 - F) / 2)  # tall outline with a round head, from the photo of the side wall
            b.arch_outline("concrete-trim", w, m - 1.5, m + 1.5, .5, top - 3.6)
            b.box("concrete-trim", w, m - .28, m + .28, 0, .1, .5, top - 3.4, "k")
            facade.drains(b, w, [near(13.1), near(28.4)], roof)
            continue
        facade.window_wall(b, w, wall, 0, top, floors, parts.bays(w, 1.2, 1.2, 3.1), 1.5, .95, 1.45, hood="flat", hood_out=.5,
                           sills=w.L > 12, ac=.3)
        if w.L > 12:
            facade.drains(b, w, [.6, w.L - .6], roof)
    facade.plinth(b, body, base)
    facade.flat_roof(b, wall, body, roof, top)
    # Stair towers: grey panels, two tall green glass strips each. The left one has blue panels at the top.
    h = top + 1.0
    for n, t0 in enumerate((T, L - T - tw)):
        q = pl.rect(t0, t0 + tw, F - 1.3, F - 1.3 + tw)
        for k, w in enumerate(edges(q)):
            strips = [(1.0, 2.2), (tw - 2.2, tw - 1.0)] if k == 0 else []
            low = roof if k == 2 else 0
            b.wall("concrete-dark", w, low, h, [dict(s0=x0, s1=x1, z0=1.1, z1=h - 1.2, rows=8, cols=1, fill="glass-green-tall",
                                                    reveal="concrete-dark", depth=.35) for x0, x1 in strips])
            z = max(low, .1)
            while z < h - .3:
                z1 = min(z + 1.62, h)
                for x0, x1 in cut(0, w.L, strips):
                    j = max(1, round((x1 - x0) / 1.8))
                    for m in range(j):
                        b.box("paint-accent" if n == 0 and z > h - 3.4 else "tile-panel", w, x0 + (x1 - x0) * m / j + .02,
                              x0 + (x1 - x0) * (m + 1) / j - .02, 0, .05, z + .02, z1 - .02)
                z = z1
        b.polygon("roof-flat", q, h)
        b.ring("concrete-trim", q, -.25, .12, h, h + .35, "")
    # Small porch on square posts, with two steps and a ramp beside it.
    f, half = pl.w, 4.6
    b.box("plaster-wall", f, s0 - half, s0 + half, -F, -.7, 3.45, 4.0, "k")
    b.box("concrete-trim", f, s0 - half - .1, s0 + half + .1, -F, -.6, 4.0, 4.12, "k")
    b.box("plaster-wall", f, s0 - half + .3, s0 + half - .3, -F, -1.0, 3.25, 3.45, "kt")
    for s in (-half + .5, half - .5):
        for d in (-1.2, -3.4):
            b.box("plaster-wall", f, s0 + s - .22, s0 + s + .22, d - .22, d + .22, 0, 3.45, "tb")
            b.box("concrete-dark", f, s0 + s - .26, s0 + s + .26, d - .26, d + .26, 0, .35, "b")
    parts.steps(b, "paving-steps", walls[0], c - 3.4, c + 3.4, 1.1, base, 3, .32)
    b.ramp(walls[0], c + 4.5, c + 5.9, 1.1, 4.1, base)
    b.box("paving-steps", walls[0], c + 4.35, c + 5.9, 0, 1.1, 0, base, "kb")
    b.slope_rail(walls[0], c + 5.85, 1.1, base, 4.1, .02)
    # Courts: paving with lawns and round shrubs.
    for x0, x1 in ((e + W, s0 - 5.5), (s0 + 5.5, L - e - W)):
        b.polygon("paving-pavers", pl.rect(x0, x1, B1, D), .04)
        b.polygon("lawn", pl.rect(x0 + 1.4, x1 - 1.4, B1 + 1.6, D - 1), .08)
        for y in range(5):
            q = pl.pt((x0 + x1) / 2 + (-1) ** y * 1.6, B1 + 4 + y * 5)
            b.lathe("leaf", q, [(.5, .08), (1.1, .8), (.8, 1.7), (0, 2.1)], 7)
    taken = [(pl.pt(s0, F + 3.7), 8.6), *((pl.pt(t0 + tw / 2, F + 1.2), 4.2) for t0 in (T, L - T - tw))]
    facade.clutter(b, body, roof, stairs=2, tanks=("lying", "lying", "box"), vents=22, acs=9, solar=2, taken=taken)


# --- Library ---------------------------------------------------------------------------------------
def library(b, p, door, around):
    """Reference building: cream walls, a wide pale concrete beam over a glass front, low steps with a handrail,
    a ramp on the right, a red-pink concrete screen on the left, diamond grilles on the ground-floor windows."""
    base, fh, wall = .55, 3.45, "plaster-wall"
    body = geom.offset(p, -.65)
    front, _ = geom.nearest_edge(p, door)
    floors, roof = [base + k * fh for k in range(3)], base + 3 * fh
    top = roof + .8
    for i, w in enumerate(edges(body)):
        open_side = free_wall(w, around) and w.L > 4
        at = spread(.9, w.L - .9, 3.0) if open_side else []
        if i != front:
            facade.window_wall(b, w, wall, 0, top, floors, at, 1.7, .95, 1.5, hood="slope", hood_out=.55, ac=.22,
                               grille=("diamond",), reveal=wall)
            for z in floors[1:]:
                b.box("concrete-trim", w, 0, w.L, 0, .1, z - .3, z - .02, "k")
            if w.L > 9 and open_side:
                facade.drains(b, w, [.45, w.L - .45] + ([(at[len(at) // 2] + at[len(at) // 2 - 1]) / 2] if len(at) > 3 else []), roof)
            b.box("concrete-dark", w, 0, w.L, 0, .06, 0, base - .1, "kb")
            continue
        # Entrance side: everything below the beam is a deep recess with a glass wall at the back.
        s0, r = w.L / 2, -3.9
        half = w.L / 2 - .75
        recess = dict(s0=s0 - half, s1=s0 + half, z0=0, z1=3.5, depth=-r, fill="glass-window", kind="plain")
        facade.window_wall(b, w, wall, 0, top, floors, at, 1.7, .95, 1.5, hood="slope", hood_out=.55, fronts=[recess],
                           skip=lambda s, k: k == 0)
        b.box("concrete-trim", w, 0, w.L, 0, .1, floors[2] - .3, floors[2] - .02, "k")
        b.box("concrete-beam", w, .3, w.L - .3, -.5, .62, 3.25, 4.75, "k")  # plain; the app writes the name
        b.box("concrete-trim", w, .22, w.L - .22, 0, .7, 4.75, 4.85, "k")
        P, x = w.p, [s0 - half, s0 + half]
        ramp0 = x[1] - 2.3  # the ramp takes the right end
        for k in range(4):
            b.box("paving-steps", w, x[0], ramp0, r, -.45 * k - .1, base * k / 4, base * (k + 1) / 4, "kblr")
            b.box("concrete-raw", w, x[0], ramp0, -.45 * k - .16, -.45 * k - .095, base * (k + 1) / 4, base * (k + 1) / 4 + .008, "kb")
        b.box("paving-steps", w, ramp0, x[1], r, -2.95, 0, base, "kbl")
        b.face("paving-steps", P(ramp0, -.02, .02), P(x[1], -.02, .02), P(x[1], -2.95, base), P(ramp0, -2.95, base))
        b.box("concrete-raw", w, ramp0 - .16, ramp0, r + .6, -.05, 0, base + .1, "kb")
        b.slope_rail(w, ramp0 - .08, -2.9, base + .1, -.1, base + .1, .85)
        b.slope_rail(w, x[1] - .12, -2.9, base, -.1, .02)
        b.slope_rail(w, s0 + 1.9, -1.45, base, -.1, .02)
        b.slope_rail(w, s0 - 1.9, -1.45, base, -.1, .02)
        # Slim pale frames, a transom, and a double door in the middle.
        for k in range(1, 15):
            s = x[0] + 2 * half * k / 15
            if abs(s - s0) > 1.05:
                b.box("metal-white", w, s - .035, s + .035, r, r + .09, base, 3.5, "ktb")
        for z in (base, 2.75):
            b.box("metal-white", w, x[0], x[1], r, r + .08, z, z + .07, "klr")
        for s in (-1.05, 0, 1.05):
            b.box("metal-white", w, s0 + s - .05, s0 + s + .05, r, r + .12, base, 2.75, "ktb")
        for s in (-.16, .16):
            b.box("metal-pipe", w, s0 + s - .018, s0 + s + .018, r + .1, r + .15, 1.35, 2.0)
        for s in (x[0] + 3.9, s0 - 2.9, s0 + 2.9, ramp0 + .1):  # square posts under the beam
            b.box("concrete-beam", w, s - .2, s + .2, -.62, -.22, 0, 3.5, "tb")
        # Red-pink concrete screen to the left of the door.
        a, d = x[0] + .55, -2.6
        for k in range(4):
            b.box("paint-screen", w, a + k * .92, a + k * .92 + .14, d, d + .3, base, 3.05, "b")
        for k, z in enumerate((base + .02, 1.35, 2.15, 2.95)):
            b.box("paint-screen", w, a - .12, a + 3.0, d + .02, d + .28, z, z + .13, "")
        for k, (m, z) in enumerate(((0, 1.35), (1, 2.15), (2, .57), (2, 2.15), (0, .57))):
            b.box("paint-screen", w, a + m * .92 + .3, a + m * .92 + .76, d + .06, d + .24, z + .28, z + .66, "")
        b.box("plaster-inside", w, x[0], x[1], r, 0, 3.44, 3.5, "tfklr")
        # Boards and a planter by the door.
        b.box("paint-board", w, s0 + 3.4, s0 + 5.0, r + .1, r + .16, 1.35, 2.35, "k")
        b.box("wood-door", w, s0 + 3.34, s0 + 5.06, r + .09, r + .13, 1.29, 2.41, "k")
        for s in (.4, w.L - .4):
            b.downpipe(w, s, roof, 4.86)
    facade.flat_roof(b, wall, body, roof, top)
    facade.clutter(b, body, roof, stairs=1, tanks=("box", "lying"), vents=14, acs=7, near=lerp(p[0], p[1], .3))


def library_circulation(b, p, door, around):
    """Circulation building: two storeys, long bands of windows, a large plain flat roof with rows of vents."""
    base, fh, wall = .4, 3.5, "plaster-wall"
    body = geom.offset(p, -.6)
    front, _ = geom.nearest_edge(p, door)
    floors, roof = [base, base + fh], base + 2 * fh
    top = roof + .75
    for i, w in enumerate(edges(body)):
        s0, ops, m = along(w, door), [], .9
        if free_wall(w, around) and w.L > 5:
            gap = [(s0 - 3.4, s0 + 3.4)] if i == front else []
            for k, z in enumerate(floors):
                for x0, x1 in cut(m, w.L - m, gap if k == 0 else [], 1.5):
                    n = max(1, round((x1 - x0) / 4.6))
                    for j in range(n):
                        a, c = x0 + (x1 - x0) * j / n + .16, x0 + (x1 - x0) * (j + 1) / n - .16
                        ops.append(dict(s0=a, s1=c, z0=z + 1.0, z1=z + 2.5, depth=.28, ajar=b.rng.random() < .35, grille="diamond" if k == 0 else None))
                        if b.rng.random() < .3:
                            b.ac(w, a + b.rng.uniform(.7, c - a - .7), z + .22)
                    parts.shade(b, "concrete-trim", w, x0, x1, z + 2.72, .75, .13)
                    b.box("concrete-trim", w, x0, x1, 0, .1, z + .9, z + 1.0, "k")
            b.box("concrete-trim", w, 0, w.L, 0, .12, floors[1] - .35, floors[1] - .05, "k")
            facade.drains(b, w, [.45, w.L - .45] + ([w.L * .5 + 5.1] if w.L > 30 else []), roof, .16)
        if i == front:
            ops.append(dict(s0=s0 - 1.6, s1=s0 + 1.6, z0=base, z1=base + 2.7, kind="door", fill="glass-window", cols=3, depth=.5))
            for x in (-2.6, 2.6):
                ops.append(dict(s0=s0 + x - .6, s1=s0 + x + .6, z0=base + .5, z1=base + 2.7, depth=.3))
        b.wall(wall, w, 0, top, ops)
        b.box("concrete-dark", w, 0, w.L, 0, .05, 0, base - .06, "kb")
        if i == front:
            parts.canopy(b, "concrete-trim", w, s0 - 3.3, s0 + 3.3, .9, base + 2.85, .3)
            for k in range(2):
                b.box("paving-steps", w, s0 - 2.6, s0 + 2.6, 0, .58 - .28 * k, base * k / 2, base * (k + 1) / 2, "kb")
    facade.flat_roof(b, wall, body, roof, top)
    # Rows of small vents.
    sp = parts.RoofSpace(body, b.rng)
    parts.stair_head(b, sp, roof, wall, "concrete-trim", near=p[7])
    c = sp.take(1.35, .8, near=p[8])
    if c:
        b.lying_tank(c, sp.u, roof)
    u, v = sp.u, (-sp.u[1], sp.u[0])
    m = (sum(q[0] for q in body) / len(body), sum(q[1] for q in body) / len(body))
    for i in range(-6, 7):
        for j in (-6.5, -1.5, 3.5, 8.5):
            q = (m[0] + u[0] * i * 3.4 + v[0] * j, m[1] + u[1] * i * 3.4 + v[1] * j)
            if geom.inside(body, q) and geom.edge_dist(body, q) > 1 and all(math.dist(q, k) > r + .4 for k, r in sp.used):
                b.vent(q, u, roof, .42)


# --- Auditorium ------------------------------------------------------------------------------------
def auditorium(b, p, door, around):
    """Fan plan with a pointed front. A plain beige many-sided mass leans out over a sloping grey-mauve soffit;
    the glazed ground floor stands back behind tall round columns."""
    n = len(p)
    f = max((1, 3), key=lambda i: math.dist(p[i], p[(i + 1) % n]))  # wide end of the fan
    a, c, d, e = p[(f + 1) % n], p[(f + 2) % n], p[(f + 3) % n], p[f]  # side a-c, narrow end c-d, side d-e, front e-a
    pf = Plan(e, a)
    fan = [lerp(a, c, .14), lerp(a, c, .93), lerp(c, d, .17), lerp(c, d, .83), lerp(d, e, .07), lerp(d, e, .86),
           pf.pt(pf.L * .2, 1.7), pf.pt(pf.L * .5, .1), pf.pt(pf.L * .8, 1.7)]
    low, knee, top, base = 3.9, 5.1, 10.6, .36
    root, lo, hi = geom.offset(fan, -2.5), geom.offset(fan, -.45), geom.offset(fan, .7)
    b.prism("paving-steps", geom.offset(fan, -.1), 0, base / 2)
    b.prism("paving-steps", geom.offset(fan, -.45), base / 2, base)
    m = len(fan)
    for i in range(m):
        j = (i + 1) % m
        b.face("concrete-soffit", (*root[i], low), (*root[j], low), (*lo[j], knee), (*lo[i], knee))
        b.face("plaster-wall", (*lo[i], knee), (*lo[j], knee), (*hi[j], top), (*hi[i], top))
        # A few wide cast joints; the mass is otherwise plain.
        w, k = Wall(lo[i], lo[j]), max(1, round(math.dist(lo[i], lo[j]) / 4.2))
        for x in range(1, k):
            q0, q1 = lerp(lo[i], lo[j], x / k), lerp(hi[i], hi[j], x / k)
            o = (w.n[0] * .012, w.n[1] * .012)
            du = (w.u[0] * .02, w.u[1] * .02)
            b.face("concrete-trim", (q0[0] - du[0] + o[0], q0[1] - du[1] + o[1], knee + .1), (q0[0] + du[0] + o[0], q0[1] + du[1] + o[1], knee + .1),
                   (q1[0] + du[0] + o[0], q1[1] + du[1] + o[1], top), (q1[0] - du[0] + o[0], q1[1] - du[1] + o[1], top))
    b.ring("concrete-trim", lo, -.02, .07, knee - .1, knee + .08, "k")
    for w in edges(hi):
        b.wall("plaster-wall", w, top, top + .6)
    facade.flat_roof(b, "plaster-wall", hi, top, top + .6, out=.1)
    b.prism("plaster-wall", geom.offset(fan, -4.2), top, top + .8, "roof-flat")
    b.ring("concrete-trim", geom.offset(fan, -4.2), -.1, .15, top + .8, top + .92, "")
    # Ground floor.
    ground = geom.offset(fan, -3.0)
    entry = min(range(m), key=lambda k: geom.seg_dist(door, ground[k], ground[(k + 1) % m])[0])

    def glazing(x0, x1):
        k = max(1, round((x1 - x0) / 3.45))
        return [dict(s0=x0 + (x1 - x0) * j / k + .12, s1=x0 + (x1 - x0) * (j + 1) / k - .12, z0=base + .3, z1=3.5,
                     fill="glass-window", reveal="concrete-dark", depth=.12, frame="metal-dark") for j in range(k)]

    for i, w in enumerate(edges(ground)):
        glazed, ops = i != 2 and w.L > 1.2, []
        if i == entry:
            s0 = max(2.4, min(w.L - 2.4, along(w, door)))
            for x in cut(.25, w.L - .25, [(s0 - 2.1, s0 + 2.1)], 1.0):
                ops += glazing(*x)
            ops.append(dict(s0=s0 - 1.8, s1=s0 + 1.8, z0=base, z1=3.2, cols=4, fill="wood-door", kind="door", reveal="concrete-dark", depth=.3))
        elif glazed:
            ops = glazing(.2, w.L - .2)
        else:
            ops = [dict(s0=w.L / 2 - .9, s1=w.L / 2 + .9, z0=base, z1=2.6, kind="door", fill="metal-dark", cols=2, reveal="plaster-inside")] if w.L > 3 else []
        b.wall("plaster-inside", w, 0, low + .5, ops)
        if not glazed and w.L > 5:
            b.ac(w, 1.1, 2.7)
            b.ac(w, w.L - 1.1, 2.7)
    # Tall round columns, wide apart, two of them beside the pointed front.
    for i, w in enumerate(edges(geom.offset(fan, -1.15))):
        k = max(1, round(w.L / 5.2))
        for j in range(k):
            s = w.L * j / k
            if math.dist(w.xy(s), door) < 2.6:
                s += 2.2 if along(w, door) < s else -2.2
            b.cylinder("plaster-round", w.xy(s), .33, base, knee - .3, 16, top=False)
            b.cylinder("concrete-dark", w.xy(s), .37, base, base + .18, 16)
    facade.clutter(b, geom.offset(fan, -1.0), top, stairs=0, tanks=("lying",), vents=6, acs=4,
                   taken=[((sum(q[0] for q in fan) / m, sum(q[1] for q in fan) / m), 6)])


# --- Mosque ----------------------------------------------------------------------------------------
def minaret(b, c, z0, top, turn):
    """Slim white shaft in steps, with two small galleries and a pointed cap."""
    m, h = "plaster-white", top - z0
    b.lathe(m, c, [(.82, 0), (.82, z0 + .5), (.62, z0 + .8), (.6, z0 + h * .42)], 8, turn)
    for z, r in ((z0 + h * .42, .6), (z0 + h * .68, .48)):
        b.lathe(m, c, [(r, z), (r + .32, z + .28), (r + .32, z + .72), (r + .26, z + .72), (r + .26, z + .34), (0, z + .34)], 8, turn)
    b.lathe(m, c, [(.48, z0 + h * .42 + .34), (.46, z0 + h * .68)], 8, turn)
    b.lathe(m, c, [(.36, z0 + h * .68 + .34), (.34, z0 + h * .82), (.5, z0 + h * .84), (.5, z0 + h * .86), (.3, z0 + h * .88),
                   (.05, top - .5), (0, top - .5)], 8, turn)
    b.lathe("metal-frame", c, [(.03, top - .6), (.11, top - .4), (.03, top - .25), (0, top + .3)], 6)


def pyramid(b, w, s, d, z, h=.62):
    """Blue glass skylight on a curb."""
    r = .8
    b.box("plaster-white", w, s - r - .1, s + r + .1, d - r - .1, d + r + .1, z, z + .25, "b")
    q = [w.p(s - r, d + r, z + .25), w.p(s + r, d + r, z + .25), w.p(s + r, d - r, z + .25), w.p(s - r, d - r, z + .25)]
    tip = w.p(s, d, z + .25 + h)
    for k in range(4):
        b.face("glass-sky", q[k], q[(k + 1) % 4], tip)
        b.beam("metal-white", q[k], tip, .025)


def mosque(b, p, door, around):
    """Jama Masjid Bait al Ma'moor: flat square hall with one ribbed white dome and four slim minarets, a wide low
    cream arcade with pointed arches, a separate square ribbed tower, and a link roof with two rows of blue skylights."""
    i, s0 = geom.nearest_edge(p, door)
    pl = Plan(p[i], p[(i + 1) % len(p)])
    f, L, base, H = pl.w, pl.L, .45, 9.0
    y0, y1, low = 2.3, 5.4, 4.7  # arcade front, hall front, arcade height
    hall = pl.rect(.95, 23.6, y1, 22.7)
    turn = math.atan2(f.u[1], f.u[0]) + math.pi / 8
    # Hall: tall pointed windows between flat pilasters and a row of small openings above.
    for k, w in enumerate(edges(hall)):
        n = 7 if k in (0, 2) else 5
        bay, ops = (w.L - 2) / n, []
        for j in range(n):
            s = 1 + (j + .5) * bay
            if k == 0:
                door_here = j % 2 == 1
                ops.append(dict(s0=s - (.95 if door_here else .75), s1=s + (.95 if door_here else .75), z0=base if door_here else 1.3, z1=3.7,
                                arch=1.15 if door_here else .95, fill="wood-door" if door_here else "glass-window", depth=.35, cols=2, reveal="plaster-white"))
            else:
                ops.append(dict(s0=s - .8, s1=s + .8, z0=1.3, z1=5.3, arch=1.15, depth=.35, cols=2, rows=4, reveal="plaster-white"))
                b.sill(w, s - .8, s + .8, 1.3)
            ops.append(dict(s0=s - .42, s1=s + .42, z0=6.3, z1=7.6, arch=.6, depth=.28, reveal="plaster-white"))
        b.wall("plaster-white", w, 0, H, ops)
        for j in range(n + 1):
            s = 1 + j * bay
            b.box("plaster-white", w, s - .2, s + .2, 0, .14, base, 8.0, "kb")
        b.box("concrete-trim", w, 0, w.L, 0, .2, 8.0, 8.2, "k")
        b.box("concrete-trim", w, 0, w.L, 0, .12, 0, base, "kb")
        if k == 2:
            facade.drains(b, w, [1.9], H - .7)
            b.ac(w, 3.0, 5.6)
    facade.flat_roof(b, "plaster-white", hall, H - .7, H)
    for q in ((1.05, y1 + .1), (23.5, y1 + .1), (23.5, 22.6), (1.05, 22.6)):
        minaret(b, pl.pt(*q), H, 24.0, turn)
    # Dome: a low drum with small openings, then a ribbed white shell and a finial.
    m, r, n = pl.pt(10.9, 13.4), 6.3, 20
    ring = [(m[0] + r * math.cos(2 * math.pi * k / n), m[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    b.prism("plaster-white", geom.offset(ring, .45), H - .7, H + .35)
    for w in edges(ring):
        h = w.L / 2
        b.wall("plaster-white", w, H + .35, H + 2.0, [dict(s0=h - .36, s1=h + .36, z0=H + .6, z1=H + 1.7, arch=.45, depth=.25, reveal="plaster-white")])
    b.ring("concrete-trim", ring, -.3, .22, H + 2.0, H + 2.22, "")
    z, R = H + 2.2, 6.25
    shell = [(R * k, z + h) for k, h in ((.985, 0), (1.01, .7), (1.0, 1.6), (.96, 2.6), (.885, 3.6), (.775, 4.55), (.63, 5.4), (.46, 6.05),
                                         (.29, 6.5), (.14, 6.8), (.04, 7.05), (0, 7.1))]
    b.lathe("plaster-dome", m, shell, 40)
    for k in range(20):  # ribs
        a = 2 * math.pi * k / 20
        ca, sa = math.cos(a), math.sin(a)
        for (r0, h0), (r1, h1) in zip(shell[:9], shell[1:10]):
            t0, t1 = .1 * min(1, r0 / 3), .1 * min(1, r1 / 3)

            def pt(rr, h, side, out):
                return (m[0] + ca * (rr + out) - sa * side, m[1] + sa * (rr + out) + ca * side, h + out * .5)
            b.face("plaster-white", pt(r0, h0, -t0, .09), pt(r0, h0, t0, .09), pt(r1, h1, t1, .09), pt(r1, h1, -t1, .09))
            b.face("plaster-white", pt(r0, h0, t0, .09), pt(r0, h0, t0, -.05), pt(r1, h1, t1, -.05), pt(r1, h1, t1, .09))
            b.face("plaster-white", pt(r0, h0, -t0, -.05), pt(r0, h0, -t0, .09), pt(r1, h1, -t1, .09), pt(r1, h1, -t1, -.05))
    b.lathe("metal-frame", m, [(.16, z + 7.0), (.12, z + 7.5), (.34, z + 7.8), (.1, z + 8.1), (.22, z + 8.35), (.05, z + 8.6), (0, z + 9.6)], 10)
    # Wide low arcade along the road: cream walls, pointed arches, dark depth behind them.
    front = Plan(pl.pt(.35, y0), pl.pt(L - .35, y0)).w
    bays = 9
    bw = (front.L - 1.2) / bays
    for k in range(bays):
        x0 = .6 + k * bw
        b.arch_panel("plaster-cream", front, x0, x0 + bw, 0, low, x0 + .42, x0 + bw - .42, 1.95, 1.85, -.45, 0, 7, back=True, sill=False)
        for x in (x0, x0 + bw):
            b.box("concrete-trim", front, x - .3, x + .3, 0, .08, 0, .35, "kb")
    for x0, x1 in ((0, .6), (front.L - .6, front.L)):
        b.box("plaster-cream", front, x0, x1, y0 - y1, 0, 0, low, "tb")
    b.box("roof-flat", front, 0, front.L, y0 - y1, -.2, low - .55, low - .5, "fklr")
    b.box("plaster-cream", front, .6, front.L - .6, y0 - y1, -.45, low - .75, low - .5, "tklr")
    b.box("plaster-cream", front, 0, front.L, -.2, -.199, low - .5, low, "ftblr")
    b.box("concrete-trim", front, -.05, front.L + .05, -.26, .1, low, low + .14, "")
    b.box("paving-steps", front, .6, front.L - .6, y0 - y1, -.5, 0, base, "kb")
    b.box("paving-steps", front, .6, front.L - .6, -.5, -.05, 0, base / 2, "kb")
    # Dark steel pergola in front of the arcade.
    q = Plan(pl.pt(3, .25), pl.pt(L - 3, .25)).w
    for k in range(8):
        s = q.L * k / 7
        b.box("metal-dark", q, s - .05, s + .05, -.15, -.05, 0, 3.1, "tb")
        b.box("metal-dark", q, s - .04, s + .04, -2.05, .3, 3.1, 3.24, "k")
    for d in (-.1, -1.0, -1.85):
        b.box("metal-dark", q, -.3, q.L + .3, d - .03, d + .03, 3.24, 3.34, "")
    for k in range(int(q.L / .55)):
        b.box("metal-dark", q, k * .55, k * .55 + .05, -2.0, .3, 3.34, 3.39, "kb")
    # Road side wing with the link roof and its skylights.
    wing = pl.rect(23.6, 31.2, y1, 22.2)
    for k, w in enumerate(edges(wing)):
        if k == 3:
            continue
        at = spread(.7, w.L - .7, 2.6)
        b.wall("plaster-cream", w, 0, low, [dict(s0=s - .65, s1=s + .65, z0=1.2, z1=3.3, arch=.9, depth=.3, cols=2, reveal="plaster-cream") for s in at])
        b.box("concrete-trim", w, 0, w.L, 0, .1, 0, base, "kb")
        for s in at:
            b.sill(w, s - .65, s + .65, 1.2)
    facade.flat_roof(b, "plaster-cream", wing, low - .5, low)
    for k in range(5):
        for s in (25.8, 28.9):
            pyramid(b, f, s, -(y1 + 2.1 + k * 3.1), low - .5)
    # Separate square tower with vertical ribs and a flat cap.
    tower, th = pl.rect(32.2, 35.5, 6.2, 9.5), 17.5
    for k, w in enumerate(edges(tower)):
        ops = [dict(s0=w.L / 2 - .28, s1=w.L / 2 + .28, z0=z, z1=z + 1.5, depth=.3, fill="glass-window", cols=1, reveal="plaster-cream") for z in (5.2, 8.6, 12.0)]
        if k == 1:
            ops.append(dict(s0=w.L / 2 - .5, s1=w.L / 2 + .5, z0=.15, z1=2.35, kind="door", fill="wood-door", cols=1, reveal="plaster-cream"))
        ops += [dict(s0=w.L / 2 - 1.05 + .75 * j, s1=w.L / 2 - .45 + .75 * j, z0=th - 2.6, z1=th - .9, kind="plain", fill="metal-dark", depth=.4, reveal="plaster-cream") for j in range(3)]
        b.wall("plaster-cream", w, 0, th, ops)
        for j in range(6):
            s = .18 + (w.L - .36) * j / 5
            lowest = 2.6 if k == 1 and 1 < j < 4 else 0
            if abs(s - w.L / 2) > .32:
                b.box("plaster-cream", w, s - .1, s + .1, 0, .16, lowest, th - 3.0, "kb")
        b.box("concrete-trim", w, -.05, w.L + .05, 0, .12, th - 3.0, th - 2.8, "k")
    b.prism("concrete-trim", geom.offset(tower, .55), th, th + .3, bottom=True)
    b.prism("plaster-cream", geom.offset(tower, -.6), th + .3, th + .75)
    # Small two-part flat block at the back.
    for x0, x1, y, h in ((11.8, 19.6, 36.4, 4.3), (19.6, 27.6, 34.6, 3.6)):
        q = pl.rect(x0, x1, 22.7, y)
        for k, w in enumerate(edges(q)):
            if k == 0:
                continue
            at = spread(.7, w.L - .7, 3.0)
            doors = [dict(s0=w.L / 2 - .55, s1=w.L / 2 + .55, z0=.15, z1=2.35, kind="door", fill="wood-door", cols=1)] if k == 2 else []
            facade.window_wall(b, w, "plaster-white", 0, h, [.15], at, 1.2, 1.0, 1.2, doors=doors, hood="flat", hood_out=.45, ac=.3, ajar=.2,
                               skip=lambda s, _, w=w, k=k: k == 2 and abs(s - w.L / 2) < 1.4)
        facade.flat_roof(b, "plaster-white", q, h - .4, h)
    b.lying_tank(pl.pt(15.5, 30), f.u, 3.9)
    for x, y in ((3, 20.5), (21, 20), (21, 8), (18.5, 21), (13, 26), (24.5, 25), (25, 31)):
        b.vent(pl.pt(x, y), f.u, H - .7 if y < 22.7 else (3.9 if x < 19.6 else 3.2))


MAKE = {"admin-block": admin_block, "library": library, "library-circulation": library_circulation,
        "auditorium": auditorium, "mosque": mosque}
EXTRA = {"library": {"paint-screen": "accent"}, "mosque": {"glass-sky": "accent"}, "auditorium": {"concrete-soffit": "trim"},
         "admin-block": {"paint-accent": "accent"}}


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    layout = campus.load()
    with open(os.path.join(campus.ROOT, "research", "looks.json"), encoding="utf-8") as f:
        seen = json.load(f)
    info = {x["id"]: x for x in layout["buildings"]}
    for bid in args[0].split(",") if args else MAKE:
        campus.reset()
        p = [tuple(map(float, q)) for q in info[bid]["footprint"]]
        assert geom.area(p) > 0
        look = seen[bid]
        colours = {"plaster-wall": look["wall"], "concrete-trim": look["trim"], "concrete-beam": look["trim"], "glass-window": look["window"],
                   **{name: look[key] for name, key in EXTRA.get(bid, {}).items()}}
        if bid == "mosque":
            colours["plaster-white"] = look["wall"]
        b, e = Kit(bid, colours), info[bid]["entrances"][0]
        MAKE[bid](b, p, (e["x"], e["y"]), campus.Surroundings(layout, bid).near(p))
        assert b.tris <= 30000, f"{bid}: {b.tris} triangles"
        finish(b, p)


main()
