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
    """Two storeys with tall openings between piers on the road side. The centre bay is one floor higher: green-blue windows in
    three columns, two white folding gates with a window between them, a pale slab on round white columns. At both ends of the
    front the walls fold round a thick square corner pier with tall green glass on each side of it."""
    t.levels = 2
    b = t.start(t.seen_colours(), 8.0)
    b.colours |= {"glass-green-tall": "#3f6f66", "metal-frame": "#d8d8d0"}
    i, p, n = t.front, t.poly, len(t.poly)
    high = 11.4

    def front(t, w, j, doors):
        c, half = max(6, min(w.L - 6, t.doors[i][0])), 4.6
        gap = 2.15 * t.scale
        at = [s for s in parts.bays(w, .9, .9, gap) if abs(s - c) > half + 1.1]
        ops = [dict(s0=s - .42, s1=s + .42, z0=1.1, z1=t.roof - .5, depth=.4, cols=1, rows=6, reveal="plaster-wall") for s in at]
        for x in (-2.7, 2.7):
            ops.append(dict(s0=c + x - 1.05, s1=c + x + 1.05, z0=PLINTH, z1=3.0, kind="plain", fill="metal-dark", depth=.5))
        ops.append(glazed(b, w, c - .95, c + .95, PLINTH + .8, 2.9, 2, 3, "glass-green-tall"))
        b.wall("plaster-wall", w, 0, t.H, [*ops, *(glazed(b, w, c + x - .95, c + x + .95, t.floors[1] + .75, t.floors[1] + 2.75, 2, 3, "glass-green-tall") for x in (-2.9, 0, 2.9))])
        # The higher bay: a block over the roof with one more row of windows.
        block = [w.xy(c - half), w.xy(c + half), w.xy(c + half, -7), w.xy(c - half, -7)]
        for k, f in enumerate(edges(block)):
            z = t.floors[1] + t.fh
            b.wall("plaster-wall", f, t.H if k == 0 else t.roof, high,
                   [glazed(b, f, half + x - .95, half + x + .95, z + .85, z + 2.65, 2, 3, "glass-green-tall") for x in (-2.9, 0, 2.9)] if k == 0 else [])
        facade.flat_roof(b, "plaster-wall", block, high - .6, high)
        t.taken.append((w.xy(c, -3.5), 6))
        for s in [at[0] - gap / 2] + [s + gap / 2 for s in at]:
            if .2 < s < w.L - .2 and abs(s - c) > half + .1:
                b.box("concrete-trim", w, s - .16, s + .16, 0, .42, 0, t.roof + .15, "kb")
        for x in (c - half, c + half - .3):
            b.box("concrete-trim", w, x, x + .3, 0, .45, 0, high + .1, "kb")
        for z in (t.floors[1], t.floors[1] + t.fh):
            b.box("concrete-trim", w, c - half + .3, c + half - .3, 0, .2, z - .15, z + .1, "klr")
        for x in (-2.7, 2.7):  # white folding gates of diagonal bars, one half open
            a, e = c + x - 1.05, c + x + (1.05 if x < 0 else .2)
            b.lattice(w, a, e, PLINTH, 3.0, -.1, .26, "metal-white", .016)
            for s in (a, (a + e) / 2, e):
                b.box("metal-white", w, s - .025, s + .025, -.14, -.07, PLINTH, 3.0, "ktb")
        out = t.limit_out(w, c, 2.8)
        b.box("plaster-white", w, c - half + .1, c + half - .1, 0, out, 3.2, 3.75, "k")
        for x in (-4.1, -1.35, 1.35, 4.1):
            b.cylinder("plaster-round", w.xy(c + x, out - .35), .17, PLINTH, 3.2, 12, top=False)
        parts.steps(b, "paving-steps", w, c - half + .1, c + half - .1, out, PLINTH, 3, .32)
        b.slope_rail(w, c + half - .2, out - .1, PLINTH, out + .9, 0)
        facade.drains(b, w, [.4, w.L - .4], t.roof)

    def corner(after):
        """One of the two short walls that meet at the corner pier; after: the corner is at its start."""
        def fn(t, w, j, doors):
            at = (lambda a, c: (a, c)) if after else (lambda a, c: (w.L - c, w.L - a))
            s0, s1 = at(1.0, min(3.4, w.L - .5))
            top = t.roof - .1
            b.wall("plaster-wall", w, 0, t.H, [dict(s0=s0, s1=s1, z0=PLINTH, z1=top, kind="plain", depth=.7, fill="glass-green-tall", reveal="plaster-wall")])
            g, z = w.out(-.7), t.floors[1]
            b.box("plaster-wall", g, s0, s1, 0, .12, z - .55, z + .55, "klr")  # solid part between the two rows of glass
            for k in range(4):
                s = s0 + (s1 - s0) * k / 3
                b.box("metal-frame", g, max(s0, s - .03), min(s1, s + .03), 0, .07, PLINTH, top, "ktb")
            for zz in (2.2, z + 1.7):
                b.box("metal-frame", g, s0, s1, 0, .06, zz - .03, zz + .03, "klr")
            b.lattice(g, s0, s1, PLINTH, z - .55, .16, .3, "metal-dark", .012)
            a, c = at(0, .95)
            b.box("plaster-wall", w, a, c, 0, .12, 0, t.H + .02, "kb")
            parts.steps(b, "paving-steps", w, s0, s1, .35, PLINTH, 3, .3)
        return fn

    walls = {i: front}
    for v in range(n):  # outward corners between two walls of 4.5 to 6 m, beside the front
        if v not in (i, (i + 1) % n) and geom.interior_angle(p, v) < 2 and all(4.4 < math.dist(p[k], p[(k + 1) % n]) < 6 for k in ((v - 1) % n, v)) \
                and min((v - i) % n, (i - v) % n) <= 3:
            walls |= {(v - 1) % n: corner(False), v: corner(True)}
    shell(t, spec(bay=3.8, ww=2.0, wh=1.5, hood="flat", band=True, porch="slab", gallery=1, vents=16, stairs=2, tanks=("lying", "lying", "box"), roof_ac=5, ac=.18,
                  walls=walls, no_porch=(i,)))
    return "two storeys with a higher centre bay and folded glass corners"


# --- Metallurgy: folded corner entrance -----------------------------------------------------------------------
def metallurgy(t):
    b = t.start(("#dfe0d6", "#c9c9bf", "#7f9a90", "#1f5a3c"))
    b.colours |= {"glass-green-tall": "#1f5a3c", "tile-pink": "#e3dcc8"}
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
        facade.window_wall(b, w, "plaster-wall", 0, z1, t.floors[:1], at, 2.3, .85, 1.6, doors, "box", hood_out=.12, ac=.15, grille=("bars",),
                           skip=lambda s, k: doors and t.cut[0] < s + 1.2 and s - 1.2 < t.cut[1])
        gap = at[1] - at[0] if len(at) > 1 else 3.3
        for s in [at[0] - gap / 2, *(s + gap / 2 for s in at)]:  # white piers
            if .2 < s < w.L - .2 and not (doors and t.cut[0] < s < t.cut[1]):
                b.box("plaster-white", w, s - .17, s + .17, 0, .12, 0, z1, "kb")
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
        for k in range(6):  # wide fan of cream steps
            o = 3.0 - .3 * k
            q = [a.xy(.15), a.xy(.15, o), off(o), w.xy(w.L - .15, o), w.xy(w.L - .15), p[v]]
            b.prism("tile-pink", q, PLINTH * k / 6, PLINTH * (k + 1) / 6)
        b.box("paint-blue", w, .28, .78, .4, .43, 1.7, 2.1, "k")  # small sign beside the glass
        q = [off(.5), off(1.6, .5), off(1.6), off(.5, 1.6)]  # stone planter in front of the pier
        b.prism("concrete-raw", q, 0, PLINTH + .55, "roof-soil")
        b.cylinder("leaf-palm", off(1.05), .3, PLINTH + .5, PLINTH + .9, 8, r1=.55, top=False)
        b.cylinder("leaf-palm", off(1.05), .55, PLINTH + .9, PLINTH + 1.4, 8, r1=.15)
        b.slope_rail(a, 1.9, .9, PLINTH, 2.5, .05)
        b.slope_rail(w, w.L - 1.9, .9, PLINTH, 2.5, .05)
    return "pale grey-white block with fins" + (" and a folded corner entrance" if v is not None else "")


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
    # Terrace on the long open side: brick paving. The low wall, tables and pots belong to the environment (lib/garden.py).
    p = t.poly
    f = max((k for k in edges(p) if not t.blocked(k, 1, k.L - 1, 6) and k.n[1] < 0 and k.L < 20), key=lambda k: k.L, default=None)
    if f:
        b.box("brick-wall", f, .5, f.L, .05, 5.6, 0, .07, "kb")
    t.levels = both
    return "white tower part, low cream wing and terrace"


# --- Unfinished block: Building 7 is the long wing, Building 9 the drum at its avenue end ------------------------------------
def raw_floor(b, w, poly, z, t=.25):
    b.prism("concrete-raw", poly, z - t, z, bottom=True)


def bare_frame(t):
    """Three storeys of raw concrete frame: open bays between thick columns, slabs, no glass or paint; sheet fence and rubble."""
    b = t.start(t.seen_colours())
    m, fh = "concrete-raw", 3.5
    pl = edge_plan(t, max(range(4), key=lambda k: math.dist(t.poly[k], t.poly[(k + 1) % 4])))
    D = min(math.dist(t.poly[k], t.poly[(k + 1) % 4]) for k in range(4)) - 1.6
    w, L, y0 = pl.w, pl.L, .8
    slab = pl.rect(.6, L - .6, y0, y0 + D)
    b.prism(m, geom.offset(slab, -.1), 0, .25)
    n = max(4, round((L - 2) / 5))
    xs = [1.0 + (L - 2.0) * k / n for k in range(n + 1)]
    rows = (y0 + .4, y0 + D * .5, y0 + D - .4)
    for k in range(3):
        z0, z1 = .25 + k * fh, .25 + (k + 1) * fh
        raw_floor(b, w, slab, z1, .2)
        for y in (rows[0], rows[2]):
            b.box(m, w, .7, L - .7, -y - .2, -y + .2, z1 - .65, z1 - .2, "t")
        for s in xs:
            for y in rows:
                b.box(m, w, s - .3, s + .3, -y - .3, -y + .3, z0, z1 - .2, "tb")
            b.box(m, w, s - .15, s + .15, -rows[2], -rows[0], z1 - .6, z1 - .2, "tfk")
        for j in range(n):  # a few block walls are already up
            if b.rng.random() < .22:
                b.box("concrete-back", w, xs[j] + .3, xs[j + 1] - .3, -rows[1] - .1, -rows[1] + .1, z0, z1 - .2 - b.rng.choice((0, 0, 1.3)), "blr")
    top = .25 + 3 * fh
    b.ring(m, slab, -.15, 0, top, top + .5, "")
    for s in xs[::2]:
        for y in (rows[0], rows[2]):
            for i in (-.13, .13):
                b.box("metal-dark", w, s + i - .012, s + i + .012, -y - .012, -y + .012, top, top + 1.0, "b")
    for k in range(10):  # steel props under the first slab
        q = pl.pt(b.rng.uniform(xs[1], xs[-2]), b.rng.uniform(y0 + 1, y0 + D - 1))
        b.cylinder("metal-pipe", q, .035, .25, fh + .05, 5, top=False)
    for k in range(5):  # rubble and sand
        q = pl.pt(b.rng.uniform(3, L - 4), .5)
        b.cylinder("roof-soil" if k % 2 else m, q, b.rng.uniform(.35, .45), 0, b.rng.uniform(.25, .4), 7, r1=.1)
    k = round(L / 2.4)
    for j in range(k):  # sheet fence, a little uneven
        s, h, d = L * j / k, 1.95 + b.rng.uniform(-.06, .08), b.rng.uniform(-.03, .03)
        b.box("roof-new", w, s + .02, s + L / k - .02, -.1 + d, -.07 + d, .04, h, "")
        b.box("metal-pipe", w, s - .03, s + .03, -.2, -.12, 0, 2.1, "b")
    return "unfinished concrete wing"


def drum(t):
    """Raw concrete drum as tall as the wing beside it: a flat ring roof with a round hole, and a larger open ring beam round it."""
    b = t.start(t.seen_colours())
    m, H = "concrete-raw", 10.75
    c = tuple((min(q[k] for q in t.poly) + max(q[k] for q in t.poly)) / 2 for k in (0, 1))
    r2 = geom.edge_dist(t.poly, c) - .2
    r1 = r2 - 2.3

    def at(r, a):
        return (c[0] + r * math.cos(a), c[1] + r * math.sin(a))

    def ring(r, n=28):
        return [at(r, 2 * math.pi * k / n) for k in range(n)]
    b.cylinder(m, c, r2, 0, .2, 28)
    for k in range(3):  # drum: ring beams at each floor on thick round columns, block wall behind some bays
        z = .2 + (k + 1) * (H - .2) / 3
        b.ring(m, ring(r1), -.5 if k < 2 else -2.0, 0, z - .5, z, "")
    for k in range(8):
        a = 2 * math.pi * k / 8
        b.cylinder(m, at(r1 - .3, a), .3, .2, H - .5, 12, top=False)
        for f in range(3):
            if (k + f) % 3 == 0:
                w = Wall(at(r1 - .3, a), at(r1 - .3, a + math.pi / 4))
                z = .2 + f * (H - .2) / 3
                b.box("concrete-back", w, .3, w.L - .3, -.1, .1, z, z + (H - .2) / 3 - .5, "blr")
    b.ring(m, ring(r1), 0, .12, H, H + .35, "")
    n = 22  # the larger ring runs most of the way round, on its own columns
    for k in range(n):
        a0, a1 = math.pi * 1.62 * k / n + 3.9, math.pi * 1.62 * (k + 1) / n + 3.9
        w = Wall(at(r2, a0), at(r2, a1))
        b.box(m, w, -.01, w.L + .01, -.45, 0, H - 3.9, H - 3.2, "lr" if 0 < k < n - 1 else "")
        if k % 4 == 1:
            b.cylinder(m, at(r2 - .23, a0), .26, 0, H - 3.9, 12, top=False)
    for k in range(3):
        b.cylinder("roof-soil", at(r1 + 1.1, k * 2.1 + .6), .6, .2, .55, 8, r1=.1)
    return "raw concrete drum with an open ring beam"


# --- Screen-wall block beside CIS ----------------------------------------------------------------------------------------------
def screen_block(t):
    """Three stacked bands of cream concrete screens between slim posts, with a white corridor behind them."""
    b = t.start(t.seen_colours())

    def screens(t, w, i, doors):
        n = max(1, round((w.L - .6) / 3.0))
        ops, step = [], (w.L - .6) / n
        gap = t.cut if doors else (0, 0)
        for k, z in enumerate(t.floors):
            for j in range(n):
                a, c = .3 + step * j + .12, .3 + step * (j + 1) - .12
                if k == 0 and doors and a < gap[1] and c > gap[0]:
                    continue
                ops.append(dict(s0=a, s1=c, z0=z + .55, z1=z + t.fh - .5, kind="plain", depth=.9, fill="plaster-white", reveal="plaster-white"))
                # a grid of flat bars turned by 45 degrees leaves the diagonal rows of small holes
                b.lattice(w, a, c, z + .55, z + t.fh - .5, -.02, .5 if t.lod < 1 else .75, "concrete-screen", .1)
        b.wall("plaster-wall", w, 0, t.H, [*doors, *ops])
        for j in range(n + 1):
            s = .3 + step * j
            low = PLINTH + 3.3 if doors and gap[0] < s < gap[1] else 0
            b.box("concrete-trim", w, s - .1, s + .1, 0, .14, low, t.roof, "kb")
        for z in (*t.floors[1:], t.roof):
            b.box("concrete-trim", w, 0, w.L, 0, .09, z - .42, z - .3, "k")
    b.colours |= {"concrete-screen": t.look["trim"]}
    shell(t, spec(porch="slab", band=False, vents=5, roof_ac=6, tanks=("lying",), walls={i: screens for i in range(len(t.poly))}))
    # White satellite dish on the roof.
    c = tuple(sum(q[k] for q in t.poly) / len(t.poly) for k in (0, 1))
    b.cylinder("metal-pipe", (c[0] + 3, c[1] + 1), .05, t.roof, t.roof + 1.1, 6)
    b.cylinder("metal-white", (c[0] + 3, c[1] + 1), .1, t.roof + 1.1, t.roof + 1.45, 14, r1=.95, bottom=True, top=False)
    return "three bands of concrete screens"


# --- Humanities, Textile, IT ------------------------------------------------------------------------------------------------------
def humanities(t):
    """Rough cream-yellow walls with almost no windows, a plain projecting box over a deep porch with white glass doors."""
    b = t.start(t.seen_colours())
    i = t.front

    def front(t, w, j, doors):
        c = max(4.2, min(w.L - 4.2, t.doors[i][0]))
        b.wall("plaster-wall", w, 0, t.H, [dict(s0=c - 3, s1=c + 3, z0=PLINTH, z1=3.2, kind="plain", depth=2.4, fill="plaster-white", reveal="plaster-white"),
                                          dict(s0=.7, s1=1.5, z0=t.floors[1] + 1.0, z1=t.floors[1] + 2.2, depth=.2)])
        g = w.out(-2.4)
        for x0, x1 in ((c - 1.9, c + 1.9),):
            b.box("glass-window", g, x0, x1, 0, .04, PLINTH, 2.85, "kb")
            for k in range(5):
                x = x0 + (x1 - x0) * k / 4
                b.box("metal-white", g, x - .05, x + .05, .04, .1, PLINTH, 2.85, "kb")
            for z in (PLINTH + .02, 2.2, 2.78):
                b.box("metal-white", g, x0, x1, .04, .09, z, z + .08, "klr")
        for x in (c - 2.95, c + 2.0):
            b.lattice(g, x, x + .95, PLINTH + .8, 2.7, .05, .22, "metal-white", .012)
        b.box("tile-white", w, c - 3, c + 3, -2.4, 0, 3.14, 3.2, "tfklr")
        out = t.limit_out(w, c, 1.9)
        b.box("plaster-wall", w, c - 3.5, c + 3.5, 0, out, 3.2, 5.6, "k")  # the projecting box; the app writes the name on it
        b.box("plaster-white", w, c - 3.6, c + 3.6, 0, out + .1, 5.6, 5.72, "k")
        for k in range(3):
            b.box("tile-white", w, c - 3, c + 1.2, -2.4, 1.5 - .36 * k, PLINTH * k / 3, PLINTH * (k + 1) / 3, "kb")
        b.box("tile-white", w, c + 1.2, c + 3, -2.4, 0, 0, PLINTH, "kbf")
        b.ramp(w, c + 1.3, c + 3, 0, 3.6, PLINTH)
        b.slope_rail(w, c + 2.95, .1, PLINTH, 3.5, .02)
        from specials import pot_palm
        for x in (-4.6, -3.9, -3.3, 3.5, 4.1):
            if .4 < c + x < w.L - .4:
                pot_palm(b, w.xy(c + x, .6), b.rng.uniform(.6, .95))

    shell(t, spec(bay=4.4, ww=1.3, wh=1.2, sill=1.1, hood="flat", hood_out=.35, band=False, porch="slab", ac=.3, vents=6, roof_ac=4, tanks=("lying", "lying"), walls={i: front}, no_porch=(i,)))
    return "rough walls and a projecting name box"


def textile(t):
    """Narrow windows in pairs with slim upright fins and small sloping hoods, a pale band between the floors, and a
    recessed entrance with dark green doors and a wide ramp at the right."""
    b = t.start(t.seen_colours())
    i = t.front

    def wall(t, w, j, doors):
        if w.L < 3 or t.blocked(w, .5, w.L - .5, 1):
            b.wall("plaster-wall", w, 0, t.H, doors)
            return
        ops, c = [], None
        if j == i:
            c = w.L - 2.4 if w.L < 16 else min(max(t.doors[i][0], 2.4), w.L - 2.4)
            ops = [dict(s0=c - 1.6, s1=c + 1.6, z0=0, z1=3.0, kind="plain", depth=1.4, fill="glass-window", reveal="plaster-wall")]
            for x in (-1.55, -.8, 0, .8, 1.55):
                b.box("metal-green", w, c + x - .05, c + x + .05, -1.4, -1.32, PLINTH, 3.0, "ktb")
            for z in (PLINTH, 2.35, 2.92):
                b.box("metal-green", w, c - 1.6, c + 1.6, -1.4, -1.33, z, z + .08, "klr")
            b.box("paving-steps", w, c - 1.6, c + 1.6, -1.4, 0, 0, PLINTH, "kb")
            b.ramp(w, c - 1.5, c + 1.5, 0, t.limit_out(w, c, 3.4), PLINTH)
        for s in parts.bays(w, .7, .7, 2.9 * t.scale):
            for k, z in enumerate(t.floors):
                if c is not None and k == 0 and abs(s - c) < 2.9:
                    continue
                for x in (-.5, .5):
                    ops.append(dict(s0=s + x - .33, s1=s + x + .33, z0=z + .9, z1=z + 2.45, depth=.2, cols=1, ajar=b.rng.random() < .08))
                    b.hood(w, s + x - .42, s + x + .42, z + 2.72, .4, .22)
                for x in (-1.02, 0, 1.02):
                    b.box("concrete-trim", w, s + x - .05, s + x + .05, 0, .3, z + .7, z + 2.75, "k")
                b.sill(w, s - .95, s + .95, z + .9)
                if b.rng.random() < .12:
                    b.ac(w, s, z + .1)
        b.wall("plaster-wall", w, 0, t.H, ops)
        z = t.floors[1]
        b.box("concrete-trim", w, 0, w.L, 0, .12, z - .55, z + .3, "k")  # pale band; the app writes the name here
        b.downpipe(w, .3, t.roof)

    shell(t, spec(band=False, porch="slab", vents=5, roof_ac=3, tanks=("lying",), walls={k: wall for k in range(len(t.poly))}, no_porch=(i,)))
    return "paired windows between slim fins"


def it_block(t):
    """Three storeys: open ground level on square columns under a deep flat canopy, two floors of close upright fins above."""
    b = t.start(t.seen_colours())
    long = [k for k, w in enumerate(edges(t.poly)) if w.L > 25]

    def wall(t, w, j, doors):
        z1, out = t.floors[1] - .15, min(1.8, t.limit_out(w, w.L / 2, 1.8))
        s = (t.doors.get(j) or [w.L / 2])[0]
        b.wall("plaster-wall", w, 0, t.H, [dict(s0=.4, s1=w.L - .4, z0=0, z1=z1 - .3, kind="plain", depth=2.6, fill="plaster-inside", reveal="plaster-inside")] +
               [dict(s0=x - 1.45, s1=x + 1.45, z0=z + .85, z1=z + 2.65, depth=.22) for x in parts.bays(w, .5, .5, 3.3) for z in t.floors[1:]])
        b.box("paving-steps", w, .4, w.L - .4, -2.6, .02, 0, .2, "kb")
        g = w.out(-2.6)
        for x in parts.bays(w, .8, .8, 3.3):
            if abs(x - s) > 2:
                b.box("glass-window", g, x - 1.2, x + 1.2, 0, .03, 1.1, 2.6, "k")
                b.box("metal-frame", g, x - 1.25, x + 1.25, 0, .06, 1.03, 1.1, "k")
        b.box("wood-door", g, s - 1, s + 1, 0, .06, .2, 2.6, "kb")
        for x in parts.bays(w, .2, .2, 3.3):
            b.box("concrete-trim", w, x - 1.85, x - 1.45, -.45, -.05, .2, z1 - .3, "tb")
        b.box("concrete-trim", w, 0, w.L, 0, out, z1 - .3, z1, "k")
        n = round(w.L / (1.1 * t.scale))
        for k in range(n + 1):
            x = min(max(w.L * k / n, .06), w.L - .06)
            b.box("concrete-trim", w, x - .06, x + .06, 0, .5, z1, t.roof + .1, "kb")
        b.box("concrete-trim", w, 0, w.L, 0, .52, t.roof + .1, t.roof + .24, "k")

    shell(t, spec(bay=3.4, ww=2.0, wh=1.6, hood=None, fins=1.4, band=True, porch="slab", vents=8, tanks=("lying", "lying"), roof_ac=5, ac=.1, walls={k: wall for k in long}, no_porch=long))
    return "fins over an open ground level"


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
            b.lattice(w, a, c, 1.0, 2.95, -.06, .3 * t.scale + .12 * t.lod, "concrete-trim", .035)  # small diamonds
            b.sill(w, a, c, 1.0)

    shell(t, spec(porch="small", band=False, stairs=0, vents=3, roof_ac=1, tanks=("lying",), walls={i: jali for i in range(len(t.poly))}))
    b.ring("concrete-trim", t.poly, -.05, .75, 3.2, 3.36, "k")
    if t.id == "girls-common-room-1":  # plaza side: a plain concrete band for the name, slanted roof lights in a row, climbers
        w = min(edges(t.poly), key=lambda e: e.n[0] * .85 + e.n[1] * .53 if e.L > 8 else 9)
        b.box("concrete-trim", w, 0, w.L, 0, .12, 3.36, 4.15, "k")
        n = 5
        for k in range(n):
            s, P = 1.6 + (w.L - 3.2) * k / (n - 1), w.p
            z, x0, x1 = t.roof, s - .8, s + .8
            b.face("glass-window", P(x0, -1.3, z + .15), P(x1, -1.3, z + .15), P(x1, -2.3, z + 1.25), P(x0, -2.3, z + 1.25))
            b.face("concrete-trim", P(x1, -2.3, z), P(x0, -2.3, z), P(x0, -2.3, z + 1.25), P(x1, -2.3, z + 1.25))
            b.face("concrete-trim", P(x1, -1.3, z), P(x1, -2.3, z), P(x1, -2.3, z + 1.25), P(x1, -1.3, z + .15))
            b.face("concrete-trim", P(x0, -2.3, z), P(x0, -1.3, z), P(x0, -1.3, z + .15), P(x0, -2.3, z + 1.25))
            b.face("concrete-trim", P(x0, -1.3, z), P(x1, -1.3, z), P(x1, -1.3, z + .15), P(x0, -1.3, z + .15))
        for s in (.5, w.L * .62, w.L - .7):
            b.cylinder("leaf-palm", w.xy(s, .3), .3, 0, .9, 7, r1=.2)
            for j in range(26):  # climber: small tilted leaves, thinner towards the top
                z = .5 + 2.9 * j / 26
                x, r = s + b.rng.uniform(-.6, .6) * (1.1 - z / 4), b.rng.uniform(.12, .24)
                b.face("leaf-palm", w.p(x - r, .05, z), w.p(x + r * .6, .12, z - r * .5), w.p(x + r * .3, .07, z + r))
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

    def cricket(t, w, j, doors):
        """Blank wall in nine bays between thin ribs, dark green glass right under the roof."""
        n = max(1, round(w.L / 4))
        z = t.roof - 1.15
        b.wall("plaster-wall", w, 0, t.H, [*doors, *(dict(s0=w.L * k / n + .3, s1=w.L * (k + 1) / n - .3, z0=z, z1=t.roof - .15, depth=.2, cols=3) for k in range(n))])
        for k in range(n + 1):
            s = min(max(w.L * k / n, .09), w.L - .09)
            b.box("concrete-trim", w, s - .09, s + .09, 0, .16, 0, t.roof, "kb")

    def end_wall(t, w, j, doors):
        b.wall("plaster-wall", w, 0, t.H, [*doors, dict(s0=w.L * .3 - .9, s1=w.L * .3 + .9, z0=.3, z1=4.4, depth=.2, rows=4), dict(s0=w.L * .72 - .7, s1=w.L * .72 + .7, z0=1.2, z1=2.8, depth=.2)])
        for s, h, z0, z1 in ((w.L * .3, .9, .3, 4.4), (w.L * .72, .7, 1.2, 2.8)):
            parts.surround(b, "concrete-trim", w, s - h, s + h, z0, z1, .16, .1)

    e = edges(t.poly)
    south = max(range(len(e)), key=lambda k: e[k].L * (.53 * e[k].n[0] - .85 * e[k].n[1]))
    west = max(range(len(e)), key=lambda k: -e[k].L * (.85 * e[k].n[0] + .53 * e[k].n[1]))
    shell(t, spec(bay=7, ww=1.2, sill=1.9, wh=1.2, hood="flat", band=False, stairs=0, vents=9, ac=.05, walls={i: front} | {k: f for k, f in ((south, cricket), (west, end_wall)) if k != i}, no_porch=(i,)))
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
    """Two storeys curving round a round paved court that opens to the south-east; twin white stairs climb to a gallery,
    and a thin curved beam on round columns closes the court. A low salmon screen stands in the court on the left."""
    p = t.poly
    k = min(range(len(p)), key=lambda j: (lambda f: (f.n[1] - f.n[0]) if f.L > 15 else 9)(Wall(p[j], p[(j + 1) % len(p)])))
    pl = edge_plan(t, k)
    c, r, seg = pl.L / 2, min(9.6, pl.L / 2 - 2.6), 16
    arc = [(c - r * math.cos(math.pi * j / seg), r * math.sin(math.pi * j / seg)) for j in range(seg + 1)]
    t.reshape(p[:k + 1] + pl.poly(*arc) + p[k + 1:])
    b = t.start(t.seen_colours())
    b.colours |= {"plaster-salmon": t.look["accent"], "concrete-curved": "#e3e0d6", "plaster-white": "#e6e4dc"}
    w, P, fl, H = pl.w, pl.w.p, t.floors[1], t.H
    first = k + 1

    def curve(t, f, i, doors):
        j = i - first
        end, mid = min(j, seg - 1 - j), abs(j - (seg - 1) / 2) < 1.1
        ops = []
        if mid:
            ops = [dict(s0=.12, s1=f.L - .12, z0=PLINTH, z1=2.9, kind="door", fill="glass-window", cols=2, depth=.2, frame="metal-dark")]
        elif end:
            ops = [dict(s0=.25, s1=f.L - .25, z0=PLINTH + .8, z1=2.8, depth=.2, frame="metal-dark")]
        b.wall("plaster-wall", f, 0, fl, ops)
        door = end == 4
        b.wall("plaster-wall", f, fl, H, [dict(s0=.3, s1=f.L - .3, z0=fl + (.01 if door else .9), z1=fl + 2.45, kind="door" if door else "window",
                                              fill="wood-door" if door else "glass-window", cols=2, depth=.18)])

    def rough(t, f, i, doors):
        """End wall beside the avenue: rough grey lower panel, strips of small windows."""
        ops, n = [], max(1, round((f.L - 1.6) / 1.5))
        if f.L > 6 and not t.blocked(f, 1, f.L - 1):
            for z in (2.0, 5.6):
                ops += [dict(s0=.92 + (f.L - 1.6) * j / n, s1=.68 + (f.L - 1.6) * (j + 1) / n, z0=z, z1=z + .75, depth=.25, cols=1, reveal="concrete-raw") for j in range(n)]
        b.wall("plaster-wall", f, 0, H, ops)
        if f.L > 6:
            for z0, z1 in ((0, 1.95), (2.8, fl - .1)):
                b.box("concrete-raw", f, .3, f.L - .3, 0, .06, z0, z1, "k")
            b.downpipe(f, .5, t.roof)
            b.ac(f, f.L - 1.3, 3.0)
            b.ac(f, f.L - 2.6, 3.0)

    def lane(t, f, i, doors):
        """South-west side on the boundary lane: tall narrow framed recesses below, rows of small openings above."""
        ops = [*doors]
        for s in parts.bays(f, 1, 1, 2.7 * t.scale):
            ops.append(dict(s0=s - .45, s1=s + .45, z0=.5, z1=3.0, depth=.35, cols=1, rows=3))
            parts.surround(b, "plaster-white", f, s - .45, s + .45, .5, 3.0, .12, .1)
        for z in (fl + .7, fl + 1.9):
            ops += [dict(s0=s - .3, s1=s + .3, z0=z, z1=z + .6, kind="plain", depth=.2, fill="concrete-dark") for s in parts.bays(f, .8, .8, 1.5 * t.scale)]
        b.wall("plaster-wall", f, 0, H, ops)
        b.downpipe(f, .4, t.roof)
        b.downpipe(f, f.L - .4, t.roof)

    def balcony(t, f, i, doors):
        """North-west end: white balcony over the hedge."""
        at = [s for s in parts.bays(f, 1.4, 1.4, 3.4 * t.scale)]
        ops = [dict(s0=s - .8, s1=s + .8, z0=PLINTH + .9, z1=PLINTH + 2.4, depth=.2) for s in at if not (doors and t.cut[0] < s + .9 and s - .9 < t.cut[1])]
        ops += [dict(s0=s - .85, s1=s + .85, z0=fl + .02, z1=fl + 2.5, kind="door", fill="glass-window", cols=2, depth=.2, top=0) for s in at]
        b.wall("plaster-wall", f, 0, H, [*doors, *ops])
        b.box("plaster-white", f, .3, f.L - .3, 0, 1.3, fl - .3, fl - .02, "k")
        b.box("plaster-white", f, .3, f.L - .3, 1.18, 1.3, fl - .02, fl + .95, "b")
        for s in (.3, f.L - .42):
            b.box("plaster-white", f, s, s + .12, 0, 1.18, fl - .02, fl + .95, "bk")

    n = len(t.poly)
    e = edges(t.poly)
    rear = {}
    for x, fn in (((-.85, -.53), lane), ((-.53, .85), balcony)):
        rear[max(range(n), key=lambda i: e[i].L * (e[i].n[0] * x[0] + e[i].n[1] * x[1] > .93))] = fn
    side = k - 1  # the end wall on the avenue side, left of the court
    shell(t, spec(bay=3.4, ww=1.9, hood="flat", band=True, porch="slab", vents=8, roof_ac=7, tanks=("lying", "lying"), ac=.25,
                  walls={first + j: curve for j in range(seg)} | {side % n: rough} | rear))
    # Round court, and the gallery that follows the curve.
    b.polygon("paving-pavers", pl.poly(*arc), .05)
    inner = [(c - (r - 1.6) * math.cos(math.pi * j / seg), (r - 1.6) * math.sin(math.pi * j / seg)) for j in range(seg + 1)]
    for j in range(seg):
        a0, a1, i0, i1 = arc[j], arc[j + 1], inner[j], inner[j + 1]
        q = [pl.pt(*x) for x in (i0, i1, a1, a0)]
        b.prism("concrete-trim", q if geom.area(q) > 0 else q[::-1], fl - .2, fl, bottom=True)
        f = Wall(pl.pt(*i0), pl.pt(*i1))
        if abs((i0[0] + i1[0]) / 2 - c) > 2.3:  # open where the landing joins
            b.rail(f, 0, f.L, .06, fl, 1.0, "metal-pipe", posts=1, bars=3)
        if j % 3 == 1:
            b.cylinder("plaster-round", pl.pt(*i0), .13, .05, fl - .2, 10, top=False)
    # Two white stairs: each climbs from its outer end up to a landing in the middle.
    y0, y1, back = 4.5, 5.8, r - 1.75
    for g in (-1, 1):
        b.flight(w, c + g * 6.9, c + g * 2.0, -y1, -y0, .05, fl, "plaster-white")
    b.box("concrete-trim", w, c - 2.0, c + 2.0, -back, -y0, fl - .22, fl, "")
    b.rail(w, c - 1.95, c + 1.95, -y0 - .05, fl, 1.0, "metal-pipe", bars=3)
    for g in (-1.7, 1.7):
        b.cylinder("plaster-round", w.xy(c + g, -y0 - .3), .15, .05, fl - .22, 10, top=False)
    # Low salmon screen on the ground floor, folded in zigzag, on the left and in the centre only.
    fold = [(-6.9, 3.2), (-5.5, 4.2), (-4.1, 3.2), (-2.7, 4.2), (-1.3, 3.2), (.1, 4.2)]
    for j, ((s0, a0), (s1, a1)) in enumerate(zip(fold, fold[1:])):
        f = Wall(w.xy(c + s0, -a0), w.xy(c + s1, -a1))
        q, h = f.L / 2, 2.5
        for g, back_ in ((f, False), (Wall(f.b if hasattr(f, "b") else f.xy(f.L), f.a).out(.16), True)):
            b.wall("plaster-salmon", g, .05, h, [dict(s0=q - .24, s1=q + .24, z0=.75, z1=1.2, depth=.05, kind="plain", fill="concrete-dark", reveal="plaster-salmon")] if j % 2 else [])
            if j % 2 == 0:
                b.face("concrete-dark", *(g.p(q + .36 * math.cos(2 * math.pi * x / 14), .012, 1.5 + .36 * math.sin(2 * math.pi * x / 14)) for x in range(14)))
        b.face("plaster-salmon", f.p(0, 0, h), f.p(f.L, 0, h), f.p(f.L, -.16, h), f.p(0, -.16, h))
    b.box("paint-yellow", w, c + 5.2, c + 6.0, -y1 - .9, -y1 - .15, .05, 1.85, "b")  # drinks machine under the right stair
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
        s, y = c + b.rng.uniform(-5, 5), b.rng.uniform(1.0, 2.7)
        chair(b, w, s, -y, ("paint-orange", "paint-yellow")[j % 2], .05)
    return "curved round a paved court, with twin stairs"


FILMED = {"polymer": polymer, "chemical": chemical, "materials": materials, "metallurgy-1": metallurgy, "metallurgy-2": metallurgy, "building-02": food_engineering,
          "bus-shed": bus_shed, "students-cafeteria": students_cafeteria, "building-07": bare_frame, "building-09": drum, "environmental-2": screen_block, "humanities": humanities, "textile": textile, "it-department": it_block, "girls-common-room-1": common_room, "girls-common-room-2": common_room,
          "girls-gymnasium": girls_gym, "hpcc": computing_centre, "electronic-1": electronic, "food-centre": facilities_centre,
          **{f"dean-offices-{k}": dean_pavilion for k in range(1, 6)}}
