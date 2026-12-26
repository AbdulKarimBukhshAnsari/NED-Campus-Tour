"""More filmed buildings with a shape of their own, north and west of the plaza. Same rules as specials.py."""
import math

import facade
import geom
import parts
from block import PLINTH, shell, windows
from builder import Wall, edges
from facade import cut
from specials import Plan, edge_plan
from specs import spec


def glazed(b, w, s0, s1, z0, z1, cols, rows, mat="glass-green-tall", **k):
    return dict(s0=s0, s1=s1, z0=z0, z1=z1, cols=cols, rows=rows, fill=mat, **dict(depth=.25, reveal="concrete-trim", frame="metal-frame") | k)


def side_walls(b, w, s0, s1, out, z, wide=.5, mat="plaster-wall"):
    """Two low walls beside a flight of steps, with a tube rail on each."""
    for s in (s0 - wide, s1):
        b.box(mat, w, s, s + wide, 0, out, 0, z + .45, "kb")
        b.box("concrete-trim", w, s - .04, s + wide + .04, 0, out + .04, z + .45, z + .53, "k")
        b.rail(w.out(0), s + wide / 2, s + wide / 2 + .01, out - .15, z + .5, .5)
        b.slope_rail(w, s + wide / 2, .1, z + .5, out - .1, z + .5, .5)


def door_leaves(b, w, s0, s1, z0, z1, d, n):
    """Dark frames of glass doors standing in front of a glass wall."""
    for k in range(n + 1):
        s = s0 + (s1 - s0) * k / n
        b.box("metal-dark", w, s - .035, s + .035, d, d + .06, z0, z1, "ktb")
    b.box("metal-dark", w, s0, s1, d, d + .06, z1 - .05, z1 + .05, "k")
    for k in range(1, n, 2):
        s = s0 + (s1 - s0) * k / n
        for o in (-.12, .1):
            b.box("metal-pipe", w, s + o, s + o + .025, d + .06, d + .1, z0 + .9, z0 + 1.5, "k")


# --- Polymer: tall green glass between two lower curved wings ----------------------------------------------
def polymer(t):
    b = t.start(t.seen_colours())
    b.colours |= {"glass-green-tall": t.look["accent"]}
    i = t.front

    def front(t, w, _, doors):
        c, hb, ht, out, top = w.L / 2, min(4.1, w.L / 2 - .7), min(3.5, w.L / 2 - 1.2), .9, t.H + 2.9
        b.wall("plaster-wall", w, 0, t.H, [])
        P, glass = w.p, top - 1.0

        def half(z):
            return hb + (ht - hb) * z / top
        b.face("glass-green-tall", P(c - half(PLINTH), out, PLINTH), P(c + half(PLINTH), out, PLINTH), P(c + half(glass), out, glass), P(c - half(glass), out, glass))
        n, rows = 6, 9
        for k in range(n + 1):
            x = 2 * k / n - 1
            b.beam("metal-frame", P(c + x * half(PLINTH), out + .02, PLINTH), P(c + x * half(glass), out + .02, glass), .045, .05)
        for k in range(1, rows):
            z = PLINTH + (glass - PLINTH) * k / rows
            b.box("metal-frame", w, c - half(z), c + half(z), out, out + .05, z - .03, z + .03, "klr")
        b.face("plaster-white", P(c - half(glass), out + .04, glass), P(c + half(glass), out + .04, glass), P(c + ht, out + .04, top), P(c - ht, out + .04, top))
        for g, low in (((-1), 0), (1, 0)):  # tapered cheeks, running back over the roof
            q = [P(c + g * hb, out + .04, 0), P(c + g * hb, -.05, 0), P(c + g * half(t.H), -.05, t.H), P(c + g * half(t.roof), -3.4, t.roof), P(c + g * ht, -3.4, top), P(c + g * ht, out + .04, top)]
            b.face("plaster-wall", *(q if g > 0 else q[::-1]))
        b.face("plaster-wall", P(c + half(t.roof), -3.4, t.roof), P(c - half(t.roof), -3.4, t.roof), P(c - ht, -3.4, top), P(c + ht, -3.4, top))
        b.box("concrete-trim", w, c - ht - .12, c + ht + .12, -3.5, out + .2, top, top + .16, "")
        b.vent(w.xy(c, -1.2), w.u, top + .16, .5)
        b.cylinder("metal-white", w.xy(c, -1.2), .3, top + .7, top + .95, 10)
        door_leaves(b, w, c - 1.9, c + 1.9, PLINTH, 2.75, out + .03, 4)
        b.box("concrete-trim", w, c - 2.2, c + 2.2, out, out + .9, 2.95, 3.1, "k")
        b.box("tile-blue", w, c - 2.0, c + 2.0, out + .8, out + .92, 3.1, 3.6, "b")  # blue-green board; the app writes the name
        reach = t.limit_out(w, c, 4.3)
        for k in range(5):
            b.box("paving-steps", w, c - hb + .3, c + hb - .3, out, reach - .36 * k, PLINTH * k / 5, PLINTH * (k + 1) / 5, "kb")
        side_walls(b, w.out(out), c - hb + .3, c + hb - .3, reach - out - .2, PLINTH, .6)
        t.taken.append((w.xy(c, -1.6), 4.5))

    shell(t, spec(bay=3.2, ww=1.8, wh=1.6, hood="box", hood_out=.32, band=False, porch="slab", ac=.12, vents=16, tanks=("lying", "lying", "box"), stairs=2, roof_ac=6,
                  walls={i: front}, no_porch=(i,)))
    return "green glass front between lower wings"


# --- Chemical: block round a court that opens to the road --------------------------------------------------
def chemical(t):
    p = t.poly
    k = next(i for i in range(len(p)) if abs(math.dist(p[i], p[(i + 1) % len(p)]) - 13.4) < .3)
    pl = edge_plan(t, k)
    t.reshape(p[:k + 1] + pl.poly((0, 0), (0, 19), (pl.L, 19), (pl.L, 0))[1:3] + p[k + 1:])
    b = t.start(t.seen_colours())
    b.colours |= {"glass-green-tall": t.look["window"]}
    i = t.front

    def front(t, w, j, doors):
        c, half = max(9, min(w.L - 9, t.doors[i][0])), 4.6
        ops = [dict(s0=c - 1.5, s1=c + 1.5, z0=PLINTH, z1=3.1, kind="door", fill="glass-window", cols=4, depth=.3)]
        for z in t.floors[1:]:
            ops += [glazed(b, w, c + x - 1.25, c + x + 1.25, z + .75, z + 2.45, 3, 2) for x in (-2.9, 0, 2.9)]
        ops += [glazed(b, w, c + x - .8, c + x + .8, PLINTH + .8, 2.9, 2, 2) for x in (-3.3, 3.3)]
        t.cut = (c - half - .4, c + half + .4)
        at = [s for s in parts.bays(w, .8, .8, 3.7 * t.scale) if not t.cut[0] < s + 1.3 or not s - 1.3 < t.cut[1]]
        facade.window_wall(b, w, "plaster-wall", 0, t.H, t.floors, at, 2.1, .9, 1.6, ops, None, ac=.12, depth=.3)
        for s in at:
            for x in (s - 1.65, s + 1.35):
                b.box("concrete-trim", w, x, x + .3, 0, .5, 0, t.roof + .1, "kb")
            for z in t.floors:
                b.box("concrete-trim", w, s - 1.35, s + 1.35, 0, .4, z + 2.62, z + 2.74, "klr")
            if b.rng.random() < .3:
                b.ac(w, s, .4)
        o = .35  # the centre bay stands a little higher
        for x in (c - half, c + half - .4):
            b.box("concrete-trim", w, x, x + .4, 0, .55, 0, t.H + 1.2, "b")
        b.box("plaster-wall", w, c - half + .4, c + half - .4, -o, 0, t.H - .2, t.H + 1.1, "b")
        b.box("concrete-trim", w, c - half - .1, c + half + .1, -o - .1, .65, t.H + 1.1, t.H + 1.25, "")
        out = t.limit_out(w, c, 4.2)
        for x in (-3.9, -1.9, 1.9, 3.9):
            b.cylinder("plaster-round", w.xy(c + x, out - .6), .2, PLINTH if out > 2 else 0, 3.35, 14, top=False)
        b.box("concrete-beam", w, c - 4.4, c + 4.4, out - .8, out - .4, 3.35, 4.15, "")
        b.box("concrete-trim", w, c - 4.4, c + 4.4, 0, out - .8, 3.45, 3.65, "kf")
        parts.steps(b, "paving-steps", w, c - 4.2, c + 4.2, out - .3, PLINTH, 3)
        side_walls(b, w, c - 4.2, c + 4.2, out + .3, PLINTH, .35)
        t.taken.append((w.xy(c, -1), 5))

    shell(t, spec(bay=3.7, ww=2.1, sill=.9, wh=1.6, hood="flat", hood_out=.4, depth=.3, band=False, piers=(.3, .4), porch="slab", ac=.12, vents=34, roof_ac=4, stairs=2,
                  tanks=("lying", "lying"), walls={i: front}, no_porch=(i,)))
    b.polygon("lawn-garden", pl.rect(1.6, pl.L - 1.6, .6, 17.2), .07)  # the court
    b.polygon("paving-pavers", pl.rect(0, pl.L, 0, 19), .04)
    for y in (3, 8, 13):
        for x in (3.2, pl.L - 3.2):
            q = pl.pt(x + b.rng.uniform(-.4, .4), y + b.rng.uniform(-1, 1))
            b.cylinder("leaf-palm", q, .5, .07, .5, 7, r1=.75, top=False)
            b.cylinder("leaf-palm", q, .75, .5, 1.05, 7, r1=.25)
    return "block round a green court"


# --- Materials: piers with tall narrow openings on the road side ----------------------------------------------
def materials(t):
    b = t.start(t.seen_colours())
    i = t.front

    def front(t, w, j, doors):
        c, half = max(6, min(w.L - 6, t.doors[i][0])), 4.2
        ops = [dict(s0=c - 1.6, s1=c + 1.6, z0=PLINTH, z1=3.0, kind="plain", fill="metal-dark", depth=.35)]
        for k, z in enumerate(t.floors):
            for x in (-2.9, 0, 2.9):
                if k or x:
                    ops.append(glazed(b, w, c + x - 1.15, c + x + 1.15, z + .85, z + 2.5, 3, 2, "glass-window", frame="metal-white"))
        gap = 2.15 * t.scale
        at = [s for s in parts.bays(w, .9, .9, gap) if abs(s - c) > half + 1.1]
        ops += [dict(s0=s - .42, s1=s + .42, z0=1.1, z1=t.roof - .5, depth=.4, cols=1, rows=9, reveal="plaster-wall") for s in at]
        b.wall("plaster-wall", w, 0, t.H, ops)
        for s in [at[0] - gap / 2] + [s + gap / 2 for s in at]:
            if .2 < s < w.L - .2 and abs(s - c) > half + .1:
                b.box("concrete-trim", w, s - .16, s + .16, 0, .42, 0, t.roof + .15, "kb")
        for x in (c - half, c + half - .3):
            b.box("concrete-trim", w, x, x + .3, 0, .45, 0, t.H + .1, "kb")
        for z in t.floors[1:]:
            b.box("concrete-trim", w, c - half + .3, c + half - .3, 0, .2, z - .15, z + .1, "klr")
        for k in range(14):  # folding steel grille, one leaf pushed open
            s = c - 1.6 + 3.2 * k / 14 if k < 9 else c + 1.15 + .09 * (k - 9)
            b.box("metal-white", w, s - .015, s + .015, -.12, -.09, PLINTH, 3.0, "ktb")
        for z in (1.0, 1.9, 2.8):
            b.box("metal-white", w, c - 1.6, c + .4, -.12, -.1, z, z + .03, "klr")
        out = t.limit_out(w, c, 2.6)
        b.box("plaster-white", w, c - 3.1, c + 3.1, 0, out, 3.15, 3.7, "k")
        for x in (-2.8, 2.8):
            b.box("concrete-trim", w, c + x - .15, c + x + .15, out - .45, out - .15, 0, 3.15, "tb")
        parts.steps(b, "paving-steps", w, c - 2.6, c + 2.6, out - .5, PLINTH, 3)
        facade.drains(b, w, [.4, w.L - .4], t.roof)

    shell(t, spec(bay=3.8, ww=2.0, wh=1.5, hood="flat", band=True, porch="slab", gallery=1, vents=16, stairs=2, tanks=("lying", "lying", "box"), roof_ac=5, ac=.18,
                  walls={i: front}, no_porch=(i,)))
    return "piers with tall openings round a planted court"


# --- Metallurgy: folded corner entrance -----------------------------------------------------------------------
def metallurgy(t):
    b = t.start(t.seen_colours())
    b.colours |= {"glass-green-tall": "#2c4a40"}
    p, n = t.poly, len(t.poly)
    # The folded corner: an outward corner between two short edges.
    fold = [k for k in range(n) if geom.interior_angle(p, k) < 2 and max(math.dist(p[k - 1], p[k]), math.dist(p[k], p[(k + 1) % n])) < 5.5]
    v = fold[0] if fold else None

    def fins(t, w, j, doors):
        """Ground floor with wide windows in pale frames, upper floor with narrow windows between thin fins."""
        if w.L < 5 or t.blocked(w, 1, w.L - 1, 1.0):
            b.wall("plaster-wall", w, 0, t.H, doors)
            return
        z1 = t.floors[1] - .1
        at = parts.bays(w, .7, .7, 3.3 * t.scale)
        facade.window_wall(b, w, "plaster-wall", 0, z1, t.floors[:1], at, 2.3, .85, 1.6, doors, "box", hood_out=.12, ac=.15,
                           skip=lambda s, k: doors and t.cut[0] < s + 1.2 and s - 1.2 < t.cut[1])
        gap = 1.12 * t.scale
        up = parts.bays(w, .5, .5, gap)
        b.wall("plaster-wall", w, z1, t.H, [dict(s0=s - .32, s1=s + .32, z0=t.floors[1] + .7, z1=t.floors[1] + 2.5, cols=1, depth=.2) for s in up])
        for s in [up[0] - gap / 2] + [s + gap / 2 for s in up]:
            b.box("concrete-trim", w, s - .05, s + .05, 0, .38, t.floors[1] + .2, t.roof, "k")
        b.box("concrete-trim", w, 0, w.L, 0, .42, t.floors[1] + .05, t.floors[1] + .2, "k")
        b.box("concrete-trim", w, 0, w.L, 0, .42, t.roof, t.roof + .14, "k")
        facade.drains(b, w, [.3], t.floors[1])

    walls = {k: fins for k in range(n)}
    if v is not None:
        def corner(after):
            def fn(t, w, j, doors):
                f = (lambda a, c: (a, c)) if after else (lambda a, c: (w.L - c, w.L - a))
                g, d = f(.95, 2.5), f(2.75, 4.2)
                b.wall("plaster-wall", w, 0, t.H, [glazed(b, w, *g, PLINTH + .1, t.roof - .2, 2, 7),
                                                   dict(s0=d[0], s1=d[1], z0=PLINTH, z1=PLINTH + 2.6, kind="door", fill="glass-window", cols=2, depth=.3),
                                                   dict(s0=d[0], s1=d[1], z0=t.floors[1] + .8, z1=t.floors[1] + 2.4, depth=.2)])
                a, c = f(0, .8)
                b.box("concrete-trim", w, a, c, 0, .4, 0, t.H + .5, "kb")
                a, c = f(2.6, 4.3)
                b.box("concrete-trim", w, a, c, 0, 1.2, PLINTH + 2.75, PLINTH + 2.9, "k")
            return fn
        walls |= {(v - 1) % n: corner(False), v: corner(True)}
    shell(t, spec(bay=3.3, ww=1.9, porch="slab", band=False, vents=22, stairs=3, tanks=("lying", "lying", "box"), roof_ac=5, walls=walls))
    if v is not None:
        a, w = Wall(p[v - 1], p[v]), Wall(p[v], p[(v + 1) % n])

        def off(d, e=None):
            e = d if e is None else e
            return (p[v][0] + a.n[0] * d + w.n[0] * e, p[v][1] + a.n[1] * d + w.n[1] * e)
        b.prism("concrete-trim", [p[v], off(.4, 0), off(.4), off(0, .4)], 0, t.H + .5)
        b.prism("concrete-trim", geom.offset([off(-.75), off(.35, -.75), off(.35), off(-.75, .35)], .06), t.H + .5, t.H + .62)
        for k in range(3):
            o = 2.5 - .38 * k
            q = [a.xy(.15), a.xy(.15, o), off(o), w.xy(w.L - .15, o), w.xy(w.L - .15), p[v]]
            b.prism("tile-red", geom.offset(q, .02), PLINTH * k / 3 + .07, PLINTH * (k + 1) / 3 - .004)
            b.prism("paving-steps", q, 0, PLINTH * (k + 1) / 3)
        q = [off(.5), off(1.6, .5), off(1.6), off(.5, 1.6)]  # stone planter in front of the pier
        b.prism("concrete-raw", q, 0, PLINTH + .55, "roof-soil")
        b.cylinder("leaf-palm", off(1.05), .3, PLINTH + .5, PLINTH + .9, 8, r1=.55, top=False)
        b.cylinder("leaf-palm", off(1.05), .55, PLINTH + .9, PLINTH + 1.4, 8, r1=.15)
        b.slope_rail(a, 1.9, .9, PLINTH, 2.5, .05)
        b.slope_rail(w, w.L - 1.9, .9, PLINTH, 2.5, .05)
    return "beige block with fins" + (" and a folded corner entrance" if v is not None else "")


# --- Building 2: Food Engineering ---------------------------------------------------------------------------------
def food_engineering(t):
    b = t.start(t.seen_colours())
    i = t.front

    def front(t, w, j, doors):
        c, half = max(5, min(w.L - 5, t.doors[i][0])), 2.3
        ops = [dict(s0=c - half, s1=c + half, z0=3.6, z1=t.roof - .1, kind="plain", depth=1.3, fill="glass-window", reveal="concrete-trim"),
               dict(s0=c - 1.5, s1=c + 1.5, z0=PLINTH, z1=2.95, kind="door", fill="glass-window", cols=4, depth=.5)]
        at = [s for s in parts.bays(w, 1.9, 1.9, 2.7 * t.scale) if abs(s - c) > half + 1.1]
        facade.window_wall(b, w, "plaster-wall", 0, t.H, t.floors, at, 1.35, .95, 1.35, ops, None, ac=.08)
        for k in range(1, 4):  # mullions of the deep glazed bay
            s = c - half + 2 * half * k / 4
            b.box("metal-dark", w, s - .03, s + .03, -1.3, -1.24, 3.6, t.roof - .1, "ktb")
        for z in t.floors[1:]:
            b.box("concrete-trim", w, c - half - .1, c + half + .1, -1.3, .75, z - .16, z, "k")
            b.rail(w, c - half - .05, c + half + .05, .68, z, 1.0, "metal-dark", bars=4)
        b.box("paint-door-green", w, c - half, c + half, 0, .12, 3.0, 3.5, "k")  # green board; the app writes the name
        parts.steps(b, "paving-steps", w, c - 2.4, c + 2.4, 1.6, PLINTH, 3)
        for s in (0, w.L - 1.5):
            b.box("concrete-trim", w, s, s + 1.5, 0, .14, 0, t.H - .14, "kb")
        for z in t.floors[1:]:  # joints of the wall panels
            for x0, x1 in ((1.5, c - half - .1), (c + half + .1, w.L - 1.5)):
                b.box("concrete-joint", w, x0, x1, 0, .008, z - .03, z, "klr")

    shell(t, spec(bay=2.9, ww=1.35, wh=1.35, hood=None, band="roof", porch="slab", ac=.08, vents=14, roof_ac=8, stairs=2, tanks=("lying", "lying"),
                  walls={i: front}, no_porch=(i,)))
    return "cream panels, grey bands and a glazed stair bay"


# --- Bus shed ---------------------------------------------------------------------------------------------------------
def bus_shed(t):
    """Long open shed: steel posts, light trusses and a low pitched roof of pale sheets in narrow bays."""
    b = t.start(t.seen_colours())
    b.colours |= {"roof-new": t.look["wall"], "roof-new-rib": t.look["trim"]}
    i = max(range(4), key=lambda k: math.dist(t.poly[k], t.poly[(k + 1) % 4]))
    pl = edge_plan(t, i)
    w, L, D = pl.w, pl.L, math.dist(t.poly[(i + 1) % 4], t.poly[(i + 2) % 4])
    P, eave, ridge, n = w.p, 4.3, 5.5, 12
    b.box("paving-steps", w, 0, L, -D, 0, 0, .06, "b")
    for a, c in ((.35, -D / 2), (-D - .35, -D / 2)):
        za, m = eave - .06, a > c
        q = [P(-.3, a, za), P(L + .3, a, za), P(L + .3, c, ridge), P(-.3, c, ridge)]
        b.face("roof-new", *(q if m else q[::-1]))
        q = [(x, y, z - .05) for x, y, z in q]
        b.face("roof-new", *(q[::-1] if m else q))
        for k in range(n * 3 + 1):
            s = -.28 + (L + .56) * k / (n * 3)
            wide = k % 3 == 0
            b.beam("roof-new-rib", P(s, a, za + .03), P(s, c, ridge + .03), .06 if wide else .025, .05 if wide else .025)
    b.box("roof-new-rib", w, -.35, L + .35, -D / 2 - .25, -D / 2 + .25, ridge - .02, ridge + .07, "b")
    for k in range(n + 1):
        s = .15 + (L - .3) * k / n
        for d in (-.25, .25 - D):
            b.box("metal-pipe", w, s - .08, s + .08, d - .08, d + .08, .06, eave, "tb")
            b.box("concrete-raw", w, s - .22, s + .22, d - .22, d + .22, 0, .4, "b")
            c = -D / 2
            b.beam("metal-pipe", P(s, d, eave - .15), P(s, c, ridge - .12), .04, .06)
            for x in (.33, .66):
                e = d + (c - d) * x
                b.beam("metal-pipe", P(s, e, eave - .2), P(s, e, eave - .15 + (ridge - eave) * x), .025)
        b.beam("metal-pipe", P(s, -.25, eave - .2), P(s, .25 - D, eave - .2), .035, .05)
    for d in (-.25, .25 - D):
        b.box("metal-pipe", w, 0, L, d - .05, d + .05, eave - .12, eave, "")
    return "open shed with a pale sheet roof"


# --- Students cafeteria --------------------------------------------------------------------------------------------------
def students_cafeteria(t):
    """White tower part with a dark grey fascia and slanted yellow and pale panels, a low cream wing and a terrace."""
    i, both = t.front, t.levels
    t.levels = 1
    b = t.start(t.seen_colours(), 4.7)
    b.colours |= {"plaster-white": "#ecebe4", "paint-yellow": t.look["accent"], "concrete-panel": "#5b5c5d"}
    w, n = edges(t.poly)[i], len(t.poly)
    D, top = min(math.dist(t.poly[i - 1], t.poly[i]), math.dist(t.poly[(i + 1) % n], t.poly[(i + 2) % n])), 8.3

    def front(t, w, j, doors):
        c, P = w.L / 2, w.p
        b.wall("plaster-white", w, 0, top, [dict(s0=c - 1.0, s1=c + 1.0, z0=PLINTH, z1=3.0, kind="door", fill="glass-window", cols=2, depth=.35, frame="metal-dark")])
        for x0, x1, lean, z1, m, d in ((-2.5, -1.25, -.7, 6.2, "paint-yellow", .3), (1.25, 2.2, .8, 6.6, "paint-yellow", .3), (2.4, 3.1, .5, 5.4, "plaster-cream", .18), (-3.3, -2.7, -.3, 5.0, "plaster-cream", .18)):
            q = [(c + x0, 0), (c + x1, 0), (c + x1 + lean, z1), (c + x0 + lean, z1)]
            b.face(m, *(P(s, d, z) for s, z in q))
            for (s0, z0), (s1, z2) in zip(q, q[1:] + q[:1]):
                b.face(m, P(s0, 0, z0), P(s1, 0, z2), P(s1, d, z2), P(s0, d, z0))
        b.box("paint-blue", w, c - 1.15, c + 1.15, 0, .22, 3.25, 4.0, "k")
        parts.steps(b, "paving-steps", w, c - 1.7, c + 1.7, t.limit_out(w, c, 1.3), PLINTH)

    shell(t, spec(bay=3.4, ww=2.3, sill=.8, wh=1.8, hood=None, band="roof", porch="slab", stairs=0, vents=6, roof_ac=4, ac=.15, tanks=("lying",), walls={i: front}, no_porch=(i,)))
    q = Plan(w.a, w.b).rect(0, w.L, 0, D)
    for k, f in enumerate(edges(q)):
        if k:
            b.wall("plaster-white", f, t.roof if k == 2 else t.H - .8, top)
        b.box("concrete-panel", f, 0, f.L, 0, .12, top - 1.25, top - .05, "k")
    facade.flat_roof(b, "plaster-white", q, top - .5, top)
    # Terrace on the long open side: brick paving, white tables with curved benches, planters, a low stone wall.
    p = t.poly
    f = max((k for k in edges(p) if not t.blocked(k, 1, k.L - 1, 6) and k.n[1] < 0 and k.L < 20), key=lambda k: k.L, default=None)
    if f:
        b.box("brick-wall", f, .5, f.L, .05, 5.6, 0, .07, "kb")
        b.box("concrete-raw", f, .5, f.L, 5.6, 5.9, 0, .55, "b")
        for k in range(3):
            c = f.xy(2.6 + (f.L - 4.6) * k / 2, 2.9)
            b.cylinder("tile-white", c, .14, .07, .72, 8, top=False)
            b.cylinder("tile-white", c, .62, .72, .8, 14, bottom=True)
            for g in (0, math.pi):
                arc = [(math.cos(g - .8 + 1.6 * m / 5), math.sin(g - .8 + 1.6 * m / 5)) for m in range(6)]
                ring = [(c[0] + 1.35 * x, c[1] + 1.35 * y) for x, y in arc] + [(c[0] + 1.0 * x, c[1] + 1.0 * y) for x, y in arc[::-1]]
                b.prism("tile-white", ring, .07, .5)
        for k in range(5):
            c = f.xy(1.4 + (f.L - 2.4) * k / 4, 5.2)
            b.cylinder("paint-pot", c, .2, .07, .5, 8, r1=.28)
            b.cylinder("leaf-palm", c, .25, .5, .85, 7, r1=.1)
    t.levels = both
    return "white tower part, low cream wing and terrace"


# --- Building 7: bare frame ------------------------------------------------------------------------------------------------
def bare_frame(t):
    """Concrete frame under construction: slab on columns, bars for the next floor, a rounded end, sheet fence and rubble."""
    b = t.start(t.seen_colours())
    m = "concrete-raw"
    pl = edge_plan(t, max(range(4), key=lambda k: math.dist(t.poly[k], t.poly[(k + 1) % 4])))
    D = min(math.dist(t.poly[k], t.poly[(k + 1) % 4]) for k in range(4)) - 1.6
    w, L, r, z = pl.w, pl.L, D / 2, 3.7
    y0 = .8
    cap = [(L - .6 - r + r * math.sin(math.pi * k / 12), y0 + r - r * math.cos(math.pi * k / 12)) for k in range(13)]
    slab = pl.poly((.6, y0), *cap, (.6, y0 + D))
    b.prism(m, geom.offset(slab, -.1), 0, .3)
    b.prism(m, slab, z - .22, z, bottom=True)
    n = 8
    xs = [1.1 + (L - r - 1.9) * k / n for k in range(n + 1)]
    for s in xs:
        for y in (y0 + .45, y0 + D / 2, y0 + D - .45):
            b.box(m, w, s - .2, s + .2, -y - .2, -y + .2, .3, z - .2, "tb")
            b.box(m, w, s - .2, s + .2, -y - .2, -y + .2, z, z + b.rng.choice((.35, .35, 1.6, 2.6)), "b")
            for i in (-.13, .13):
                for j in (-.13, .13):
                    b.box("metal-dark", w, s + i - .012, s + i + .012, -y + j - .012, -y + j + .012, z, z + 3.1, "b")
        b.box(m, w, s - .15, s + .15, -y0 - D + .3, -y0 - .3, z - .6, z - .22, "t")
    for y in (y0 + .45, y0 + D / 2, y0 + D - .45):
        b.box(m, w, .7, L - r - .6, -y - .15, -y + .15, z - .6, z - .22, "t")
    for s, y in cap[2:11:2]:
        c = (L - .6 - r, y0 + r)
        q = pl.pt(c[0] + (s - c[0]) * .93, c[1] + (y - c[1]) * .93)
        b.cylinder(m, q, .24, .3, z - .22, 12, top=False)
        b.cylinder(m, q, .24, z, z + .5, 12)
    for k in range(18):  # steel props still under the slab
        q = pl.pt(b.rng.uniform(xs[4] + .6, xs[7]), b.rng.uniform(y0 + 1, y0 + D - 1))
        b.cylinder("metal-pipe", q, .035, .3, z - .22, 5, top=False)
    for k in range(5):  # rubble and sand
        q = pl.pt(b.rng.uniform(3, L - 4), b.rng.choice((.75, y0 + D - .1)))
        b.cylinder("roof-soil" if k % 2 else "concrete-raw", q, b.rng.uniform(.5, .7), 0, b.rng.uniform(.3, .55), 7, r1=.12)
    k = round(L / 2.4)
    for j in range(k):  # sheet fence along the kerb, a little uneven
        s, h = L * j / k, 1.95 + b.rng.uniform(-.06, .08)
        d = b.rng.uniform(-.04, .04)
        b.box("roof-new", w, s + .02, s + L / k - .02, -.1 + d, -.07 + d, .04, h, "")
        b.box("metal-pipe", w, s - .03, s + .03, -.2, -.12, 0, 2.1, "b")
    return "concrete frame under construction"


# --- Small ones ---------------------------------------------------------------------------------------------------------------
def dean_pavilion(t):
    """Square cream pavilion under a thick pale slab that projects all round, with short stubs at the corners."""
    b = t.start(t.seen_colours(), 4.1)
    b.colours |= {"plaster-white": t.look["trim"]}
    t.poly = geom.offset(t.poly, -.75)
    t.reshape(t.poly)
    r = t.roof = 3.35
    for i, w in enumerate(edges(t.poly)):
        c = w.L / 2
        ops, at = [], [w.L * .24, w.L * .76]
        if i == t.front:
            ops = [dict(s0=c - .75, s1=c + .75, z0=.3, z1=2.55, kind="door", fill="wood-door", cols=2, depth=.2)]
            parts.steps(b, "paving-steps", w, c - 1.2, c + 1.2, 1.1, .3)
            b.box("paint-accent", w, c - .8, c + .8, 0, .05, 2.75, 3.1, "k")
        for s in at:
            ops.append(dict(s0=s - .55, s1=s + .55, z0=1.1, z1=2.35, depth=.18, grille="bars", cols=2))
            b.sill(w, s - .55, s + .55, 1.1)
            b.hood(w, s - .8, s + .8, 2.72, .7, .35, .05, "plaster-cream")
        b.wall("plaster-wall", w, 0, r, ops)
        b.box("concrete-dark", w, 0, w.L, 0, .045, 0, .28, "kb")
        if i == (t.front + 2) % 4:
            b.ac(w, c, .5)
        if i == (t.front + 1) % 4:
            b.downpipe(w, .3, r)
    wide = geom.offset(t.poly, .85)
    b.prism("plaster-white", wide, r, r + .42, "roof-flat", bottom=True)
    b.ring("plaster-white", wide, -.18, 0, r + .42, r + .6, "")
    u = edges(t.poly)[0].u
    for q in geom.offset(t.poly, .3):
        b.free_box("plaster-white", q, u, .28, .28, r + .42, r + 1.05)
    c = tuple(sum(q[k] for q in t.poly) / len(t.poly) for k in (0, 1))
    v = (-u[1], u[0])
    at = lambda x, y: (c[0] + u[0] * x + v[0] * y, c[1] + u[1] * x + v[1] * y)  # noqa: E731
    b.lying_tank(at(-1.4, 1.2), u, r + .42)
    if t.id[-1] in "135":  # solar water heater: a rack of dark tubes under its own small tank
        f = Wall(at(.4, -1.5), at(2.4, -1.5))
        for k in range(14):
            s = .06 + 1.88 * k / 13
            b.beam("glass-solar", f.p(s, .5, r + .6), f.p(s, -.6, r + 1.55), .035)
        b.lying_tank(at(1.4, -.75), u, r + 1.15, .22, .95, "metal-white", 8)
        for s in (.05, 1.95):
            b.box("metal-pipe", f, s - .02, s + .02, -.62, -.58, r + .42, r + 1.6, "b")
    b.vent(at(1.2, 1.6), u, r + .42, .4)
    return "small pavilion under a wide slab"


def common_room(t):
    """Low block with long panels of patterned blocks under a flat projecting roof."""
    b = t.start(t.seen_colours() if t.look else ("#cdbf9b", "#a79c86", "#a79c86", "#6b6552"), 4.2)
    t.reshape(geom.offset(t.poly, -.5))

    def jali(t, w, i, doors):
        ops, spans = list(doors), []
        for a, c in cut(.5, w.L - .5, [t.cut] if doors else [], 1.6):
            n = max(1, round((c - a) / 3.6))
            spans += [(a + (c - a) * k / n + .15, a + (c - a) * (k + 1) / n - .15) for k in range(n)]
        if t.blocked(w, .5, w.L - .5, 1):
            spans = []
        ops += [dict(s0=a, s1=c, z0=1.0, z1=2.95, kind="plain", depth=.25, fill="glass-window") for a, c in spans]
        b.wall("plaster-wall", w, 0, t.H, ops)
        for a, c in spans:
            parts.screen(b, "concrete-trim", w, a, c, 1.0, 2.95, .25, .33 * t.scale + .16 * t.lod)
            b.sill(w, a, c, 1.0)

    shell(t, spec(porch="small", band=False, stairs=0, vents=3, roof_ac=1, tanks=("lying",), board="paint-blue", walls={i: jali for i in range(len(t.poly))}))
    b.ring("concrete-trim", t.poly, -.05, .75, 3.2, 3.36, "k")
    return "patterned blocks under a flat roof"


def girls_gym(t):
    """Tall cream hall; two thick grey sloping piers beside a raised door with a folding grille and green glass above."""
    b = t.start(t.seen_colours())
    b.colours |= {"glass-green-tall": t.look["window"]}
    i = t.front

    def front(t, w, j, doors):
        c, base, P = max(4, min(w.L - 4, t.doors[i][0])), .95, w.p
        at = [s for s in parts.bays(w, 1.5, 1.5, 6.4) if abs(s - c) > 4]
        b.wall("plaster-wall", w, 0, t.H, [dict(s0=c - 1.3, s1=c + 1.3, z0=base, z1=3.5, kind="plain", fill="metal-dark", depth=.4),
                                          glazed(b, w, c - 1.3, c + 1.3, 4.1, t.roof - .3, 3, 3),
                                          *(dict(s0=s - .6, s1=s + .6, z0=4.6, z1=5.7, depth=.2) for s in at)])
        for s in at:
            b.sill(w, s - .6, s + .6, 4.6)
        for x in (c - 2.5, c + 1.5):  # piers lean back as they rise
            y, d0, d1, top = x + 1.0, 2.1, .45, t.H + .15
            b.face("concrete-trim", P(x, d0, 0), P(y, d0, 0), P(y, d1, top), P(x, d1, top))
            b.face("concrete-trim", P(x, 0, 0), P(x, d0, 0), P(x, d1, top), P(x, 0, top))
            b.face("concrete-trim", P(y, d0, 0), P(y, 0, 0), P(y, 0, top), P(y, d1, top))
            b.box("concrete-trim", w, x, y, -.3, d1, top - .01, top, "b")
        for k in range(18):
            s = c - 1.3 + 2.6 * k / 17
            b.box("metal-white", w, s - .014, s + .014, -.16, -.13, base, 3.5, "ktb")
        for z in (1.5, 2.4, 3.3):
            b.box("metal-white", w, c - 1.3, c + 1.3, -.16, -.14, z, z + .03, "klr")
        for k in range(6):
            b.box("paving-steps", w, c - 1.5, c + 1.5, 0, 2.5 - .3 * k, base * k / 6, base * (k + 1) / 6, "kblr")
        facade.drains(b, w, [.5, w.L - .5], t.roof)

    shell(t, spec(bay=7, ww=1.2, sill=1.9, wh=1.2, hood="flat", band=False, stairs=0, vents=9, ac=.05, walls={i: front}, no_porch=(i,)))
    return "tall hall with sloping piers"


def computing_centre(t):
    """Pale box: tall windows in grey frames, a recessed entrance and a white name band across the front."""
    b = t.start(t.seen_colours())
    i = t.front

    def front(t, w, j, doors):
        c = max(3, min(w.L - 3, t.doors[i][0]))
        at = [s for s in parts.bays(w, .9, .9, 3.0 * t.scale) if abs(s - c) > 2.9]
        ops = [dict(s0=c - 2, s1=c + 2, z0=0, z1=3.1, kind="plain", depth=1.7, fill="glass-window", reveal="plaster-wall")]
        for s in at:
            for z in t.floors:
                ops.append(dict(s0=s - .75, s1=s + .75, z0=z + .5, z1=z + 2.65, depth=.12, rows=2, ajar=b.rng.random() < .08))
                parts.surround(b, "concrete-trim", w, s - .75, s + .75, z + .5, z + 2.65, .16, .1)
        ops += [dict(s0=c - 1.6, s1=c + 1.6, z0=t.floors[1] + .5, z1=t.floors[1] + 2.65, depth=.15, rows=2)]
        b.wall("plaster-wall", w, 0, t.H, ops)
        z = t.floors[1]
        b.box("plaster-white", w, 0, w.L, 0, .16, z - .55, z + .25, "k")  # the app writes the name here
        for k in range(3):
            b.box("paving-steps", w, c - 2, c + 2, -1.7, .5 - .3 * k, PLINTH * k / 3, PLINTH * (k + 1) / 3, "kb")
        door_leaves(b, w, c - 1.4, c + 1.4, PLINTH, 2.6, -1.68, 4)
        facade.drains(b, w, [.4, w.L - .4], t.roof)

    shell(t, spec(bay=3.4, ww=1.5, sill=.5, wh=2.1, hood="box", hood_out=.16, band=False, porch="slab", vents=9, tanks=("lying", "lying"), ac=.2, walls={i: front}, no_porch=(i,)))
    return "white band and tall framed windows"


def electronic(t):
    """Yellow block with grey bands and hoods with white tops; a tall screen of patterned blocks beside the door."""
    b = t.start(t.seen_colours())
    i = t.front
    s1 = spec(bay=3.6, ww=2.0, hood="cheeks", porch="slab", board="paint-blue", ac=.25, vents=4)

    def front(t, w, j, doors):
        d = doors[0]
        a = d["s1"] + 1.5 if d["s1"] + 4.6 < w.L else d["s0"] - 4.4
        top = t.roof - .4
        t.cut = (min(t.cut[0], a - .4), max(t.cut[1], a + 3.3))
        at = [s for s in parts.bays(w, *t.margins(j), 3.6 * t.scale) if s + 1.2 < t.cut[0] or s - 1.2 > t.cut[1]]
        facade.window_wall(b, w, "plaster-wall", 0, t.H, t.floors, at, 2.0, .95, 1.45,
                           [d, dict(s0=a, s1=a + 2.9, z0=PLINTH + .3, z1=top, kind="plain", depth=.4, fill="concrete-dark")], "cheeks", ac=.25)
        parts.screen(b, "concrete-trim", w, a, a + 2.9, PLINTH + .3, top, .4, .42)
        parts.surround(b, "concrete-trim", w, a, a + 2.9, PLINTH + .3, top, .2, .16)
        facade.drains(b, w, [.4, w.L - .4], t.roof)

    shell(t, s1 | dict(walls={i: front}))
    return "yellow block with a patterned screen"


# --- Students Facilities Centre -------------------------------------------------------------------------------------------------
def facilities_centre(t):
    """Two storeys curving round a round paved court that opens to the south-west; twin white stairs climb to a gallery,
    and a thin curved beam on round columns closes the court. Salmon walls stand at both ends of the curve."""
    p = t.poly
    k = min(range(len(p)), key=lambda j: (lambda f: (f.n[0] + f.n[1]) if f.L > 15 else 9)(Wall(p[j], p[(j + 1) % len(p)])))
    pl = edge_plan(t, k)
    c, r, seg = pl.L / 2, min(9.6, pl.L / 2 - 2.6), 16
    arc = [(c - r * math.cos(math.pi * j / seg), r * math.sin(math.pi * j / seg)) for j in range(seg + 1)]
    t.reshape(p[:k + 1] + pl.poly(*arc) + p[k + 1:])
    b = t.start(t.seen_colours())
    b.colours |= {"plaster-salmon": t.look["accent"], "concrete-curved": "#e3e0d6", "plaster-white": "#e6e4dc"}
    w, P, fl, H = pl.w, pl.w.p, t.floors[1], t.H
    first = k + 1

    def curve(t, f, i, doors):
        j, q = i - first, f.L / 2
        end, mid = min(j, seg - 1 - j), abs(j - (seg - 1) / 2) < 1.1
        low = "plaster-salmon" if end < 3 else "plaster-wall"
        ops = []
        if mid:
            ops = [dict(s0=.12, s1=f.L - .12, z0=PLINTH, z1=2.9, kind="door", fill="glass-window", cols=2, depth=.2, frame="metal-dark")]
        elif end >= 3:
            ops = [dict(s0=.25, s1=f.L - .25, z0=PLINTH + .8, z1=2.8, depth=.2, frame="metal-dark")]
        elif end == 1:
            ops = [dict(s0=q - .24, s1=q + .24, z0=1.3, z1=1.78, depth=.2, cols=1, reveal=low)]
        b.wall(low, f, 0, fl, ops)
        if end in (0, 2):  # round openings
            for m, ra, d in (("concrete-trim", .47, .03), ("glass-window", .37, .045)):
                b.face(m, *(f.p(q + ra * math.cos(2 * math.pi * x / 14), d, 2.1 + ra * math.sin(2 * math.pi * x / 14)) for x in range(14)))
        door = end == 4
        b.wall("plaster-wall", f, fl, H, [dict(s0=.3, s1=f.L - .3, z0=fl + (.01 if door else .9), z1=fl + 2.45, kind="door" if door else "window",
                                              fill="wood-door" if door else "glass-window", cols=2, depth=.18)])

    def rough(t, f, i, doors):
        """Rough grey side block with strips of small windows."""
        ops, n = [], max(1, round((f.L - 1.6) / 1.5))
        if f.L > 6 and not t.blocked(f, 1, f.L - 1):
            for z in (2.0, 5.6):
                ops += [dict(s0=.92 + (f.L - 1.6) * j / n, s1=.68 + (f.L - 1.6) * (j + 1) / n, z0=z, z1=z + .75, depth=.25, cols=1, reveal="concrete-raw") for j in range(n)]
        b.wall("concrete-raw", f, 0, H, ops)
        if f.L > 6:
            b.downpipe(f, .5, t.roof)
            b.ac(f, f.L - 1.3, 3.0)
            b.ac(f, f.L - 2.6, 3.0)

    side = first + seg + 1  # the long edge after the court
    n = len(t.poly)
    shell(t, spec(bay=3.4, ww=1.9, hood="flat", band=True, porch="slab", vents=8, roof_ac=7, tanks=("lying", "lying"), ac=.25,
                  walls={first + j: curve for j in range(seg)} | {side % n: rough}))
    # Round court, and the gallery that follows the curve.
    b.polygon("paving-pavers", pl.poly(*arc), .05)
    inner = [(c - (r - 1.6) * math.cos(math.pi * j / seg), (r - 1.6) * math.sin(math.pi * j / seg)) for j in range(seg + 1)]
    for j in range(seg):
        a0, a1, i0, i1 = arc[j], arc[j + 1], inner[j], inner[j + 1]
        q = [pl.pt(*x) for x in (i0, i1, a1, a0)]
        b.prism("concrete-trim", q if geom.area(q) > 0 else q[::-1], fl - .2, fl, bottom=True)
        f = Wall(pl.pt(*i0), pl.pt(*i1))
        x = abs((i0[0] + i1[0]) / 2 - c)
        if not 4.9 < x < 6.9:  # gaps where the stairs arrive
            b.rail(f, 0, f.L, .06, fl, 1.0, "metal-pipe", posts=1, bars=3)
        if j % 3 == 1:
            b.cylinder("plaster-round", pl.pt(*i0), .13, .05, fl - .2, 10, top=False)
    for g in (-1, 1):
        y = math.sqrt(max(1, (r - 1.6) ** 2 - 5.9 ** 2))
        b.flight(w, c + g * 1.1, c + g * 5.9, -y - .1, -y + 1.2, .05, fl, "plaster-white")
        b.box("concrete-trim", w, *sorted((c + g * 5.9, c + g * 7.2)), -y - .6, -y + 1.2, fl - .2, fl, "")
    # Thin curved beam on round columns across the mouth of the court; the app writes the name on it.
    bulge, m, z0, z1, th = 1.5, 16, 5.6, 6.7, .4
    d = lambda s: bulge * (1 - ((s - c) / (r + .3)) ** 2)  # noqa: E731
    for j in range(m):
        a, e = c - r - .3 + (2 * r + .6) * j / m, c - r - .3 + (2 * r + .6) * (j + 1) / m
        da, de, q = d(a), d(e), "concrete-curved"
        b.face(q, P(a, da, z0), P(e, de, z0), P(e, de, z1), P(a, da, z1))
        b.face(q, P(e, de - th, z0), P(a, da - th, z0), P(a, da - th, z1), P(e, de - th, z1))
        b.face(q, P(a, da, z1), P(e, de, z1), P(e, de - th, z1), P(a, da - th, z1))
        b.face(q, P(a, da - th, z0), P(e, de - th, z0), P(e, de, z0), P(a, da, z0))
    for x in (-.86, -.52, -.18, .18, .52, .86):
        s = c + x * r
        b.cylinder("plaster-round", w.xy(s, d(s) - th / 2), .19, 0, z0, 14, top=False)
    # Stall on the left with a blue canopy, a small kiosk, and plastic chairs in the court.
    b.beam("paint-blue", P(1.2, .3, 2.5), P(c - r - .4, .3, 2.5), .75, .05, caps=True) if c - r > 2.4 else None
    from specials import chair
    for j in range(8):
        s, y = c + b.rng.uniform(-5, 5), b.rng.uniform(1.2, 3.6)
        chair(b, w, s, -y, ("paint-orange", "paint-yellow")[j % 2], .05)
    return "curved round a paved court, with twin stairs"


FILMED = {"polymer": polymer, "chemical": chemical, "materials": materials, "metallurgy-1": metallurgy, "metallurgy-2": metallurgy, "building-02": food_engineering,
          "bus-shed": bus_shed, "students-cafeteria": students_cafeteria, "building-07": bare_frame, "girls-common-room-1": common_room, "girls-common-room-2": common_room,
          "girls-gymnasium": girls_gym, "hpcc": computing_centre, "electronic-1": electronic, "food-centre": facilities_centre,
          **{f"dean-offices-{k}": dean_pavilion for k in range(1, 6)}}
