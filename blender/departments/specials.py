"""Buildings with a shape of their own. Each function gets a Site (block.py) and fills its House."""
import math

import facade
import geom
import parts
from block import PLINTH, shell
from builder import Wall, edges
from facade import cut
from specs import spec


class Plan:
    """Local plan of one footprint edge: s runs along it, y goes into the building."""

    def __init__(self, a, b):
        self.w = Wall(a, b)
        self.L = self.w.L

    def pt(self, s, y):
        return self.w.xy(s, -y)

    def poly(self, *pts):
        return [self.pt(*q) for q in pts]

    def rect(self, s0, s1, y0, y1):
        return self.poly((s0, y0), (s1, y0), (s1, y1), (s0, y1))


def edge_plan(t, i):
    p = t.poly
    return Plan(p[i], p[(i + 1) % len(p)])


# --- laboratories under barrel vaults ---------------------------------------------------------------
def vault_labs(t):
    """A row of low concrete barrel vaults, each with a curved white end gable; a long flat eave; a covered walk on
    slim square posts at the end that faces the plaza or the parking street."""
    colours = t.seen_colours()
    b = t.start(colours, 4.4)
    p = t.poly
    # The covered walk stands at the short end that is furthest south.
    ends = sorted(range(4), key=lambda i: math.dist(p[i], p[(i + 1) % 4]))[:2]
    end = min(ends, key=lambda i: p[i][1] + p[(i + 1) % 4][1])
    pl = edge_plan(t, (end + 1) % 4)  # starts at the covered walk and runs along one long side
    L, D = pl.L, math.dist(p[end], p[(end + 1) % 4])
    e, walk, spring = .5, 3.4, 3.45
    a0, a1 = walk + .2, L - .45
    n = max(3, round((a1 - a0) / 7.7))
    bw = (a1 - a0) / n
    rise = bw * .27
    long = [Wall(pl.pt(0, e), pl.pt(L, e)), Wall(pl.pt(L, D - e), pl.pt(0, D - e))]
    w0, deep = long[0], D - 2 * e
    new = {k for k in range(n) if b.rng.random() < .35}
    trim, wall = "concrete-trim", "plaster-wall"
    for k in range(n):
        x0, x1 = a0 + k * bw + .2, a0 + (k + 1) * bw - .2
        mat = "roof-new" if k in new else "roof-old"
        ribs = (9 if t.lod < 1 else 5) if k in new else 0
        arch = b.vault(w0, x0, x1, -deep, 0, spring + .25, rise, mat, ribs=ribs, over=.4, seg=12 if t.lod < 2 else 8)
        small = .5  # the glazed part of the gable; the rest is white
        light = ("glass-window", small)
        b.gable("plaster-white", w0, 0, arch, spring + .25, True, light)
        b.gable("plaster-white", w0, -deep, arch, spring + .25, False, light)
        # Bars of the clerestory.
        c, half = (x0 + x1) / 2, (x1 - x0) / 2
        for j in range(-2, 3):
            s = c + j * half * small / 3
            h = spring + .25 + small * math.sqrt(max(0, 1 - (j / 3) ** 2)) * rise * .97
            b.box("plaster-white", w0, s - .035, s + .035, 0, .07, spring + .27, h, "ktb")
            b.box("plaster-white", w0, s - .035, s + .035, -deep - .07, -deep, spring + .27, h, "ftb")
    for k in range(n + 1):  # gutters in the valleys, and the beam ends that carry them
        s = a0 + k * bw
        b.box(trim, w0, s - .24, s + .24, -deep - .55, .55, spring + .02, spring + .36, "")
    # Long sides: piers under every valley, wide windows with steel bars, a few shutters and doors.
    for side, w in enumerate(long):
        ops = []
        flip = (lambda s: s) if side == 0 else (lambda s, w=w: w.L - s)
        i = (end + 1 if side == 0 else end + 3) % 4
        near = [flip(s) if side else s for s in t.doors.get(i, [])]
        near = [s if side == 0 else flip(s) for s in t.doors.get(i, [])]
        for k in range(n):
            c = flip(a0 + (k + .5) * bw)
            has_door = any(abs(s - c) <= bw / 2 for s in near)
            shutter = not has_door and b.rng.random() < .14
            if has_door or shutter:
                half = 1.0 if has_door else 1.5
                ops.append(dict(s0=c - half, s1=c + half, z0=.12, z1=2.75 if has_door else 3.0, kind="door" if has_door else "shutter",
                                fill="wood-door" if has_door else "metal-dark", depth=.25, cols=2, reveal=wall))
                b.ramp(w, c - half - .1, c + half + .1, 0, .48, .12)
                spots = [c - bw * .32, c + bw * .32]
                ww = min(1.5, bw * .36 - half * .3)
            else:
                spots, ww = [c - bw * .23, c + bw * .23], bw * .37
            for s in spots:
                if t.blocked(w, s - ww / 2, s + ww / 2, 1.0):
                    continue
                ops.append(dict(s0=s - ww / 2, s1=s + ww / 2, z0=1.05, z1=2.75, depth=.22, ajar=b.rng.random() < .25,
                                grille="bars" if t.lod < 2 and b.rng.random() < .6 else None))
                b.sill(w, s - ww / 2, s + ww / 2, 1.05)
                if b.rng.random() < .16:
                    b.ac(w, s + .2, .42)
        b.wall(wall, w, 0, spring + .26, ops)
        b.box("concrete-dark", w, 0, w.L, 0, .05, 0, .3, "kb")
        b.box(trim, w, walk if side == 0 else 0, w.L if side == 0 else w.L - walk, 0, .85, 2.98, 3.12, "k")  # the long eave
        for k in range(n + 1):
            s = flip(a0 + k * bw)
            b.box(trim, w, s - .2, s + .2, 0, .3, 0, spring + .02, "kb")
            if k % 2 == 1:
                b.downpipe(w, s + .34, spring - .1, d=.02)
        if t.lod < 1:
            b.conduit(w, flip(a0) if side == 0 else flip(a1), flip(a1) if side == 0 else flip(a0), 2.9)
    # Far end: plain wall with a beam.
    far = Wall(pl.pt(L - .02, e), pl.pt(L - .02, D - e))
    b.wall(wall, far, 0, spring + .26, [dict(s0=s - .9, s1=s + .9, z0=1.2, z1=2.6, depth=.2, grille="bars") for s in parts.bays(far, 1, 1, 4.2)]
           if not t.blocked(far, 1, far.L - 1, 1) else [])
    b.box(trim, far, 0, far.L, -.4, .02, spring - .1, spring + .36, "")
    # Covered walk.
    f = Wall(pl.pt(.45, D - .3), pl.pt(.45, .3))
    inner = Wall(pl.pt(walk, D - e), pl.pt(walk, e))
    s0 = next((s for s in t.doors.get(end, [])), inner.L / 2)
    s0 = max(2, min(inner.L - 2, s0))
    ops = [dict(s0=s0 - 1.1, s1=s0 + 1.1, z0=.2, z1=2.75, kind="door", fill="wood-door", cols=2, depth=.2)]
    for s in parts.bays(inner, .8, .8, 3.0):
        if abs(s - s0) > 2.4:
            ops.append(dict(s0=s - .95, s1=s + .95, z0=1.1, z1=2.6, depth=.2, grille="bars"))
        elif abs(s - s0) > 1.3 and abs(s - s0) < 2.4:
            b.box("paint-board", inner, s - .15, s + .75, 0, .05, 1.2, 2.2, "k")
    b.wall("plaster-inside", inner, 0, 3.2, ops)
    b.box("paving-steps", f, 0, f.L, .45 - walk, .1, 0, .2, "kb")
    m = max(3, round(f.L / 3.1))
    for k in range(m + 1):
        s = .15 + (f.L - .3) * k / m
        b.box(trim, f, s - .13, s + .13, -.32, -.06, .2, 3.0, "tb")
    b.box("roof-old", f, -.1, f.L + .1, .45 - walk - .1, .2, 3.2, 3.36, "fklr")
    b.box("plaster-inside", f, 0, f.L, .45 - walk, 0, 3.0, 3.1, "tfklr")
    b.box("concrete-beam", f, -.12, f.L + .12, -.35, .12, 2.95, 3.85, "")  # deep stained beam; the app writes the name
    for s, x in ((-.12, .13), (f.L - .01, f.L + .12)):
        b.box("concrete-beam", f, s, x, .45 - walk, -.35, 2.95, 3.6, "k")
    b.box(trim, f, -.16, f.L + .16, -.4, .17, 3.85, 3.93, "")
    return "barrel vaults"


# --- CIS labs with the STEM Center ---------------------------------------------------------------------
def cis_labs(t):
    """West end: bright green front with tall white fins over a white-framed, recessed ground floor. Behind it, the
    longer cream-grey block with two rows of windows and a slanting line of solar panels."""
    wall, trim, accent, window = t.seen_colours()
    b = t.start((wall, trim, accent, window), 8.0)
    b.colours |= {"paint-green": wall, "paint-pale-green": accent, "plaster-back": "#cfcabd", "plaster-white": trim, "concrete-back": "#b5afa3"}
    p, W = t.poly, 17.0
    pl = edge_plan(t, 5)  # the west end, 5 -> 0
    L = pl.L
    q4 = edge_plan(t, 4)
    q0 = edge_plan(t, 0)
    cut4, cut0 = q4.pt(q4.L - W, 0), q0.pt(W, 0)
    stem, back = [cut4, p[5], p[0], cut0], [cut4, cut0, p[1], p[2], p[3], p[4]]
    # Longer block behind.
    keep, doors0 = t.poly, t.doors
    t.poly = back
    t.doors = {}
    for i, ss in doors0.items():
        for s in ss:
            q = Wall(p[i], p[(i + 1) % 6]).xy(s)
            k, x = geom.nearest_edge(back, q)
            t.doors.setdefault(k, []).append(x)
    shell(t, spec(wall="plaster-back", bay=3.3, ww=1.8, hood="flat", band=True, porch="slab", ac=.25, vents=9, tanks=("lying", "box"), solar=0,
                  walls={0: lambda t, w, i, d: b.wall("plaster-back", w, t.roof - .2, t.H)}), roof=False)
    facade.flat_roof(b, "plaster-back", back, t.roof, t.H, "concrete-back")
    u, m = geom.main_dir(back), ((cut0[0] + p[3][0]) / 2, (cut0[1] + p[3][1]) / 2)
    turn = math.radians(28)
    v = (u[0] * math.cos(turn) - u[1] * math.sin(turn), u[0] * math.sin(turn) + u[1] * math.cos(turn))
    taken = []
    for k in (-1, 0, 1):
        q = (m[0] + v[0] * 8.6 * k, m[1] + v[1] * 8.6 * k)
        if geom.rect_fits(back, q, v, 4, 1.2, .5):
            b.solar_row(q, v, t.roof, 7)
            taken.append((q, 4.2))
    facade.clutter(b, back, t.roof, 1, ("lying", "box"), 9, 4, 0, "plaster-back", taken=taken)
    t.poly, t.doors = keep, doors0
    # STEM Center.
    H, z1 = 9.2, 3.75
    roof = H - .7
    f = pl.w
    door = L / 2
    b.wall("paint-green", f, z1, H)
    n = round((L - .5) / .62)
    for k in range(n + 1):  # tall white fins over the whole upper part
        s = .25 + (L - .5) * k / n
        b.box("plaster-white", f, s - .05, s + .05, 0, .5, z1 + .1, H - .25, "kb")
    b.box("plaster-white", f, 0, L, 0, .55, H - .25, H + .02, "k")
    b.box("plaster-white", f, -.02, L + .02, 0, .6, z1 - .42, z1 + .1, "k")
    r = -2.7  # white-framed recess with dark glass, white panels, and a ramp inside it
    for s0, s1 in ((0, .45), (L - .45, L)):
        b.box("plaster-white", f, s0, s1, r, .3, 0, z1 - .42, "ktb")
    b.box("plaster-inside", f, .45, L - .45, r, 0, z1 - .45, z1 - .42, "tfklr")
    g = Wall(f.xy(.45, r), f.xy(L - .45, r))
    ops, d0 = [], door - .45
    ops.append(dict(s0=d0 - 1.5, s1=d0 + 1.5, z0=PLINTH, z1=3.1, kind="door", fill="glass-window", cols=3, depth=.12, reveal="plaster-white"))
    for a, c in cut(.3, g.L - .3, [(d0 - 1.8, d0 + 1.8)]):
        k = round((c - a) / 2.6)
        for j in range(k):
            x0, x1 = a + (c - a) * j / k + .3, a + (c - a) * (j + 1) / k - .3
            ops.append(dict(s0=x0, s1=x1, z0=PLINTH + .25, z1=3.1, depth=.12, reveal="plaster-white"))
    b.wall("plaster-white", g, 0, z1 - .42, ops)
    b.box("paving-steps", f, 6.6, L - .45, r, -.25, 0, PLINTH, "kbr")
    for k in range(2):
        b.box("paving-steps", f, door - 2, door + 2, -.25, .1 + .3 * (1 - k), PLINTH * k / 2, PLINTH * (k + 1) / 2 - (.001 if k else 0), "kb")
    P = f.p  # ramp along the front, rising to the right
    b.face("paving-steps", P(.6, -.3, .02), P(6.6, -.3, PLINTH), P(6.6, -1.7, PLINTH), P(.6, -1.7, .02))
    b.face("paving-steps", P(.6, -.3, 0), P(6.6, -.3, 0), P(6.6, -.3, PLINTH), P(.6, -.3, .02))
    for d in (-.35, -1.65):
        b.beam("metal-dark", P(.6, d, .95), P(6.6, d, PLINTH + .95), .025)
        b.beam("metal-dark", P(.6, d, .5), P(6.6, d, PLINTH + .5), .016)
        for k in range(5):
            b.box("metal-dark", f, .6 + 1.5 * k - .02, .6 + 1.5 * k + .02, d - .02, d + .02, 0, PLINTH * k / 4 + .95, "tb")
    b.rail(f, 6.6, door - 2.2, -.3, PLINTH, .95, "metal-dark")
    b.rail(f, door + 2.2, L - .6, -.3, PLINTH, .95, "metal-dark")
    for s in (door + 4.2, door + 7.4):  # white benches
        b.box("plaster-white", f, s - .85, s + .85, -1.5, -1.05, PLINTH + .38, PLINTH + .46, "")
        for x in (s - .7, s + .6):
            b.box("plaster-white", f, x, x + .1, -1.45, -1.1, PLINTH, PLINTH + .38, "tb")
    # Pale green side walls with green doors along the lane.
    for k, w in ((0, Wall(cut4, p[5])), (2, Wall(p[0], cut0))):
        ds = [w.L * .3, w.L * .72] if k == 0 else [w.L * .5]
        drs = [dict(s0=s - .65, s1=s + .65, z0=.15, z1=2.5, kind="door", fill="paint-door-green", cols=1, depth=.2, reveal="paint-pale-green") for s in ds]
        facade.window_wall(b, w, "paint-pale-green", 0, H, [.4, 4.3], parts.bays(w, 1, 1, 3.0), 1.4, 1.1, 1.3, drs, "flat", hood_out=.45, ac=.3,
                           skip=lambda s, k, ds=ds: k == 0 and any(abs(s - x) < 1.5 for x in ds))
        b.box("concrete-dark", w, 0, w.L, 0, .05, 0, .3, "kb")
        b.downpipe(w, .35 if k else w.L - .35, roof)
    w = Wall(cut0, cut4)
    b.wall("plaster-back", w, t.roof, H)
    facade.flat_roof(b, "plaster-back", stem, roof, H, "plaster-white")
    facade.clutter(b, stem, roof, 1, ("lying",), 5, 6, 1, "plaster-white")
    return "STEM front with green wall and white fins"


# --- New CIS building ------------------------------------------------------------------------------------
def pot_palm(b, c, k=1.0):
    """Small palm in a black pot with gold rings."""
    b.cylinder("paint-pot", c, .2, 0, .42, 8, r1=.27, top=False)
    b.cylinder("metal-gold", c, .275, .36, .42, 8)
    n = 7
    for j in range(n):
        a = 2 * math.pi * j / n + b.rng.random()
        d, s = (math.cos(a), math.sin(a)), (-math.sin(a) * .09, math.cos(a) * .09)
        r, h = .55 * k, .95 * k + .4
        q = [(c[0], c[1], .42), (c[0] + d[0] * r * .6 + s[0], c[1] + d[1] * r * .6 + s[1], h), (c[0] + d[0] * r * 1.2, c[1] + d[1] * r * 1.2, h - .15),
             (c[0] + d[0] * r * .6 - s[0], c[1] + d[1] * r * .6 - s[1], h)]
        b.face("leaf-palm", *q)
        b.face("leaf-palm", *q[::-1])


def new_cis(t):
    """Three storeys: white bays with beige upright strips, a projecting grey bay with six deep square windows, and a
    tall dark glass strip over a recessed entrance with grey steps."""
    b = t.start(t.seen_colours())
    b.colours |= {"paint-strip": t.look["trim"], "paint-accent": t.look["trim"], "concrete-trim": "#c9c5ba", "concrete-bay": t.look["accent"]}
    i = t.front

    def front(t, w, _, doors):
        s = t.doors[i][0]  # the entrance; the grey bay stands to its left
        g0, g1 = s - 2.0, s + 2.0
        q1, q0 = g0 - .4, max(1.2, g0 - 10.6)
        z0, top = PLINTH + t.fh - .35, t.H + .35
        ops = [dict(s0=g0, s1=g1, z0=0, z1=3.3, kind="plain", depth=2.0, fill="glass-window", reveal="tile-grey"),
               dict(s0=g0, s1=g1, z0=3.75, z1=t.roof - .1, depth=.25, cols=4, rows=7, frame="metal-dark", reveal="concrete-bay")]
        at = [x for x in parts.bays(w, 1, 1, 3.3)]
        for x in at:
            for k, z in enumerate(t.floors):
                if x - 1.1 < g1 + .3 and x + 1.1 > (q0 - .3 if k else g0 - .3):
                    continue
                ops.append(dict(s0=x - .75, s1=x + .75, z0=z + .9, z1=z + 2.5, depth=.2, ajar=b.rng.random() < .15))
                b.sill(w, x - .75, x + .75, z + .9, "plaster-white")
                if k == 0 or b.rng.random() < .2:
                    b.ac(w, x + (.2 if k else .72), z + (.12 if k else .3))
        b.wall("plaster-wall", w, 0, t.H, ops)
        for j, x in enumerate(at):
            c = x + 1.65
            if c < w.L - .4 and not q0 - .4 < c < g1 + .4:
                b.box("paint-strip", w, c - .3, c + .3, 0, .1, 0, t.H - .15, "kb")
        # Grey bay above head height.
        o = w.out(1.15)
        bay = Wall(o.xy(q0), o.xy(q1))
        size = min(2.2, (bay.L - 1.6) / 3)
        ops = [dict(s0=c - size / 2, s1=c + size / 2, z0=z, z1=z + size, cols=2, rows=2, depth=.75, reveal="concrete-bay", frame="metal-dark")
               for c in (bay.L * .2, bay.L * .5, bay.L * .8) for z in (z0 + .75, z0 + t.fh + .85)]
        b.wall("concrete-bay", bay, z0, top, ops)
        for x, side in ((q0, "l"), (q1, "r")):
            b.box("concrete-bay", w, x - .001, x + .001, 0, 1.15, z0, top, "fktb" + ("r" if side == "l" else "l"))
        b.box("concrete-bay", w, q0, q1, 0, 1.15, z0, z0 + .001, "fklrt")
        b.box("concrete-bay", w, q0, q1, -.4, 1.15, top - .02, top, "b")
        b.box("concrete-bay", w, q0, q1, -.4, -.38, t.H - .1, top, "ftblr")
        # Entrance: grey marble steps inside the recess, frames, a flat hood.
        for k in range(3):
            b.box("tile-grey", w, g0, g1, -2.0, .55 - .3 * k, PLINTH * k / 3, PLINTH * (k + 1) / 3, "kb")
        for x in (g0 + .05, s - .95, s, s + .95, g1 - .05):
            b.box("metal-dark", w, x - .04, x + .04, -2.0, -1.9, PLINTH, 3.3, "ktb")
        b.box("metal-dark", w, g0, g1, -2.0, -1.91, 2.6, 2.68, "klr")
        b.box("plaster-white", w, g0, g1, -2.0, 0, 3.24, 3.3, "tfklr")
        b.box("concrete-bay", w, g0 - .3, g1 + .3, 0, .9, 3.35, 3.7, "k")
        for x in (g0 - .8, g1 + .7, g1 + 2.3, g0 - 3.4, g0 - 6.2, g1 + 5.2):
            if .5 < x < w.L - .5:
                pot_palm(b, w.xy(x, .75), b.rng.uniform(.85, 1.2))
        t.taken.append((w.xy(s, -1), 2.5))

    shell(t, spec(bay=3.1, ww=1.35, wh=1.45, hood="flat", hood_out=.35, band=False, strips=2, porch="slab", ac=.28, vents=10, solar=5, roof_ac=6,
                  tanks=("lying", "lying"), walls={i: front}, no_porch=(i,)))
    return "new CIS"


# --- White block with a blue glass corner --------------------------------------------------------------
def white_corner(t):
    b = t.start(t.seen_colours())
    b.colours |= {"glass-blue": t.look["accent"]}
    n = len(t.poly)
    k = 6  # the corner by the roundabout
    k = min(range(n), key=lambda j: math.dist(t.poly[j], (48, -25)))
    span = 3.4

    def side(at_end):
        def fn(t, w, i, doors):
            a, c = (w.L - span, w.L - .22) if at_end else (.22, span)
            ops = [dict(s0=a, s1=c, z0=.7, z1=t.H - .75, rows=9, cols=3, depth=.12, fill="glass-blue", frame="metal-frame", reveal="metal-frame")]
            lo, hi = (0, w.L - span - .3) if at_end else (span + .3, w.L)
            at = [s for s in parts.bays(w, t.margins(i)[0], t.margins(i)[1], 2.7) if lo + .8 < s < hi - .8]
            facade.window_wall(b, w, "plaster-wall", 0, t.H, t.floors, at, 1.15, 1.05, 1.15, [*doors, *ops], None, ac=.16, ajar=.12,
                               skip=lambda s, f: f == 0 and doors and t.cut[0] < s + .6 and s - .6 < t.cut[1])
            b.box("concrete-trim", w, a - .25 if at_end else 0, w.L if at_end else c + .25, 0, .16, t.H - .7, t.H - .45, "k")
            b.box("concrete-trim", w, a - .28 if at_end else c + .03, a - .03 if at_end else c + .28, 0, .16, 0, t.H - .7, "kb")
            facade.drains(b, w, [.6 if at_end else w.L - .6], t.roof)
        return fn

    shell(t, spec(bay=2.7, ww=1.15, sill=1.05, wh=1.15, hood=None, band=False, porch="portal", ac=.18, vents=9, tanks=("lying", "lying"), roof_ac=6, solar=2,
                  walls={(k - 1) % n: side(True), k: side(False)}))
    return "white with a blue glass corner"


# --- DMS cafeteria --------------------------------------------------------------------------------------
def ribbed_band(b, mat, w, s0, s1, z0, z1, out, rib=.42):
    """Deep band made of small half-round ribs."""
    n = max(2, round((s1 - s0) / rib))
    r = (s1 - s0) / n
    P = w.p
    b.box(mat, w, s0, s1, 0, out, z0, z1, "kf")
    for k in range(n):
        arc = [(s0 + r * (k + j / 3), out + .13 * math.sin(math.pi * j / 3)) for j in range(4)]
        for (x0, d0), (x1, d1) in zip(arc, arc[1:]):
            b.face(mat, P(x0, d0, z0), P(x1, d1, z0), P(x1, d1, z1), P(x0, d0, z1))


def dms_cafeteria(t):
    """Tall plain beige box with a projecting white roof edge and a deep yellow ribbed band below it, a square yellow
    entrance frame with a dark slatted panel, dark glass under a low white canopy, a lean-to on the south-east side,
    a white spiral stair, and the garden with a fountain and a giant chessboard towards the roundabout."""
    b = t.start(t.seen_colours(), 8.6, .5)
    b.colours |= {"roof-lean": "#d9c787"}
    front = t.front
    box = {front, 5, 6, 7, 8}  # sides towards the garden
    n = len(t.poly)
    ground = 3.0

    def tall(t, w, i, doors):
        ops, m = [], .35
        s = t.doors[front][0] if i == front else None
        s = min(max(s, 2.6), w.L - 2.6) if s else None
        gap = [(s - 2.5, s + 2.5)] if s else []
        if w.L > 3.2:
            for a, c in cut(m, w.L - m, gap, .9):
                k = max(1, round((c - a) / 2.6))
                for j in range(k):
                    ops.append(dict(s0=a + (c - a) * j / k + .1, s1=a + (c - a) * (j + 1) / k - .1, z0=PLINTH + .1, z1=2.75, depth=.2, frame="metal-dark"))
                b.box("plaster-white", w, a - .1, c + .1, 0, 1.0, ground - .1, ground + .12, "k")  # low white canopy
        if s:
            ops.append(dict(s0=s - 1.5, s1=s + 1.5, z0=PLINTH, z1=2.85, kind="door", fill="glass-window", cols=4, depth=.5, frame="metal-dark"))
        b.wall("plaster-wall", w, 0, t.H, ops)
        for j in range(1, max(1, round(w.L / 4))):  # cast joints in the plain wall
            x = w.L * j / max(1, round(w.L / 4))
            b.box("concrete-joint", w, x - .015, x + .015, 0, .006, ground + .3, 6.4, "k")
        ribbed_band(b, "paint-accent", w, 0, w.L, 6.5, 7.75, .22)
        b.box("concrete-dark", w, 0, w.L, 0, .05, 0, PLINTH - .05, "kb")
        if s:  # the square frame and its slatted panel
            for x in (s - 2.5, s + 2.1):
                b.box("paint-accent", w, x, x + .4, 0, 1.0, 0, 5.9, "kb")
            b.box("paint-accent", w, s - 2.1, s + 2.1, 0, 1.0, 5.45, 5.9, "klr")
            b.box("paint-slat", w, s - 2.1, s + 2.1, .3, .4, 3.0, 5.45, "klr")
            for j in range(16):
                z = 3.08 + j * .15
                b.box("paint-slat", w, s - 2.1, s + 2.1, .4, .45, z, z + .07, "klrb")
            for k in range(3):
                b.box("tile-white", w, s - 3.2, s + 3.2, 0, 2.6 - .35 * k, PLINTH * k / 3, PLINTH * (k + 1) / 3, "kb")

    def lean(t, w, i, doors):
        """South-east side: a low lean-to roof on posts and small windows above it."""
        at = parts.bays(w, .7, .7, 3.4)
        ops = [dict(s0=s - 1, s1=s + 1, z0=1.1, z1=2.5, depth=.2) for s in at]
        ops += [dict(s0=s - .6, s1=s + .6, z0=4.7, z1=5.6, depth=.2) for s in at]
        b.wall("plaster-wall", w, 0, t.H, ops)
        ribbed_band(b, "paint-accent", w, 0, w.L, 6.5, 7.75, .22, .6)
        P, o, h0, h1 = w.p, 2.2, 3.9, 2.85
        b.face("roof-lean", P(0, o, h1), P(w.L, o, h1), P(w.L, 0, h0), P(0, 0, h0))
        b.face("roof-lean", P(0, 0, h0 - .08), P(w.L, 0, h0 - .08), P(w.L, o, h1 - .08), P(0, o, h1 - .08))
        b.box("roof-lean", w, 0, w.L, o - .03, o + .03, h1 - .14, h1 + .02, "")
        for j in range(max(2, round(w.L / 1.1))):
            x = w.L * (j + .5) / max(2, round(w.L / 1.1))
            b.beam("roof-lean", P(x, o, h1 + .02), P(x, 0, h0 + .02), .03, .02)
        k = max(1, round(w.L / 4))
        for j in range(k + 1):
            x = .1 + (w.L - .2) * j / k
            b.box("metal-pipe", w, x - .04, x + .04, o - .15, o - .07, 0, h1 - .1, "tb")
        for x in at[::2]:
            b.ac(w, x + 1.45, 3.98, 0)

    plain = {}
    for i in range(n):
        plain[i] = tall if i in box else lean if i in (0, 3) else (lambda t, w, i, d: (
            b.wall("plaster-wall", w, 0, t.H, [dict(s0=w.L / 2 - .8, s1=w.L / 2 + .8, z0=1.4, z1=2.6, depth=.2)] if w.L > 3 else []),
            ribbed_band(b, "paint-accent", w, 0, w.L, 6.5, 7.75, .22)))
    doors, t.doors = t.doors, {front: t.doors[front]}
    spec_ = spec(porch="slab", band=False, walls=plain)
    for i, w in enumerate(edges(t.poly)):
        spec_["walls"][i](t, w, i, [])
    t.doors = doors
    facade.flat_roof(b, "plaster-wall", t.poly, t.roof, t.H)
    b.ring("plaster-white", t.poly, -.3, .75, t.H - .02, t.H + .26, "")
    facade.clutter(b, t.poly, t.roof, 1, ("lying", "lying"), 6, 5, 0, "plaster-wall")
    # Spiral stair on the back annex.
    w = Wall(t.poly[1], t.poly[2])
    c = w.xy(1.5, 1.35)
    b.spiral_stair(c, 5.4, 1.05)
    b.box("metal-white", w, .8, 2.3, 0, .6, 5.32, 5.4, "k")
    garden(b)
    return "beige box with a yellow ribbed band, and the garden"


def garden(b):
    """The garden between the cafeteria, the roundabout and the avenue. Flat, so nobody trips over it."""
    lawn = [(66.5, -16.5), (74, -9.5), (84, -3.8), (92.5, 1.0), (96.5, -3.2), (91.5, -11), (84.8, -20.5), (84.2, -24.5), (76, -23.5), (68, -21)]
    lawn = geom.clean(lawn)
    b.polygon("lawn-garden", lawn, .05)
    b.ring("concrete-raw", lawn, 0, .14, 0, .13, "kb")
    c, r = (80.5, -13.2), 2.6
    # Wavy paved path from the terrace, round the fountain, to the north corner.
    way = [(75.6, -23.3), (77.6, -20.2), (76.8, -17.0), (77.0, -14.4), (78.6, -10.6), (82.0, -9.0), (84.6, -7.4), (86.2, -4.6), (89.8, -2.6), (92.4, -.4)]
    for q0, q1 in zip(way, way[1:]):
        w = Wall(q0, q1)
        b.box("paving-pavers", w, -.3, w.L + .3, -.65, .65, .05, .075, "kb")
    b.cylinder("paving-pavers", c, r + 1.5, .05, .085, 24)
    for a, z0, z1, m in ((r, 0, .5, "plaster-white"),):
        b.cylinder(m, c, a, z0, z1, 24, top=False)
    ring = [(c[0] + r * math.cos(2 * math.pi * k / 24), c[1] + r * math.sin(2 * math.pi * k / 24)) for k in range(24)]
    b.ring("paint-rim", ring, -.34, .06, .46, .58, "")
    inner = geom.offset(ring, -.34)
    for w in edges(inner[::-1]):
        b.face("tile-pool", w.p(0, 0, .2), w.p(w.L, 0, .2), w.p(w.L, 0, .46), w.p(0, 0, .46))
    b.polygon("glass-water", inner, .4)
    b.cylinder("plaster-white", c, .3, .2, 1.05, 10, r1=.16)
    b.cylinder("paint-rim", c, .2, 1.05, 1.22, 14, r1=.85, bottom=True)
    b.cylinder("plaster-white", c, .1, 1.22, 1.7, 8, r1=.05)
    # Small fan palms in ring kerbs.
    for q in ((71.5, -16.8), (87.2, -14.6), (80.8, -20.6), (88.6, -7.2), (74.2, -12.6), (84.2, -1.6 - 3.6)):
        ring = [(q[0] + .75 * math.cos(2 * math.pi * k / 10), q[1] + .75 * math.sin(2 * math.pi * k / 10)) for k in range(10)]
        b.ring("plaster-white", ring, -.14, 0, 0, .24, "b")
        b.polygon("roof-soil", geom.offset(ring, -.14), .12)
        h = b.rng.uniform(1.1, 1.9)
        b.cylinder("wood-trunk", q, .17, .1, h, 7, r1=.11)
        for j in range(11):
            a, tilt = 2 * math.pi * j / 11 + b.rng.random() * .3, b.rng.uniform(-.15, .75)
            d, s = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
            stem = (q[0] + d[0] * .5, q[1] + d[1] * .5, h + .15 + tilt * .4)
            tip = [(q[0] + d[0] * 1.15 + s[0] * x, q[1] + d[1] * 1.15 + s[1] * x, h + .1 + tilt * .8 - abs(x) * .35) for x in (-.42, 0, .42)]
            for f in ((stem, tip[0], tip[1]), (stem, tip[1], tip[2])):
                b.face("leaf-palm", *f)
                b.face("leaf-palm", *f[::-1])
            b.beam("leaf-palm", (q[0], q[1], h), stem, .015)
    # Paved terrace: a giant chessboard, a coloured board of squares, picnic tables.
    u = (math.cos(math.radians(31)), math.sin(math.radians(31)))
    v = (-u[1], u[0])
    o = (76.8, -30.4)

    def at(x, y):
        return (o[0] + u[0] * x + v[0] * y, o[1] + u[1] * x + v[1] * y)
    b.free_box("paving-pavers", o, u, 8.2, 4.6, 0, .06)
    g = .62
    b.free_box("tile-white", at(-4.4, 0), u, 4 * g + .12, 4 * g + .12, .06, .068)
    for i in range(8):
        for j in range(8):
            if (i + j) % 2 == 0:
                q = at(-4.4 + (i - 3.5) * g, (j - 3.5) * g)
                b.free_box("tile-black", q, u, g / 2, g / 2, .068, .074, "bfklr")
    men = [(0, .85), (1, .6), (2, .68), (3, 1.0), (4, 1.05), (5, .68), (6, .6), (7, .85)]
    for mat, row, pawn in (("plaster-white", 0, 1), ("paint-pot", 7, 6)):
        for i, h in men:
            q = at(-4.4 + (i - 3.5) * g, (row - 3.5) * g)
            b.cylinder(mat, q, .17, .07, h * .75, 7, r1=.08, top=False)
            b.cylinder(mat, q, .13, h * .75, h, 7, r1=.05)
            if i not in (2, 5):  # some pawns are missing
                q = at(-4.4 + (i - 3.5) * g, (pawn - 3.5) * g)
                b.cylinder(mat, q, .14, .07, .34, 6, r1=.07, top=False)
                b.cylinder(mat, q, .1, .34, .52, 6, r1=.05)
    colours = ("tile-red", "tile-yellow", "tile-blue", "tile-green", "tile-white")
    for i in range(8):
        for j in range(8):
            q = at(4.0 + (i - 3.5) * .5, (j - 3.5) * .5)
            b.free_box(colours[(i * 3 + j * 2 + (i * j) % 3) % 5], q, u, .24, .24, .06, .068, "bfklr")
    for q in ((93.6, -14.6), (90.6, -17.2), (96.0, -11.4)):  # picnic tables on the strip in front of the cafeteria
        b.free_box("wood-table", q, u, .9, .38, .7, .76, "")
        for k in (-.68, .68):
            c0 = (q[0] + v[0] * k, q[1] + v[1] * k)
            b.free_box("wood-table", c0, u, .9, .14, .42, .47, "")
        for k in (-.6, .6):
            c0 = (q[0] + u[0] * k, q[1] + u[1] * k)
            b.free_box("wood-table", c0, u, .04, .72, .36, .42, "")
            b.free_box("wood-table", c0, u, .04, .06, 0, .7, "tb")


# --- Students Facilities Centre -------------------------------------------------------------------------
def facilities_centre(t):
    """Two storeys. Along the front a long curved concrete beam on round columns with an outside stair climbing behind
    it, then a curved salmon wall with round and square openings; a rough grey block with a strip of small windows."""
    b = t.start(t.seen_colours())
    b.colours |= {"plaster-salmon": t.look["accent"], "concrete-beam": t.look["trim"]}
    i = t.front
    w = edges(t.poly)[i]
    L, H = w.L, t.H
    setback = 5.2
    body = geom.shift_edge(t.poly, i, -setback)
    t.taken = []
    keep, t.poly = t.poly, body
    doors, t.doors = t.doors, {}

    def rough(t, f, k, d):
        """Rough grey side block: a strip of small windows high up."""
        ops, n = [], max(1, round((f.L - 1.6) / 1.5))
        if not t.blocked(f, 1, f.L - 1):
            for z, h in ((2.0, .7), (5.6, .8)):
                ops += [dict(s0=.8 + (f.L - 1.6) * j / n + .12, s1=.8 + (f.L - 1.6) * (j + 1) / n - .12, z0=z, z1=z + h, depth=.25, cols=1, reveal="concrete-raw") for j in range(n)]
        b.wall("concrete-raw", f, 0, t.H, ops)
        for j in range(1, max(2, round(f.L / 2.4))):  # board marks
            x = f.L * j / max(2, round(f.L / 2.4))
            b.box("concrete-dark", f, x - .02, x + .02, 0, .012, .2, 1.9, "k")
        if f.L > 6:
            b.downpipe(f, .5, t.roof)
            b.ac(f, f.L - 1.3, 3.0)
            b.ac(f, f.L - 2.6, 3.0)

    s0 = max(2, min(L - 2, doors[i][0]))
    inner = edges(body)[i]
    off = (w.a[0] - inner.a[0]) * inner.u[0] + (w.a[1] - inner.a[1]) * inner.u[1]
    n = len(body)

    def hall(t, f, k, d):
        """Wall behind the beam: glass doors, wide windows, a door on the upper landing."""
        c = s0 + off
        ops = [dict(s0=c - 1.6, s1=c + 1.6, z0=PLINTH, z1=3.1, kind="door", fill="glass-window", cols=4, depth=.25, frame="metal-dark")]
        for x in parts.bays(f, .8, .8, 3.3):
            for q, z in enumerate(t.floors):
                if q or abs(x - c) > 2.9:
                    ops.append(dict(s0=x - 1.15, s1=x + 1.15, z0=z + (.05 if q else .9), z1=z + 2.5, depth=.2, frame="metal-dark"))
        b.wall("plaster-wall", f, 0, t.H, ops)
    shell(t, spec(bay=3.4, ww=1.9, hood="flat", band=True, vents=8, roof_ac=7, tanks=("lying", "lying"), ac=.25,
                  walls={i: hall, (i + 1) % n: rough, (i - 1) % n: spec_side}))
    t.poly, t.doors = keep, doors
    fl = t.floors[1]
    # Ground slab, upper walkway and roof slab of the open front.
    b.box("paving-steps", w, 0, L, -setback, -.3, 0, PLINTH, "kb")
    parts.steps(b, "paving-steps", w.out(-.3), s0 - 2.4, s0 + 2.4, .3, PLINTH)
    b.box("concrete-trim", w, 0, L, -setback, -setback + 1.7, fl - .28, fl, "k")
    b.rail(w, 6.2 if s0 > L / 2 else 0, L if s0 > L / 2 else L - 6.2, -setback + 1.65, fl, 1.0, "metal-pipe", bars=3)
    # The curved beam: an arc in plan, touching the building line at both ends of the front.
    sag, k = 2.2, 18

    def d(s):  # depth of the outer face
        x = 2 * s / L - 1
        return -.1 - sag * x * x
    P, z0, z1, th = w.p, 5.3, 6.9, .55
    for j in range(k):
        a, c = L * j / k, L * (j + 1) / k
        da, dc = d(a), d(c)
        m = "concrete-curved"
        b.face(m, P(a, da, z0), P(c, dc, z0), P(c, dc, z1), P(a, da, z1))
        b.face(m, P(c, dc - th, z0), P(a, da - th, z0), P(a, da - th, z1), P(c, dc - th, z1))
        b.face(m, P(a, da, z1), P(c, dc, z1), P(c, dc - th, z1), P(a, da - th, z1))
        b.face(m, P(a, da - th, z0), P(c, dc - th, z0), P(c, dc, z0), P(a, da, z0))
    b.box("concrete-curved", w, -.001, 0, d(0) - th, d(0), z0, z1, "ktbrf")
    b.box("concrete-curved", w, L, L + .001, d(0) - th, d(0), z0, z1, "ktblf")
    for j in range(6):
        s = 1.2 + (L - 2.4) * j / 5
        if abs(s - s0) < 1.2:
            s += 1.3
        b.cylinder("plaster-round", w.xy(s, d(s) - th / 2), .24, PLINTH if d(s) < -.6 else 0, z0, 14, top=False)
        b.beam("concrete-trim", P(s, d(s) - th, z1 - .25), P(s, -setback, z1 - .25), .12, .2)
    # Stair climbing across the front, behind the columns.
    going = 1 if s0 > L / 2 else -1
    x0 = .9 if going > 0 else L - .9
    b.flight(w, x0 + going * 6.0, x0, -setback + 1.7, -setback + 3.1, PLINTH, fl)
    b.box("concrete-trim", w, min(x0, x0 - going * .9), max(x0, x0 - going * .9), -setback, -setback + 3.1, fl - .25, fl, "")
    # Curved salmon wall at the end away from the stair, with round and square openings.
    c0, r = (L - 3.4 if going > 0 else 3.4), 3.0
    arc = [(c0 + r * math.sin(a), -setback + 1.8 + (2.3) * math.cos(a)) for a in (math.radians(-90 + 180 * j / 14) for j in range(15))]
    for j, ((sa, da), (sc, dc)) in enumerate(zip(arc, arc[1:])):
        f = Wall(w.xy(sa, da), w.xy(sc, dc))
        q, ops, z = f.L / 2, [], fl + .1
        if j in (3, 10):
            ops.append(dict(s0=q - .22, s1=q + .22, z0=1.3, z1=1.75, depth=.2, cols=1, reveal="plaster-salmon"))
        if j in (5, 8):
            ops.append(dict(s0=q - .24, s1=q + .24, z0=4.25, z1=4.7, depth=.2, cols=1, reveal="plaster-salmon"))
        b.wall("plaster-salmon", f, 0, 5.1, ops)
        b.face("plaster-salmon", f.p(f.L, -.2, 0), f.p(0, -.2, 0), f.p(0, -.2, 5.1), f.p(f.L, -.2, 5.1))
        b.face("concrete-trim", f.p(0, .04, 5.1), f.p(f.L, .04, 5.1), f.p(f.L, -.24, 5.1), f.p(0, -.24, 5.1))
        if j == 6 or j == 2 or j == 11:  # round openings: dark discs in a raised ring
            zc, rr = (2.6 if j != 6 else 3.1), (.34 if j != 6 else .46)
            for m, ra, dd in (("concrete-trim", rr + .1, .03), ("glass-window", rr, .045)):
                b.face(m, *(f.p((f.L if j == 6 else q) + ra * math.cos(2 * math.pi * x / 14), dd, zc + ra * math.sin(2 * math.pi * x / 14)) for x in range(14)))
    # Orange and yellow plastic chairs in the shade.
    for x in range(7):
        s = s0 + (3.2 + x * .8) * (1 if s0 < L / 2 else -1)
        if 1 < s < L - 1 and abs(s - c0) > r + .4:
            chair(b, w, s, -1.6 - (x % 3) * .55 - .4, ("paint-orange", "paint-yellow")[x % 2])
    return "curved beam, outside stair and salmon wall"


def chair(b, w, s, d, mat):
    z = PLINTH
    for i in (-.2, .17):
        for j in (-.2, .17):
            b.box(mat, w, s + i, s + i + .03, d + j, d + j + .03, z, z + .43, "tb")
    b.box(mat, w, s - .22, s + .22, d - .22, d + .22, z + .43, z + .46, "")
    b.box(mat, w, s - .2, s + .2, d - .24, d - .2, z + .46, z + .85, "b")


def spec_side(t, f, k, d):
    facade.window_wall(t.b, f, "plaster-wall", 0, t.H, t.floors, [s for s in parts.bays(f, .9, .9, 3.4) if not t.blocked(f, s - 1, s + 1)], 1.8, .95, 1.45, ac=.3)
    t.b.downpipe(f, f.L - .4, t.roof)


# --- Water tower ------------------------------------------------------------------------------------------
def water_tower(t):
    """Large eight-sided tan tank, open at the top, on a tall pale concrete frame with cross beams and a zigzag stair."""
    wall, trim, accent, window = t.seen_colours()
    b = t.start((wall, trim, accent, window))
    b.colours |= {"concrete-tank": wall, "concrete-frame": trim}
    p = t.poly
    c = (sum(q[0] for q in p) / 4, sum(q[1] for q in p) / 4)
    pl = edge_plan(t, t.front)
    w, u = pl.w, pl.w.u
    half, top, m, step = 2.55, 18.0, "concrete-frame", 3.0
    s0 = (c[0] - w.a[0]) * u[0] + (c[1] - w.a[1]) * u[1]
    d0 = (c[0] - w.a[0]) * w.n[0] + (c[1] - w.a[1]) * w.n[1]
    levels = [step * k for k in range(1, int(top / step) + 1)]
    for x in (-half, half):
        for y in (-half, half):
            b.box(m, w, s0 + x - .24, s0 + x + .24, d0 + y - .24, d0 + y + .24, 0, top, "tb")
            b.box("concrete-dark", w, s0 + x - .45, s0 + x + .45, d0 + y - .45, d0 + y + .45, 0, .4, "b")
    for z in levels:
        for y in (-half, half):
            b.box(m, w, s0 - half + .24, s0 + half - .24, d0 + y - .15, d0 + y + .15, z - .42, z, "lr")
            b.box(m, w, s0 + (y - .15), s0 + (y + .15), d0 - half + .24, d0 + half - .24, z - .42, z, "fk")
    # Stair: flights go to and fro inside the frame.
    z = 0
    for k, z1 in enumerate(levels):
        a, e, y = (-1.6, 1.6, -.95) if k % 2 == 0 else (1.6, -1.6, .15)
        b.flight(w, s0 + a, s0 + e, d0 + y, d0 + y + .8, z, z1, m, True, 14)
        side = 1 if e > 0 else -1
        lo, hi = sorted((s0 + e, s0 + side * (half - .1)))
        b.box(m, w, lo, hi, d0 - .95, d0 + .95, z1 - .14, z1, "")
        z = z1
    # Tank: a flared floor, eight plain sides with edge ribs, a rim, and a dark inside.
    ring = lambda r: [(c[0] + r * math.cos(math.pi * (k + .5) / 4 + math.atan2(u[1], u[0])), c[1] + r * math.sin(math.pi * (k + .5) / 4 + math.atan2(u[1], u[0]))) for k in range(8)]  # noqa: E731
    r0, r1, za, zb, zc = 3.3, 4.7, top, top + 1.5, top + 6.4
    lo, hi, mid = ring(r0), ring(r1), "concrete-tank"
    b.polygon(mid, lo, za - .01, up=False)
    b.prism(m, ring(3.75), top - .45, top, bottom=True)
    for k in range(8):
        j = (k + 1) % 8
        b.face(mid, (*lo[k], za), (*lo[j], za), (*hi[j], zb), (*hi[k], zb))
        f = Wall(hi[k], hi[j])
        b.wall(mid, f, zb, zc)
        b.box("concrete-rib", f, 0, .22, 0, .1, zb, zc, "kb")
        b.box("concrete-rib", f, f.L - .22, f.L, 0, .1, zb, zc, "kb")
        b.box("concrete-rib", f, .22, f.L - .22, 0, .07, zb + 2.35, zb + 2.55, "klr")
        g = Wall(*(ring(r1 - .25)[x] for x in (j, k)))
        b.face("concrete-dark", g.p(0, 0, zb + 1), g.p(g.L, 0, zb + 1), g.p(g.L, 0, zc), g.p(0, 0, zc))
    b.ring("concrete-rib", hi, -.25, .16, zc, zc + .25, "")
    b.polygon("concrete-dark", ring(r1 - .25), zb + 1)
    # Supply pipes down one side, and a ladder up the tank.
    for x in (-.3, .05):
        b.box("metal-pipe", w, s0 + x, s0 + x + .16, d0 - half - .05, d0 - half + .11, 0, top, "tb")
    f = Wall(hi[1], hi[2])
    for x in (-.2, .2):
        b.box("metal-pipe", f, f.L / 2 + x - .02, f.L / 2 + x + .02, .12, .16, zb + .1, zc + .9, "")
    for k in range(17):
        b.box("metal-pipe", f, f.L / 2 - .2, f.L / 2 + .2, .125, .155, zb + .25 + k * .33, zb + .28 + k * .33, "lr")
    b.box(m, w, s0 + .6, s0 + half - .3, d0 - half + .3, d0 - .98, 0, 2.3, "b")  # valve room under the stair
    return "eight-sided water tower"


def covered_walk(t):
    """Open walk: a paved strip, square posts on both sides, deep beams and a flat concrete roof."""
    wall, trim = "#c9bea6", "#b3a994"
    b = t.start((wall, trim, trim, "#4a4d4a"), 3.9)
    i = max(range(4), key=lambda k: math.dist(t.poly[k], t.poly[(k + 1) % 4]))
    pl = edge_plan(t, i)
    w, D = pl.w, math.dist(t.poly[(i + 1) % 4], t.poly[(i + 2) % 4])
    n = max(2, round(w.L / 3.2))
    b.box("paving-steps", w, 0, w.L, -D, 0, 0, .18, "b")
    for k in range(n + 1):
        s = .2 + (w.L - .4) * k / n
        for d in (-.3, .3 - D):
            b.box("concrete-trim", w, s - .14, s + .14, d - .14, d + .14, .18, 3.0, "tb")
        b.box("concrete-trim", w, s - .1, s + .1, .3 - D, -.3, 2.75, 3.05, "fk")
    for d in (-.34, .04 - D):
        b.box("concrete-beam", w, 0, w.L, d, d + .3, 2.95, 3.7, "")
    b.box("roof-old", w, -.12, w.L + .12, -D - .12, .12, 3.7, 3.86, "")
    b.box("plaster-inside", w, .2, w.L - .2, .3 - D, -.3, 3.05, 3.1, "tfklr")
    for k in range(0, n, 2):
        s = .2 + (w.L - .4) * (k + .5) / n
        b.box("metal-white", w, s - .6, s + .6, -D / 2 - .04, -D / 2 + .04, 2.98, 3.05, "t")  # tube light
    b.downpipe(w, w.L - .5, 3.5, d=.02)
    return "covered walk"


def long_edges(t):
    n = len(t.poly)
    return sorted(range(n), key=lambda i: -math.dist(t.poly[i], t.poly[(i + 1) % n]))


def csit(t):
    """White, four storeys: blank end wall with one row of paired windows in projecting grey surrounds near the top,
    open corridors with solid rails along one side."""
    b = t.start(t.seen_colours())

    def end(t, w, i, doors):
        ops, z = list(doors), t.floors[3] + .95
        for c in (w.L * .22, w.L * .5, w.L * .78):
            parts.surround(b, "concrete-trim", w, c - 1.15, c + 1.15, z, z + 1.45, .45, .13)
            b.box("concrete-trim", w, c - .06, c + .06, 0, .4, z, z + 1.45, "ktb")
            for a in (c - 1.15, c + .06):
                ops.append(dict(s0=a, s1=a + 1.09, z0=z, z1=z + 1.45, depth=.2))
        b.wall("plaster-wall", w, 0, t.H, ops)
        for z in t.floors[1:]:  # faint joints between the pours
            b.box("concrete-joint", w, 0, w.L, 0, .004, z - .03, z, "k")
        b.downpipe(w, .3, t.roof)

    a, c = long_edges(t)[:2]
    ends = {i: end for i in range(len(t.poly)) if i not in (a, c)}
    shell(t, spec(bay=3.6, ww=1.8, hood="flat", band=True, gallery=[a], walls=ends, porch="slab", tanks=("lying", "lying"), vents=6, stairs=2, ac=.25))
    return "white with paired windows and corridors"


def mechanical(t):
    """Cream block; its entrance end is a covered walk under a deep ochre-cream beam on square posts."""
    b = t.start(t.seen_colours())
    f = t.front
    w = edges(t.poly)[f]

    def front(t, w, i, doors):
        s = min(max(t.doors[f][0], 2.5), w.L - 2.5)
        t.cut = (s - 1.3, s + 1.3)
        r = -2.6
        b.wall("plaster-wall", w, 0, t.H, [dict(s0=.5, s1=w.L - .5, z0=0, z1=3.0, kind="plain", depth=-r, fill="plaster-inside", reveal="plaster-inside"),
                                          *(dict(s0=x - .95, s1=x + .95, z0=t.floors[1] + .95, z1=t.floors[1] + 2.4, ajar=k == 1) for k, x in enumerate(parts.bays(w, 1, 1, 3.4)))])
        for x in parts.bays(w, 1, 1, 3.4):
            b.hood(w, x - 1.15, x + 1.15, t.floors[1] + 2.62, .55, .27)
            b.sill(w, x - .95, x + .95, t.floors[1] + .95)
        b.box("paving-steps", w, .5, w.L - .5, r, 0, 0, PLINTH, "kblr")
        g = w.out(r)
        for x in (-.95, .02):  # dark double door, notice boards, tube light
            b.box("wood-door", g, s + x, s + x + .93, 0, .05, PLINTH, 2.65, "kb")
        for x in (s - 3.4, s + 1.7):
            if .8 < x < w.L - 2.4:
                b.box("paint-board", g, x, x + 1.5, 0, .05, 1.35, 2.35, "k")
                for q in (.15, .6, 1.05):
                    b.box("tile-white", g, x + q, x + q + .24, .05, .055, 1.6 + (q % .3), 1.95 + (q % .3), "k")
        k = max(3, round((w.L - 1) / 2.9))
        for j in range(k + 1):
            x = .68 + (w.L - 1.36) * j / k
            b.box("concrete-trim", w, x - .17, x + .17, -.38, -.04, PLINTH, 3.0, "tb")
            if j in (1, 2):  # posters taped to the posts
                b.box("tile-white", w, x - .12, x + .1, -.04, -.03, 1.35 + .1 * j, 1.68 + .1 * j, "k")
        b.box("plaster-beam", w, -.05, w.L + .05, 0, .28, 2.95, 4.05, "k")  # the app writes the name here
        b.box("concrete-trim", w, -.08, w.L + .08, 0, .34, 4.05, 4.14, "k")
        b.ramp(w, max(.6, s - 2.2), min(w.L - .6, s + 2.2), 0, 2.4, PLINTH)

    b.colours |= {"plaster-beam": "#cdb98a"}
    side = long_edges(t)[0]
    shell(t, spec(bay=3.6, ww=1.9, hood="slope", grille=("bars",), ac=.2, vents=8, gallery=[side] if f != side and not t.blocked(edges(t.poly)[side], 2, 20) else [],
                  walls={f: front}, no_porch=(f,)))
    return "covered entrance under a deep beam"


def academic_block(t):
    """Cream block with a grey roof band and a dark strip of windows down the middle of the avenue side."""
    b = t.start(t.seen_colours())
    f = t.front

    def front(t, w, i, doors):
        s = w.L / 2 if abs(w.L / 2 - t.doors[f][0]) > 4 else t.doors[f][0]
        ops = [*doors, dict(s0=s - 1.7, s1=s + 1.7, z0=t.floors[1] + .1, z1=t.roof - .35, rows=6, depth=.25, frame="metal-dark", reveal="concrete-trim")]
        at = [x for x in parts.bays(w, 1, 1, 3.3) if abs(x - s) > 2.7]
        facade.window_wall(b, w, "plaster-wall", 0, t.H, t.floors, at, 1.5, .95, 1.45, ops, "flat", ac=.2,
                           skip=lambda x, k: k == 0 and t.cut[0] < x + .8 and x - .8 < t.cut[1])
        for x in (s - 2.0, s + 1.7):
            b.box("concrete-trim", w, x, x + .3, 0, .3, t.floors[1] - .1, t.roof, "kb")
        facade.drains(b, w, [.4, w.L - .4], t.roof)

    shell(t, spec(bay=3.2, ww=1.6, hood="flat", band="roof", porch="portal", ac=.2, vents=7, walls={f: front}))
    return "cream with a dark centre strip"


def ribbed_roof(t):
    """Small cream block with a grey band, one slanted dark window and raised beams across the roof."""
    b = t.start(t.seen_colours())
    i = max((k for k in range(4) if k != t.front), key=lambda k: math.dist(t.poly[k], t.poly[(k + 1) % 4]))

    def slanted(t, w, i, doors):
        b.wall("plaster-wall", w, 0, t.H, [dict(s0=1.2, s1=2.6, z0=1.3, z1=2.6)])
        q = [(w.L * .42, 1.5), (w.L * .82, 3.4), (w.L * .82, 5.9), (w.L * .42, 4.0)]
        big = [(q[0][0] - .2, q[0][1] - .3), (q[1][0] + .2, q[1][1] - .12), (q[2][0] + .2, q[2][1] + .3), (q[3][0] - .2, q[3][1] + .12)]
        for k in range(4):  # deep grey surround, dark glass inside
            j = (k + 1) % 4
            b.face("concrete-trim", w.p(big[k][0], .3, big[k][1]), w.p(big[j][0], .3, big[j][1]), w.p(q[j][0], .3, q[j][1]), w.p(q[k][0], .3, q[k][1]))
            b.face("concrete-trim", w.p(big[k][0], 0, big[k][1]), w.p(big[j][0], 0, big[j][1]), w.p(big[j][0], .3, big[j][1]), w.p(big[k][0], .3, big[k][1]))
            b.face("concrete-trim", w.p(q[j][0], .02, q[j][1]), w.p(q[k][0], .02, q[k][1]), w.p(q[k][0], .3, q[k][1]), w.p(q[j][0], .3, q[j][1]))
        b.face("glass-window", *(w.p(x, .02, z) for x, z in q))

    shell(t, spec(bay=5, ww=1.3, hood="flat", band=True, porch="small", stairs=0, tanks=(), vents=0, roof_ac=0, walls={i: slanted}))
    pl = edge_plan(t, 0)
    D = math.dist(t.poly[1], t.poly[2])
    for k in range(5):
        s = pl.L * (k + 1) / 6
        b.box("plaster-white", pl.w, s - .14, s + .14, -D + .1, -.1, t.H - .15, t.H + .35, "")
    return "roof with raised beams"


SPECIAL = {"csit": csit, "mechanical": mechanical, "petroleum-2": academic_block, "building-16": ribbed_roof, "building-41": covered_walk, "electrical-labs": vault_labs, "mechanical-labs-1": vault_labs, "mechanical-labs-2": vault_labs, "survey-lab": vault_labs,
           "civil-labs-row": vault_labs, "cis-labs": cis_labs, "building-04": new_cis, "building-03": white_corner,
           "sports-cafeteria": dms_cafeteria, "food-centre": facilities_centre, "building-53": water_tower}
