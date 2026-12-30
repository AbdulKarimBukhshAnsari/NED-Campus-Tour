"""Buildings redone after closer views in research/vlogs/north2.json and south2.json."""
import math

import facade
import geom
import parts
from block import PLINTH, shell
from builder import Wall, edges
from filmed import door_leaves, glazed
from names import sign
from specs import spec
from wings import DARK, bands, facing

FRAMES = {"metal-frame": "#5a4638"}


def chemical(t):
    """Two-storey grey-beige wings round a green court. In the middle of the road side stands a taller entrance bay: a thick
    square frame with two rows of three green windows over a flat canopy on round white columns and eight broad steps."""
    p = t.poly
    k = next(i for i in range(len(p)) if abs(math.dist(p[i], p[(i + 1) % len(p)]) - 13.4) < .3)
    f = Wall(p[k], p[(k + 1) % len(p)])
    L, near, far = f.L, 9.0, 27.0
    t.reshape([*p[:k + 1], f.xy(0, -far), f.xy(L, -far), *p[k + 1:]])
    t.levels = 2
    b = t.start(("#cfc6ae", "#a79c88", "#a79c88", "#1f5a3e"), 8.0)
    b.colours |= {"plaster-porch": "#d9c2a0", "plaster-cream": "#e6dfbb", "glass-green-tall": "#1f5a3e", "tile-pink": "#dccbc2", "metal-frame": "#4d5a50", "roof-flat": "#cbc6bc"}

    def court(t, w, i, doors):
        """Walls beside the court; the part behind the entrance bay stays plain."""
        out = i == k
        at = [s for s in parts.bays(w, 1, 1, 3.7 * t.scale) if (s if out else w.L - s) > near + 1.4]
        facade.window_wall(b, w, "plaster-wall", 0, t.H, t.floors, at, 1.1, .8, 1.7, doors, "flat", ac=.1, hood_out=.35)

    shell(t, spec(bay=3.2, ww=1.0, sill=.75, wh=1.8, hood="flat", hood_out=.35, depth=.28, band=True, piers=(.3, .35), porch="slab", ac=.1, vents=30, roof_ac=4, stairs=2,
                  tanks=("lying", "lying"), walls={k: court, k + 2: court}, no_porch=range(len(t.poly))))
    # Entrance bay
    z0, z1, z2, H = 1.2, 4.7, 8.2, 11.9
    g = f.out(.3)
    c = L / 2
    ops = [dict(s0=c - 2.4, s1=c + 2.4, z0=z0, z1=3.9, kind="door", fill="glass-green-tall", cols=4, depth=.3)]
    ops += [glazed(b, g, c + x - 1.1, c + x + 1.1, z0 + .9, 3.8, 2, 2) for x in (-4.6, 4.6)]
    ops += [glazed(b, g, c + x - 1.45, c + x + 1.45, z + .7, z + 2.6, 3, 2) for z in (z1, z2) for x in (-3.9, 0, 3.9)]
    block = [g.xy(0), g.xy(L), g.xy(L, -near - .3), g.xy(0, -near - .3)]
    for i, w in enumerate(edges(block)):
        b.wall("plaster-cream", w, 0 if i == 0 else 4, H, ops if i == 0 else [])
    b.wall("plaster-cream", edges(block)[2], 0, 4, [])
    facade.flat_roof(b, "plaster-cream", block, H - .6, H)
    for s0, s1, za, zb in ((0, .7, z1 - .3, H + .05), (L - .7, L, z1 - .3, H + .05), (.7, L - .7, H - .75, H + .05), (.7, L - .7, z1 - .3, z1 + .25)):
        b.box("concrete-trim", g, s0, s1, 0, .6, za, zb, "k")  # the thick frame
    b.box("concrete-trim", g, .7, L - .7, 0, .12, z2 - .35, z2 + .1, "k")
    out = t.limit_out(g, c, 4.8)
    deck = out - 2.6
    b.box("tile-pink", g, .3, L - .3, 0, deck, 0, z0, "kb")
    for n in range(8):
        b.box("tile-pink", g, .9, L - .9, deck + .325 * (7 - n), deck + .325 * (8 - n), 0, z0 * (n + 1) / 9, "kb")
    for s in (.95, L / 2, L - .95):
        b.slope_rail(g, s, deck, z0, out, 0)
    for s in (1.0, L * .36, L * .64, L - 1.0):
        b.cylinder("plaster-round", g.xy(s, deck - .5), .2, z0, 4.1, 14, top=False)
    b.box("plaster-porch", g, .2, L - .2, 0, deck, 4.1, 4.85, "k")
    sign(b, "paint-letters", g, "CHEMICAL ENGINEERING DEPARTMENT", 1.6, 4.27, .42, L - 2.3, d=deck)
    yard = [f.xy(0, -near), f.xy(L, -near), f.xy(L, -far), f.xy(0, -far)]
    yard = yard if geom.area(yard) > 0 else yard[::-1]
    b.polygon("paving-pavers", yard, .04)
    b.polygon("lawn-garden", geom.offset(yard, -1.5), .07)
    for d in (12.5, 18, 23.5):
        for s in (3.2, L - 3.2):
            q = f.xy(s + b.rng.uniform(-.4, .4), -d)
            b.cylinder("leaf-palm", q, .5, .07, .5, 7, r1=.75, top=False)
            b.cylinder("leaf-palm", q, .75, .5, 1.05, 7, r1=.25)
    return "low wings round a court and a framed entrance bay"


def food_engineering(t):
    """building-02: white tiled front to the garden with a tall grey top band, three rows of small square windows, four on each
    side of a deep glazed stair bay, and grey end slabs that stand a little forward."""
    t.levels = 3
    b = t.start(("#ebe5cb", "#84827e", "#84827e", "#3f3d3b"), 11.4, 1.8)
    b.colours |= FRAMES | {"tile-white": "#ebe5cb", "tile-grey": "#d9d6d0", "concrete-joint": "#d2ccb4"}
    i = facing(t, 33, 20)[0]

    def front(t, w, j, doors):
        c, half, slab = w.L / 2, 2.6, 1.7
        ops = [dict(s0=c - half, s1=c + half, z0=PLINTH + .8, z1=t.roof - .15, kind="plain", depth=1.5, fill="glass-window", reveal="tile-white")]
        n = 4 if t.lod < 2 else 3
        for a, e in ((slab, c - half), (c + half, w.L - slab)):
            for q in range(n):
                s = a + (e - a) * (q + .5) / n
                for z in t.floors:
                    ops.append(dict(s0=s - .62, s1=s + .62, z0=z + 1.0, z1=z + 2.25, depth=.2, cols=2))
                    b.sill(w, s - .62, s + .62, z + 1.0, "tile-white")
        b.wall("tile-white", w, 0, t.H, ops)
        g = w.out(-1.5)
        for q in range(1, 5):
            s = c - half + 2 * half * q / 5
            b.box("metal-dark", g, s - .03, s + .03, 0, .06, PLINTH + .8, t.roof - .15, "ktb")
        for z in t.floors[1:]:
            b.box("concrete-trim", w, c - half, c + half, -1.5, .1, z - .2, z, "klr")
            b.rail(w, c - half + .03, c + half - .03, -.05, z, .95, "metal-dark", bars=3)
        for q in range(7):  # wide marble step block
            b.box("tile-grey", w, c - half - 1.2, c + half + 1.2, -.02 if q < 6 else -1.45, 2.6 - .36 * q, (PLINTH + .8) * q / 7, (PLINTH + .8) * (q + 1) / 7, "kb")
        for s in (0, w.L - slab):
            b.box("concrete-trim", w, s, s + slab, 0, .4, 0, t.H + .1, "kb")
        b.box("concrete-trim", w, slab, w.L - slab, 0, .12, t.roof - .1, t.H - .14, "ktb")  # tall top band
        for z in [t.floors[0] + 1.17 * q for q in range(1, 8)]:  # thin tile lines
            for x0, x1 in ((slab, c - half), (c + half, w.L - slab)):
                b.box("concrete-joint", w, x0, x1, 0, .006, z - .012, z + .012, "klr")

    shell(t, spec(bay=3.4, ww=1.2, wh=1.25, sill=1.0, hood=None, band=False, wall="tile-white", porch="slab", ac=.08, vents=12, roof_ac=6, stairs=1, tanks=("lying", "lying"), walls={i: front}, no_porch=(i,)))
    for k, w in enumerate(edges(t.poly)):
        if k != i and w.L > 1:
            b.box("concrete-trim", w, 0, w.L, 0, .1, t.roof - .1, t.H - .14, "k")
    w = edges(t.poly)[i]
    b.free_box("concrete-back", w.xy(w.L / 2, -5.5), w.u, 4.5, 2.2, t.roof, t.H + 1.6)
    b.free_box("concrete-trim", w.xy(w.L / 2, -5.5), w.u, 4.65, 2.35, t.H + 1.6, t.H + 1.75, "")
    return "white tiled front under a tall grey band"


def polymer(t):
    """Low white-grey block of one main storey with a thin grey band; a taller white box at the road end with a leaning green
    glass wall in brown frames; a second white box on the roof; a green glass porch on the mosque side."""
    t.levels = 1
    b = t.start(("#e4e6e1", "#a9acab", "#1d6b47", "#1d4f3a"), 5.2, .7)
    b.colours |= FRAMES | {"glass-green-tall": "#1d6b47", "plaster-white": "#eceee9", "metal-frame": "#6a4c38"}
    i = t.front
    side = facing(t, -100, 15)[0]

    def front(t, w, _, doors):
        c, hb, out, top = w.L / 2, min(4.3, w.L / 2 - .4), .5, 9.0
        lean, z0, z1 = 1.3, PLINTH, top - .9  # the glass leans back towards the top
        b.wall("plaster-wall", w, 0, t.H, [])
        P = w.p

        def d(z):
            return out + lean * (1 - (z - z0) / (z1 - z0))
        b.face("glass-green-tall", P(c - hb, d(z0), z0), P(c + hb, d(z0), z0), P(c + hb, d(z1), z1), P(c - hb, d(z1), z1))
        for k in range(7):
            x = c - hb + 2 * hb * k / 6
            b.beam("metal-frame", P(x, d(z0) + .03, z0), P(x, d(z1) + .03, z1), .05, .05)
        for k in range(6):
            z = z0 + (z1 - z0) * k / 5
            b.box("metal-frame", w, c - hb, c + hb, d(z) - .02, d(z) + .07, z - .04, z + .04, "k")
        for x, s in ((c - hb - .35, 0), (c + hb, 1)):  # white cheeks beside the glass
            q = [(d(0) + .1, 0), (d(z1) + .1, z1), (d(z1) + .1, top), (-6, top), (-6, 0)]
            for y, flip in ((x, 1), (x + .35, 0)):
                pts = [P(y, a, z) for a, z in q]
                b.face("plaster-white", *(pts if not flip else pts[::-1]))
            b.face("plaster-white", P(x, d(0) + .1, 0), P(x + .35, d(0) + .1, 0), P(x + .35, d(z1) + .1, z1), P(x, d(z1) + .1, z1))
        b.box("plaster-white", w, c - hb - .35, c + hb + .35, -6, out + .1, z1, top, "")
        b.box("plaster-white", w, c - hb - .35, c + hb + .35, -6, -5.8, t.roof, z1, "ftb")
        b.box("concrete-trim", w, c - hb - .45, c + hb + .45, -6.1, out + .22, top, top + .15, "")
        door_leaves(b, w, c - 1.9, c + 1.9, PLINTH, 2.75, d(PLINTH) + .04, 4)
        b.box("concrete-trim", w, c - 2.2, c + 2.2, d(2.9) - .1, d(PLINTH) + .8, 2.95, 3.1, "k")
        b.box("tile-blue", w, c - 2.0, c + 2.0, d(PLINTH) + .7, d(PLINTH) + .8, 3.1, 3.6, "")  # the app writes the name
        reach = t.limit_out(w, c, 4.4)
        for k in range(5):
            b.box("paving-steps", w, c - hb + .3, c + hb - .3, d(0), reach - .36 * k, PLINTH * k / 5, PLINTH * (k + 1) / 5, "kb")
        t.taken.append((w.xy(c, -3), 5.5))

    shell(t, spec(bay=3.4, ww=1.8, sill=.95, wh=1.6, hood=None, band=False, porch="slab", ac=.12, vents=14, tanks=("lying", "lying", "box"), stairs=0, roof_ac=6, walls={i: front}, no_porch=(i,)))
    e = edges(t.poly)
    for k, w in enumerate(e):
        if k != i:
            b.box("concrete-trim", w, 0, w.L, 0, .08, t.roof - .32, t.roof - .1, "k")
    c = e[i].xy(e[i].L / 2, -19)
    c = min((q for q in geom.grid(t.poly, 1.5) if geom.rect_fits(t.poly, q, e[i].u, 4, 3, .8)), key=lambda q: math.dist(q, c))
    b.free_box("plaster-white", c, e[i].u, 4, 3, t.roof, 8.4)
    b.free_box("concrete-trim", c, e[i].u, 4.1, 3.1, 8.4, 8.55, "")
    w = e[side]
    s, d = w.L * .5, 2.2
    for q in (0, 1):  # green glass porch
        x = s - 1.8 + 3.6 * q
        b.box("glass-green-tall", w, x - .03, x + .03, .02, d, PLINTH, 3.0, "tbk")
        b.box("metal-frame", w, x - .06, x + .06, d - .1, d + .02, PLINTH, 3.1, "b")
    b.box("glass-green-tall", w, s - 1.8, s + 1.8, d - .06, d, PLINTH, 3.0, "tb")
    door_leaves(b, w, s - 1.8, s + 1.8, PLINTH, 3.0, d + .02, 4)
    b.box("plaster-white", w, s - 2.1, s + 2.1, 0, d + .35, 3.05, 3.3, "k")
    for k in range(3):
        b.box("tile-white", w, s - 2.1, s + 2.1, 0, d + 1.1 - .36 * k, PLINTH * k / 3, PLINTH * (k + 1) / 3, "kb")
    return "low white block with a leaning green glass wall"


def yard_block(t):
    """building-21: cream-yellow, two tall storeys. Upright piers towards the south-west yard, wide shuttered or blank bays below,
    small paired windows above; a big dark window under a blank wall at the avenue end; an upper box at the north-west end."""
    b = t.start(("#d6c69c", "#c2b189", "#e8e6dd", "#44443f"), 8.4)
    yard = [i for i in facing(t, -148, 8, 15) if i not in ()]
    order = sorted(yard, key=lambda i: edges(t.poly)[i].a[0])
    big = facing(t, -90, 8, 25)[:1]

    def bays_(t, w, i, doors):
        ops, at = [*doors], parts.bays(w, .8, .8, 4.0 * t.scale)
        step = at[1] - at[0] if len(at) > 1 else 4.0
        for n, s in enumerate(at):
            if not (doors and t.cut[0] < s + 1.4 and s - 1.4 < t.cut[1]) and n % 3 != 1:
                ops.append(dict(s0=s - 1.35, s1=s + 1.35, z0=.15, z1=3.1, kind="shutter", fill="metal-dark" if n % 2 else "metal-frame", depth=.25))
            for o in (-.55, .55):
                ops.append(dict(s0=s + o - .4, s1=s + o + .4, z0=t.floors[1] + 1.3, z1=t.floors[1] + 2.3, depth=.2, cols=1))
            b.sill(w, s - .95, s + .95, t.floors[1] + 1.3)
        b.wall("plaster-wall", w, 0, t.H, ops)
        for s in [at[0] - step / 2, *(s + step / 2 for s in at)]:
            if .2 < s < w.L - .2:
                b.box("concrete-trim", w, s - .2, s + .2, 0, .3, PLINTH + 3.3 if doors and t.cut[0] < s < t.cut[1] else 0, t.roof, "kb")

    def end(t, w, i, doors):
        c = w.L / 2
        b.wall("plaster-wall", w, 0, t.H, [*doors, dict(s0=c - 2.6, s1=c + 2.6, z0=.9, z1=3.2, cols=4, rows=2, depth=.3)])
        b.box("concrete-trim", w, c - 2.8, c + 2.8, 0, .5, 3.3, 3.42, "k")
    e = edges(t.poly)
    walls = dict.fromkeys(yard, bays_) | dict.fromkeys(big, end)
    nw = e[order[0]] if order else e[0]
    q = min((q for q in geom.grid(t.poly, 1.0) if geom.rect_fits(t.poly, q, nw.u, 3.4, 2.6, .5)), key=lambda q: math.dist(q, nw.a), default=None)
    if q:
        t.taken.append((q, 4.4))
    shell(t, spec(bay=3.6, ww=1.4, wh=1.2, sill=1.1, hood="flat", hood_out=.4, band="roof", porch="slab", ac=.12, vents=6, tanks=("lying",), walls=walls))
    if q:
        b.free_box("plaster-wall", q, nw.u, 3.4, 2.6, t.roof, t.roof + 3.4)
        b.free_box("concrete-trim", q, nw.u, 3.55, 2.75, t.roof + 3.4, t.roof + 3.55, "")
    return "cream block with piers and shuttered bays"


def lane_block(t):
    """building-50 and building-37: low cream blocks on the boundary lane under one thick pale roof band. building-50 has high
    square openings and three benches at the end, pilasters, a dark doorway and AC units on the lane side."""
    first = t.id == "building-50"
    b = t.start(("#cfc5ae", "#dcd8cc", "#a79c86", "#3a3c3a"), 4.0)
    b.colours |= {"roof-flat": "#dcd8cc"}
    lane = facing(t, -145, 3)[0]
    ends = facing(t, 125, 2)[:1]

    def side(t, w, i, doors):
        ops, at = [*doors], parts.bays(w, .6, .6, 3.0)
        clear = [s for s in at if not (doors and t.cut[0] < s + .7 and s - .7 < t.cut[1])]
        for n, s in enumerate(clear):
            if first and n == 0:
                ops.append(dict(s0=s - .55, s1=s + .55, z0=.1, z1=2.4, kind="plain", depth=.7, fill=DARK))
            else:
                ops.append(dict(s0=s - .5, s1=s + .5, z0=1.5, z1=2.4, depth=.18, grille="bars"))
                if first or n == 1:
                    b.ac(w, s, .35)
        b.wall("plaster-wall", w, 0, t.H, ops)
        if first:
            for s in (.2, *((x + y) / 2 for x, y in zip(at, at[1:])), w.L - .2):
                if doors and t.cut[0] < s < t.cut[1]:
                    continue
                b.box("plaster-wall", w, s - .16, s + .16, 0, .2, 0, t.roof - .2, "kb")

    def end(t, w, i, doors):
        ops = [dict(s0=w.L * k - .22, s1=w.L * k + .22, z0=2.35, z1=2.8, kind="plain", depth=.3, fill=DARK) for k in (.2, .5, .8)]
        b.wall("plaster-wall", w, 0, t.H, [*doors, *ops])
        for k in (.2, .5, .8):
            s, h = w.L * k, min(.55, w.L * .13)
            b.box("concrete-raw", w, s - h, s + h, .08, .5, .36, .45, "")
            for x in (-h + .06, h - .16):
                b.box("concrete-raw", w, s + x, s + x + .1, .12, .46, 0, .36, "tb")
    shell(t, spec(bay=3.2, ww=1.0, wh=.9, sill=1.2, hood=None, band=False, porch="small", stairs=0, vents=2, tanks=(), roof_ac=1, ac=.1,
                  walls={lane: side} | (dict.fromkeys(ends, end) if first else {})))
    b.ring("concrete-trim", t.poly, -.02, .3, t.roof - .2, t.H + .1, "k")
    return "low cream block under a thick pale roof band"


def court_cabin(t):
    """building-30: long low pale cream cabin with a flat roof and a few small dark windows."""
    b = t.start(("#d3cebf", "#b9b3a4", "#b9b3a4", "#4a4d4f"), 3.5)
    shell(t, spec(bay=6.2, ww=1.1, wh=.8, sill=1.3, hood=None, band=False, porch="small", stairs=0, vents=2, tanks=(), roof_ac=0, ac=.12))
    return "long low cabin"


def canteen_room(t):
    """girls-common-room-2: low cream-yellow block with a plain flat roof edge. On the yard side a blank wall with a blue board
    and a round vent stands over a platform with two steps; a white part with large brown-framed windows joins it on the right."""
    b = t.start(("#e3d7ac", "#cbbf98", "#cbbf98", "#4b4240"), 4.3)
    b.colours |= FRAMES | {"plaster-white": "#e6e7e4", "paint-blue": "#3f5fae", "plaster-side": "#ece6d2"}
    i = t.front

    def yard(t, w, j, doors):
        m = w.L * .58
        d = doors[0] if doors else None
        ops = [*doors]
        b.wall("plaster-wall", w, 0, t.H, ops + [dict(s0=x - 1.1, s1=x + 1.1, z0=1.0, z1=2.8, depth=.2, cols=3) for x in (m + (w.L - m) * .27, m + (w.L - m) * .73)
                                                if not (d and t.cut[0] < x + 1.2 and x - 1.2 < t.cut[1])])
        white = [(m, w.L)]
        for x in (m + (w.L - m) * .27, m + (w.L - m) * .73):  # white paint round the windows
            white = facade.cut(m, w.L, [(x - 1.1, x + 1.1), *([(d["s0"], d["s1"])] if d else [])]) if x == m + (w.L - m) * .27 else [q for a, c in white for q in facade.cut(a, c, [(x - 1.1, x + 1.1)])]
        for a, c in white:
            b.box("plaster-white", w, a, c, 0, .03, .35, t.H - .16, "k")
        for x in (m + (w.L - m) * .27, m + (w.L - m) * .73):
            if not (d and t.cut[0] < x + 1.2 and x - 1.2 < t.cut[1]):
                b.box("plaster-white", w, x - 1.1, x + 1.1, 0, .03, .35, 1.0, "k")
                b.box("plaster-white", w, x - 1.1, x + 1.1, 0, .03, 2.8, t.H - .16, "k")
        s = max(1.9, min(m - 2.2, (d["s0"] - 2.6) if d and d["s0"] < m else m / 2))
        b.box("plaster-side", w, s - 1.15, s + 1.15, 0, .03, .36, 2.62, "kb")  # closed pale leaf under the board
        b.box("paint-blue", w, s - .95, s + .95, 0, .07, 2.74, 3.6, "k")
        for text, z, big in (("G.C.R", 3.21, .28), ("CANTEEN", 2.82, .28)):
            wide = 1.1 if text == "G.C.R" else 1.5
            sign(b, "paint-white", w, text, s - wide / 2, z, big, fit=wide, d=.07, out=.015, stroke=.055)
        for k in range(2):
            b.box("concrete-raw", w, s - 1.7, s + 1.7, 0, 1.0 - .4 * k, .18 * k, .18 * (k + 1), "kb")
        x = s + 1.75
        b.box("concrete-trim", w, x - .2, x + .2, 0, .05, 2.8, 3.2, "k")
        b.face(DARK, *(w.p(x + .15 * math.cos(math.pi * q / 5), .06, 3.0 + .15 * math.sin(math.pi * q / 5)) for q in range(10)))
        for x in (.35, .55):
            b.downpipe(w, x, t.roof)
        b.box("metal-white", w, m + .15, m + .6, .03, .22, 1.2, 1.9, "k")  # electric box

    shell(t, spec(bay=3.8, ww=1.5, wh=1.1, sill=1.2, hood=None, band=False, porch="small", stairs=0, vents=3, tanks=("lying",), roof_ac=1, ac=.12, walls={i: yard}))
    return "cream block with a canteen board and a white part"


def academic_block(t):
    """petroleum-2, the Capt. Naseem-ul-Haque block. Road face: cream with thin grooves, a thick parapet with two small lamps, the
    left part blank for the name, a grey-brown strip of grilled windows right of it. South-west recess: the Physics front with open
    balconies, a dark entrance passage with a grille gate and a one-storey projection. Road arm: close bays between concrete fins."""
    b = t.start(("#eadfc3", "#8f867d", "#8f867d", "#4a463f"))
    b.colours |= {"concrete-joint": "#cfc4a8"}
    f, e = t.front, edges(t.poly)
    west = sorted((i for i in facing(t, -148, 5) if i not in t.tags), key=lambda i: e[i].a[1])
    arm, physics = west[0], west[-1]
    blank = (physics + 1) % len(e)

    def road(t, w, i, doors):
        s = w.L / 2 if abs(w.L / 2 - t.doors[f][0]) > 4 else t.doors[f][0]
        low = PLINTH + 3.4
        ops = [*doors, *(dict(s0=s - 1.05, s1=s + 1.05, z0=z + .85, z1=z + 2.5, cols=2, rows=2, depth=.3, frame="metal-dark", reveal="concrete-trim", grille="bars") for z in t.floors[1:])]
        b.wall("plaster-wall", w, 0, t.H, ops)
        for x0, x1 in ((s - 1.6, s - 1.05), (s + 1.05, s + 1.6)):
            b.box("concrete-trim", w, x0, x1, 0, .16, low, t.roof - .1, "kb")
        z = low
        for a in t.floors[1:]:
            b.box("concrete-trim", w, s - 1.05, s + 1.05, 0, .16, z, a + .85, "klr")
            z = a + 2.5
        b.box("concrete-trim", w, s - 1.05, s + 1.05, 0, .16, z, t.roof - .1, "klr")
        for k in range(1, 11):  # thin grooves
            z = PLINTH + (t.roof - PLINTH) * k / 11
            for x0, x1 in ((0, s - 1.6), (s + 1.6, w.L)):
                if z > low or not (x0 < t.cut[1] and t.cut[0] < x1):
                    b.box("concrete-joint", w, x0, x1, 0, .006, z - .014, z + .014, "klr")
        b.box("concrete-trim", w, 0, w.L, 0, .2, t.roof - .35, t.H - .14, "k")
        for x in (.5, 1.3):  # two small lamps
            b.cylinder("metal-white", w.xy(x, .1), .13, t.H, t.H + .26, 8)
        facade.drains(b, w, [.4, w.L - .4], t.roof)

    def yard(t, w, i, doors):
        L = w.L
        door, step = (L * .5, L * .5 + 1.7), L * .69
        ops = [dict(s0=s - .5, s1=s + .5, z0=PLINTH + 1.0, z1=PLINTH + 2.0, depth=.18) for s in (L * .14, L * .34)]
        ops.append(dict(s0=door[0], s1=door[1], z0=PLINTH, z1=3.0, kind="plain", depth=1.3, fill=DARK, reveal="plaster-wall"))
        spans = [(.5, L * .32), (L * .36, L * .64), (L * .68, L - .5)]
        for n, z in enumerate(t.floors[1:]):
            for k, (a, c) in enumerate(spans):  # open dark balconies
                ops.append(dict(s0=a, s1=c, z0=z + .05, z1=z + 2.75, kind="plain", depth=1.4, fill=DARK, reveal="plaster-wall"))
                if k == 1 and n == 0:  # one bulges forward with a solid front
                    q = [w.xy(a - .1), w.xy(a + .3, .75), w.xy(c - .3, .75), w.xy(c + .1)]
                    b.prism("plaster-wall", q if geom.area(q) > 0 else q[::-1], z - .2, z + 1.0, bottom=True)
                else:
                    b.rail(w, a + .02, c - .02, -.08, z + .05, .95, "metal-pipe", bars=4)
        b.wall("plaster-wall", w, 0, t.H, [*doors, *ops])
        for s in (L * .14, L * .34):
            b.hood(w, s - .7, s + .7, PLINTH + 2.15, .4, .1)
            b.sill(w, s - .5, s + .5, PLINTH + 1.0)
        b.lattice(w, door[0], door[0] + .7, PLINTH, 3.0, .03, .3, "metal-dark", .02)
        parts.steps(b, "paving-steps", w, door[0] - .3, door[1] + .1, .7, PLINTH)
        q = [w.xy(step), w.xy(L), w.xy(L, 1.6), w.xy(step, 1.6)]
        q = q if geom.area(q) > 0 else q[::-1]
        b.prism("plaster-wall", q, 0, 3.3, "roof-flat")
        g = w.out(1.6)
        m = (step + L) / 2
        for s in (m - .75, m + .75):
            b.box("glass-window", g, s - .35, s + .35, 0, .02, 1.5, 2.2, "kb")
            parts.surround(b, "metal-frame", g, s - .35, s + .35, 1.5, 2.2, .07, .05)
        b.rail(g, step, L, -.06, 3.3, .9, "metal-pipe", bars=4)

    def fins(t, w, i, doors):
        gap = 2.3 * t.scale
        at = parts.bays(w, .4, .4, gap)
        gap = at[1] - at[0] if len(at) > 1 else gap
        facade.window_wall(b, w, "plaster-wall", 0, t.H, t.floors, at, gap - .75, .95, 1.5, doors, None, ac=.08)
        for z in t.floors:
            for s in [at[0] - gap / 2, *(s + gap / 2 for s in at)]:  # sloping side fins
                P, z0, z1 = w.p, z + .7, z + 2.75
                for x, turn in ((s - .06, 1), (s + .06, 0)):
                    q = [P(x, 0, z0), P(x, .15, z0), P(x, .7, z1), P(x, 0, z1)]
                    b.face("concrete-trim", *(q if turn else q[::-1]))
                b.face("concrete-trim", P(s - .06, .15, z0), P(s + .06, .15, z0), P(s + .06, .7, z1), P(s - .06, .7, z1))
            b.box("plaster-white" if z == t.floors[0] else "concrete-trim", w, at[0] - gap / 2 - .06, at[-1] + gap / 2 + .06, 0, .75, z + 2.75, z + 2.87, "k")
        bands(t, w)

    def plain(t, w, i, doors):
        b.wall("plaster-wall", w, 0, t.H, doors)
    if t.lod < 3:  # white stair box on the roof, behind the front
        w = e[f]
        i = max((k for k in range(len(e)) if k not in t.tags), key=lambda k: e[k].n[1] * min(e[k].L, 11))
        c = e[i].xy(e[i].L / 2, -3)
        b.free_box("plaster-white", c, w.u, 1.9, 1.4, t.roof, t.roof + 2.6)
        b.free_box("concrete-trim", c, w.u, 2.05, 1.55, t.roof + 2.6, t.roof + 2.75, "")
        t.taken.append((c, 2.6))
    shell(t, spec(bay=3.2, ww=1.6, hood="flat", band="roof", porch="portal", stairs=0, ac=.2, vents=7, walls={f: road, blank: plain, arm: fins, physics: yard}))
    return "cream with a dark strip, a Physics front with balconies and a finned arm"


def automotive(t):
    """Two storeys, and in the lawn corner a one-storey curved wing on round columns with a deep plain roof band and a green glazed
    door. Right of it three storeys with an open corner balcony and a taller stair tower."""
    b = t.start(("#e6d7ab", "#cdbd94", "#cdbd94", "#2f4a3c"))
    b.colours |= {"glass-green-tall": "#2f4a3c", "paint-blue": "#4a78a8"}
    e, n = edges(t.poly), len(t.poly)
    v = min((k for k in range(n) if geom.interior_angle(t.poly, k) > math.pi + .5), key=lambda k: math.dist(t.poly[k], (-13.4, 76.4)))
    a, c = e[v - 1], e[v]
    V, R, top, z0 = t.poly[v], min(9.0, a.L - 4, c.L - 3.2), 4.4, 3.3
    C = tuple(V[k] + R * (a.n[k] + c.n[k]) for k in (0, 1))

    def arc(r, m=12):
        return [tuple(C[k] - r * (math.cos(q) * a.n[k] + math.sin(q) * c.n[k]) for k in (0, 1)) for q in (math.pi / 2 * j / m for j in range(m + 1))]
    # Third storey, balcony and tower beside the curve
    r = e[(v + 1) % n]
    d0, h3 = R + .3, t.roof + 3.5
    wide = min(8.5, r.L - .3)
    q = [c.xy(d0 - 3.5), c.xy(c.L), r.xy(wide), r.xy(wide, d0 - 3.5 - c.L)]
    q = q if geom.area(q) > 0 else q[::-1]
    mid = (sum(x[0] for x in q) / 4, sum(x[1] for x in q) / 4)
    t.taken.append((mid, 6.5))
    shell(t, spec(bay=3.4, ww=1.9, hood="flat", hood_out=.45, porch="slab", solar=5, vents=7, ac=.2))
    for w in edges(q):
        at = parts.bays(w, .9, .9, 2.9)
        facade.window_wall(b, w, "plaster-wall", t.roof, h3 + .6, [t.roof], at, 1.5, 1.0, 1.4, [], "flat", hood_out=.45, ac=0)
    facade.flat_roof(b, "plaster-wall", q, h3, h3 + .6)
    s = wide - 1.6  # stair tower with four small square windows
    b.free_box("plaster-wall", r.xy(s, -1.75), r.u, 1.7, 1.6, h3, h3 + 3.6)
    b.free_box("concrete-trim", r.xy(s, -1.75), r.u, 1.8, 1.7, h3 + 3.6, h3 + 3.75, "")
    g = r.out(-.15)
    for k in range(4):
        x = s - 1.15 + .77 * k
        b.box("glass-window", g, x - .22, x + .22, 0, .02, h3 + 2.4, h3 + 2.84, "kb")
        parts.surround(b, "concrete-trim", g, x - .22, x + .22, h3 + 2.4, h3 + 2.84, .08, .05)
    P = t.poly[(v + 1) % n]  # open corner balcony

    def off(x, y):
        return (P[0] + c.n[0] * x + r.n[0] * y, P[1] + c.n[1] * x + r.n[1] * y)
    for z in (t.floors[1], t.roof):
        s = [off(-2.6, 0), P, off(0, -2.6), off(1.2, -2.6), off(1.2, 1.2), off(-2.6, 1.2)]
        s = s if geom.area(s) > 0 else s[::-1]
        b.prism("concrete-trim", s, z - .2, z, bottom=True)
        for m in (Wall(off(1.2, -2.6), off(1.2, 1.2)), Wall(off(1.2, 1.2), off(-2.6, 1.2))):
            b.box("plaster-wall", m, 0, m.L, -.12, 0, z, z + .95, "")
    b.cylinder("plaster-round", off(.95, .95), .17, 0, t.roof - .2, 12, top=False)
    # Curved wing
    wall, cols, edge = arc(R + 1.5), arc(R - .1, 8), arc(R - .5)
    m = len(wall) // 2
    for k, (x, y) in enumerate(zip(wall, wall[1:])):
        w = Wall(x, y)
        ops = []
        if k in (m - 1, m):
            ops = [dict(s0=.03 if k == m else w.L - 1.0, s1=1.0 if k == m else w.L - .03, z0=PLINTH, z1=2.8, kind="door", fill="glass-green-tall", cols=1, depth=.1)]
        elif 2 < k < 10:
            ops = [dict(s0=.12, s1=w.L - .12, z0=1.3, z1=2.6, depth=.15, cols=1)]
        b.wall("plaster-wall", w, 0, z0, ops)
        if k == m + 1:
            b.box("tile-red", w, .2, w.L - .2, 0, .04, 1.0, 1.0 + w.L - .4, "k")  # square poster
    floor = [*arc(R - .25), V]
    b.prism("tile-white", floor if geom.area(floor) > 0 else floor[::-1], 0, PLINTH)
    deck = [*edge, V]
    b.prism("plaster-wall", deck if geom.area(deck) > 0 else deck[::-1], z0, top, "roof-flat", bottom=True)
    for x in cols[1:-1]:
        b.cylinder("plaster-round", x, .16, PLINTH, z0, 12, top=False)
    x, y = edge[m - 1], edge[m + 1]
    g = Wall(x, y)
    for k in range(4):
        b.box("tile-white", g, -.1, g.L + .1, -.5, 1.25 - .32 * k, PLINTH * k / 4, PLINTH * (k + 1) / 4, "kb")
    for k in (-1, 1):  # blue tanks on the low roof
        x = (V[0] + (a.n[0] + c.n[0]) * 1.2 + a.u[0] * k * .9, V[1] + (a.n[1] + c.n[1]) * 1.2 + a.u[1] * k * .9)
        b.cylinder("paint-blue", x, .5, top, top + 1.15, 12)
    return "curved low wing on round columns, balcony corner and stair tower"


CLOSER = {"chemical": chemical, "building-02": food_engineering, "polymer": polymer, "building-21": yard_block, "building-50": lane_block, "building-37": lane_block,
          "building-30": court_cabin, "girls-common-room-2": canteen_room,
          "petroleum-2": academic_block, "automotive": automotive}
