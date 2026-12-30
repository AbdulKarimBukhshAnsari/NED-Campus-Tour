"""Buildings with a shape of their own. Each function gets a Site (block.py) and fills its House."""
import math

import facade
import geom
import parts
from block import PLINTH, shell
from builder import Wall, edges
from facade import cut
from names import sign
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
# The parking street sees three of the vaulted blocks end on: name, and how far the covered walk runs on to the next block.
STREET = {
    "mechanical-labs-1": ("MECHANICAL ENGINEERING DEPARTMENT <[WORKSHOPS]>", 11.0),
    "mechanical-labs-2": ("MECHANICAL ENGINEERING DEPARTMENT <[LABORATORIES]>", 9.8),
    "electrical-labs": ("ELECTRICAL ENGINEERING DEPARTMENT", 0),
}


def street_front(t, pl, D, text, link):
    """Tall flat cream wall that hides the vaults: a framed panel with the raised name, a rougher strip under it, and the long
    plain beam of a covered walk on slim square posts. The walk runs on over the gap to the next block on the left."""
    b, z0, z1, z2, top, deep = t.b, 2.9, 3.55, 4.45, 6.15, 3.0
    b.colours |= {"plaster-front": "#d9c89c", "paint-dado": "#8f7f66", "paint-letters": "#5f5638", "plaster-beam": "#d2c096", "wood-door": "#6b4a33"}
    w = Wall(pl.pt(.05, D), pl.pt(.05, 0))
    L, P = w.L, w.p
    r = b.rng
    # Wall behind the walk: no windows, a darker dado, a brown door near the right end, a map board.
    s0 = L - 4.6
    b.wall("plaster-front", w.out(-deep), 0, z0, [dict(s0=s0, s1=s0 + 1.1, z0=.15, z1=2.4, kind="door", fill="wood-door", cols=1, depth=.12)])
    g = w.out(-deep)
    for a, c in ((0, s0), (s0 + 1.1, L)):
        b.box("paint-dado", g, a, c, 0, .02, .15, 1.45, "kb")
    b.box("metal-frame", g, L * .3, L * .3 + 1.5, .02, .07, 1.2, 2.2, "k")
    b.box("paint-white", g, L * .3 + .06, L * .3 + 1.44, .07, .075, 1.26, 2.14, "k")
    # The walk itself, also over the gap.
    b.box("paving-steps", w, -link, L, -deep, .12, 0, .15, "b")
    m = round((L + link) / 3.7)
    for k in range(m + 1):
        s = -link + .2 + (L + link - .4) * k / m
        b.box("plaster-beam", w, s - .13, s + .13, -.32, -.06, .15, z0, "tb")
        if s < -.2:
            b.box("plaster-beam", w, s - .13, s + .13, -deep + .1, -deep + .36, .15, z0, "tb")
    b.box("plaster-inside", w, -link, L, -deep, 0, z0 - .02, z0, "tfklr")
    b.box("plaster-beam", w, -link, L, -.3, .1, z0, z1, "")
    b.box("roof-old", w, -link, L, -deep, -.3, z1 - .25, z1 - .15, "fbl")
    if link:
        b.box("plaster-beam", w, -link, 0, -deep, -deep + .2, z0, z1 - .1, "")
    # Rough strip over the full width; the panel stands on it, a little shorter at the left end.
    x0, x1 = 1.9, L
    b.box("plaster-old", w, 0, L, -.35, .02, z1, z2, "b")
    b.box("plaster-front", w, x0, x1, -.35, -.04, z2, top, "b")
    for a, c, e, h in ((x0, x1, top - .16, top), (x0, x1, z2, z2 + .1), (x0, x0 + .16, z2 + .1, top - .16), (x1 - .16, x1, z2 + .1, top - .16)):
        b.box("plaster-beam", w, a, c, -.04, .04, e, h, "k")
    b.box("concrete-trim", w, x0 - .04, x1 + .04, -.4, .08, top, top + .07, "")
    for s, side in ((0, -1), (L, 1)):  # side cheeks of the walk
        b.box("plaster-front", w, min(s, s - side * .2), max(s, s - side * .2), -deep, -deep + .35, .15, z0, "tb")
    fit = (x1 - x0) * (.86 if "[" in text else .74)
    sign(b, "paint-letters", w, text, x0 + (x1 - x0 - fit) * .5, z2 + .52, .6, fit, d=-.04, stroke=.15, sides=t.lod < 2)
    b.beam("metal-dark", P(L * .55, .02, z1 + .3), P(L * .55, .5, z1 + .45), .03)  # floodlight on a bracket
    b.box("metal-white", w, L * .55 - .2, L * .55 + .2, .45, .62, z1 + .38, z1 + .62, "")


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
    new = {k for k in range(n) if (k > 3 if t.id == "mechanical-labs-1" else b.rng.random() < .4)}  # the first vaults are the old brown ones
    trim, wall = "concrete-trim", "plaster-wall"
    for k in range(n):
        x0, x1 = a0 + k * bw + .2, a0 + (k + 1) * bw - .2
        mat = "roof-new" if k in new else "roof-old"
        ribs = (9 if t.lod < 1 else 5) if k in new else 0
        arch = b.vault(w0, x0, x1, -deep, 0, spring + .25, rise, mat, ribs=ribs, over=.4, seg=12 if t.lod < 2 else 8)
        b.gable("plaster-white", w0, 0, arch, spring + .25, True)
        b.gable("plaster-white", w0, -deep, arch, spring + .25, False)
        if k % 3 == 1:  # one small round vent in some of the solid gables
            c, zc = (x0 + x1) / 2, spring + .25 + rise * .55
            for m, ra, d in (("concrete-trim", .24, .02), ("concrete-dark", .17, .03)):
                b.face(m, *(w0.p(c + ra * math.cos(math.pi * q / 6), d, zc + ra * math.sin(math.pi * q / 6)) for q in range(12)))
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
    if t.id in STREET:
        street_front(t, pl, D, *STREET[t.id])
        return "barrel vaults behind a flat named front"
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
    # Green wall from pale on the left to dark on the right, white fins in front of it. The first fifth reaches the ground; beside it
    # a white frame stands forward: slatted dark door, five white panels in dark frames, an open dark double door.
    shades = ("paint-green-pale", "paint-green", "paint-green-mid", "paint-green-deep")
    b.colours |= dict(zip(shades, ("#8fb648", "#7ba53a", "#6a9433", "#587f2c")))
    back_, x0, x1 = f.out(-.45), L * .19, L - .35
    n = 28
    at = [.2 + (L - .4) * k / n for k in range(n + 1)]
    for k in range(n):
        lo, hi = (0 if k == 0 else at[k]), (L if k == n - 1 else at[k + 1])
        low = 0 if hi < x0 + .4 else z1 - .3
        tone = min(3, max(0, round(k / n * 3 + (.5 if k % 5 == 2 else -.3 if k % 7 == 4 else 0))))
        b.box(shades[tone], back_, lo, hi, -.1, 0, low, H - 1.5, "ktblr")
        b.box(shades[max(0, tone - 1)], back_, lo, hi, -.1, .1, H - 1.5, H, "klrt")  # paler strip along the top
    for s in at:
        low = .3 if s < x0 + .1 else z1 + .1
        b.box("plaster-white", f, s - .06, s + .06, -.45, .1, low, H + .12, "k")
    for s in (0, L):
        b.box("plaster-white", f, s - .001, s + .001, -.45, 0, 0, H, "fktb" + ("r" if s == 0 else "l"))
    r, out, fl = -1.6, .5, .4
    b.box("plaster-white", f, x0, x1, r, out, z1 - .25, z1 + .1, "k")
    for a_, c_ in ((x0, x0 + .3), (x1 - .3, x1)):
        b.box("plaster-white", f, a_, c_, r, out, 0, z1 - .25, "ktb")
    b.box("paving-steps", f, x0 + .3, x1 - .3, r, out, 0, fl, "kblr")
    g, top = f.out(r), z1 - .25
    d0, d1, e0 = x0 + .3, x0 + 2.0, x1 - 3.0
    b.box("glass-window", g, d0, x1 - .3, 0, .02, fl, top, "kblrt")
    for k in range(5):
        a_, c_ = d1 + (e0 - d1) * k / 5, d1 + (e0 - d1) * (k + 1) / 5
        b.box("paint-white", g, a_ + .06, c_ - .06, .02, .06, fl + .1, top - .08, "k")
        b.box("metal-dark", g, a_ - .04, a_ + .04, 0, .1, fl, top, "ktb")
    b.box("metal-dark", g, e0 - .04, e0 + .04, 0, .1, fl, top, "ktb")
    for a_, c_ in ((d0, d0 + .08), (d1 - .12, d1 - .04)):
        b.box("metal-dark", g, a_, c_, .02, .1, fl, top, "ktb")
    for k in range(9):  # slatted door
        zz = fl + .1 + k * (top - fl - .2) / 9
        b.box("metal-dark", g, d0 + .08, d1 - .12, .02, .07, zz, zz + .2, "klr")
    b.box("concrete-dark", g, e0 + .04, e0 + 1.3, .02, .03, fl, 2.6, "kb")  # standing open
    b.box("metal-dark", g, e0 + 1.3, x1 - .3, .02, .08, fl, 2.55, "kb")
    for zz in (.55, 1.25, 1.85):
        b.box("glass-window", g, e0 + 1.42, x1 - .42, .08, .09, fl + zz, fl + zz + .45, "k")
    b.box("metal-dark", g, e0, x1 - .3, .02, .1, 2.6, 2.7, "klr")
    # Two broad treads at the open door, a ramp with a dark rail at the left end, stepped white benches with square holes beside it.
    for k in range(2):
        b.box("paving-steps", f, e0 - .2, x1 - .3, out, out + .7 - .35 * k, fl * k / 2, fl * (k + 1) / 2, "kb")
    q0, q1 = x0 + .35, x0 + 1.95
    b.ramp(f, q0, q1, out, 4.6, fl)
    P = f.p
    for s in (q0, q1):
        b.beam("metal-dark", P(s, out, fl + .95), P(s, 4.5, .97), .025)
        b.beam("metal-dark", P(s, out, fl + .12), P(s, 4.5, .14), .015)
        for k in range(15):
            d = out + .05 + (4.4 - out) * k / 14
            zz = fl * (4.6 - d) / (4.6 - out)
            b.beam("metal-dark", P(s, d, zz + .02), P(s, d + (.14 if k % 2 else -.0), zz + .94), .012)
        b.box("paint-orange", f, s - .03, s + .03, 4.47, 4.53, 0, 1.0, "b")
    for k in range(2):
        a_, d_, zt = q1 + .15, out + .2 + 1.75 * k, .8 - .3 * k
        b.box("plaster-white", f, a_, a_ + .45, d_, d_ + 1.7, 0, zt, "b")
        for j in range(4):
            for row in range(2 - k):
                h0, m_ = .15 + .32 * row, d_ + .22 + .4 * j
                b.box("concrete-dark", f, a_ + .45, a_ + .455, m_, m_ + .24, h0, h0 + .2, "kftb")
    # Pale green side walls with green doors along the lane.
    for k, w in ((0, Wall(cut4, p[5])), (2, Wall(p[0], cut0))):
        ds = [w.L * .3, w.L * .72] if k == 0 else [w.L * .5]
        drs = [dict(s0=s - .65, s1=s + .65, z0=.15, z1=2.5, kind="door", fill="paint-door-green", cols=1, depth=.2, reveal="paint-pale-green") for s in ds]
        facade.window_wall(b, w, "paint-pale-green", 0, H, [.4, 4.3], parts.bays(w, 1, 1, 3.0), 1.4, 1.1, 1.3, drs, "flat", hood_out=.45, ac=.3,
                           skip=lambda s, k, ds=ds: k == 0 and any(abs(s - x) < 1.5 for x in ds))
        b.box("concrete-dark", w, 0, w.L, 0, .05, 0, .3, "kb")
        if k == 0:  # bright green wedge at the corner, wider at the top
            b.face("paint-green", w.p(w.L - .5, .012, .3), w.p(w.L - .02, .012, .3), w.p(w.L - .02, .012, 3.9), w.p(w.L - 1.1, .012, 3.9))
        b.downpipe(w, .35 if k else w.L - 1.6, roof)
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


def grey_bay(b, w, q0, q1, z0, top, fh):
    """Projecting grey bay above head height with two rows of three deep square windows."""
    m, out = "concrete-bay", 1.15
    o = w.out(out)
    bay = Wall(o.xy(q0), o.xy(q1))
    size = min(2.2, (bay.L - 1.6) / 3)
    b.wall(m, bay, z0, top, [dict(s0=c - size / 2, s1=c + size / 2, z0=z, z1=z + size, cols=2, rows=2, depth=.75, reveal=m, frame="metal-dark")
                             for c in (bay.L * .2, bay.L * .5, bay.L * .8) for z in (z0 + .75, z0 + fh + .85)])
    for x, side in ((q0, "r"), (q1, "l")):
        b.box(m, w, x - .001, x + .001, 0, out, z0, top, "fktb" + side)
    b.box(m, w, q0, q1, 0, out, z0, z0 + .001, "fklrt")
    b.box(m, w, q0, q1, -.4, out, top - .02, top, "b")
    b.box(m, w, q0, q1, -.4, -.38, top - .45, top, "ftblr")


def new_cis(t):
    """Three storeys. Facing the front, from left to right: a plain grey bay at the far end, white bays with beige upright
    strips, a tall dark glass strip over a recessed entrance, white bays, the grey bay that carries the name, white bays."""
    b = t.start(t.seen_colours())
    b.colours |= {"paint-strip": t.look["trim"], "paint-accent": t.look["trim"], "concrete-trim": "#c9c5ba", "concrete-bay": t.look["accent"]}
    i = t.front
    n = len(t.poly)
    face = edges(t.poly)[i].n
    left = max((k for k in range(n) if k != i and sum(x * y for x, y in zip(edges(t.poly)[k].n, face)) > .9), key=lambda k: edges(t.poly)[k].L)
    end = max((k for k in range(n) if sum(x * y for x, y in zip(edges(t.poly)[k].u, face)) < -.9 and edges(t.poly)[k].L > 6), key=lambda k: edges(t.poly)[k].L)
    z0, top = PLINTH + t.fh - .35, t.H + .35

    def bays(t, w, ops, q0, q1, g0, g1):
        """White bays with strips, pairs of AC units on the ground and potted palms; leaves q and g free."""
        at = parts.bays(w, 1, 1, 3.3)
        for x in at:
            for k, z in enumerate(t.floors):
                if (k and x + 1.0 > q0 and x - 1.0 < q1) or (x + 1.0 > g0 and x - 1.0 < g1):
                    continue
                ops.append(dict(s0=x - .75, s1=x + .75, z0=z + .9, z1=z + 2.5, depth=.2, ajar=b.rng.random() < .15))
                b.sill(w, x - .75, x + .75, z + .9, "plaster-white")
                if k == 0:
                    b.ac(w, x - .5, .12, .3)
                    b.ac(w, x + .55, .12, .3)
                elif b.rng.random() < .1:
                    b.ac(w, x + .2, z + .12)
        b.wall("plaster-wall", w, 0, t.H, ops)
        for x in at:
            c = x + 1.65
            if c < w.L - .4 and not g0 - .3 < c < g1 + .3:
                b.box("paint-strip", w, c - .3, c + .3, 0, .1, 0, z0 if q0 - .3 < c < q1 + .3 else t.H - .15, "kb")
                pot_palm(b, w.xy(c, .75), b.rng.uniform(.85, 1.2))

    def front(t, w, _, doors):
        s = min(max(t.doors[i][0] - 2.2, 4.4), w.L - 16)
        g0, g1 = s - 2.0, s + 2.0
        q0 = min(g1 + 4.3, w.L - 8.6)
        q1 = q0 + 5.5  # white bays go on beyond the bay with the name
        ops = [dict(s0=g0, s1=g1, z0=0, z1=3.3, kind="plain", depth=2.0, fill="glass-window", reveal="tile-grey"),
               dict(s0=g0, s1=g1, z0=3.75, z1=t.roof - .1, depth=.25, cols=4, rows=7, frame="metal-dark", reveal="concrete-bay")]
        bays(t, w, ops, q0, q1, g0, g1)
        grey_bay(b, w, q0, q1, z0, top, t.fh)
        for k in range(3):  # grey marble steps inside the recess, frames, a flat hood
            b.box("tile-grey", w, g0, g1, -2.0, .55 - .3 * k, PLINTH * k / 3, PLINTH * (k + 1) / 3, "kb")
        for x in (g0 + .05, s - .95, s, s + .95, g1 - .05):
            b.box("metal-dark", w, x - .04, x + .04, -2.0, -1.9, PLINTH, 3.3, "ktb")
        b.box("metal-dark", w, g0, g1, -2.0, -1.91, 2.6, 2.68, "klr")
        b.box("plaster-white", w, g0, g1, -2.0, 0, 3.24, 3.3, "tfklr")
        b.box("concrete-bay", w, g0 - .3, g1 + .3, 0, .9, 3.35, 3.7, "k")
        t.taken.append((w.xy(s, -1), 2.5))

    def far(t, w, _, doors):
        q1 = min(7.6, w.L - 1)
        bays(t, w, [], .5, q1, -9, -9)
        grey_bay(b, w, .5, q1, z0, top, t.fh)

    def grey_end(t, w, k, doors):
        ops = [dict(s0=s - .65, s1=s + .65, z0=z + .95, z1=z + 2.4, depth=.2) for s in parts.bays(w, 1, 1, 3.3) for z in t.floors]
        b.wall("concrete-bay", w, 0, t.H, ops)

    shell(t, spec(bay=3.1, ww=1.35, wh=1.45, hood="flat", hood_out=.35, band=False, strips=2, porch="slab", ac=.28, vents=8, solar=8, roof_ac=6,
                  tanks=("lying", "lying"), walls={left: far, end: grey_end, i: front}, no_porch=(i,)))
    return "white with grey bays and a glass entrance"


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
    a white spiral stair. The garden in front belongs to the environment (lib/garden.py)."""
    b = t.start(t.seen_colours(), 8.6, .5)
    b.colours |= {"roof-lean": "#d9c787"}
    front, back = 9, 4  # the yellow entrance faces the fountain garden and the roundabout
    box = {front, 4, 5, 6, 7, 8}
    t.taken = []
    main = Wall(t.poly[front], t.poly[0])
    t.doors = {front: [main.L / 2], back: [math.dist(t.poly[4], t.poly[5]) / 2]}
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
        if i == back:  # plain glass door towards the median road
            q = min(max(t.doors[back][0], 1.5), w.L - 1.5)
            ops = [o for o in ops if o["s1"] < q - 1.2 or o["s0"] > q + 1.2] + [dict(s0=q - 1, s1=q + 1, z0=PLINTH, z1=2.8, kind="door", fill="glass-window", cols=2, depth=.3, frame="metal-dark")]
            parts.steps(b, "paving-steps", w, q - 1.5, q + 1.5, 1.2, PLINTH)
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
    spec_ = spec(porch="slab", band=False, walls=plain)
    for i, w in enumerate(edges(t.poly)):
        spec_["walls"][i](t, w, i, [])
    facade.flat_roof(b, "plaster-wall", t.poly, t.roof, t.H)
    b.ring("plaster-white", t.poly, -.3, .75, t.H - .02, t.H + .26, "")
    facade.clutter(b, t.poly, t.roof, 1, ("lying", "lying"), 6, 5, 0, "plaster-wall")
    # Spiral stair on the back annex.
    w = Wall(t.poly[5], t.poly[6])  # north-west side
    c = w.xy(1.5, 1.35)
    b.spiral_stair(c, 5.4, 1.05)
    b.box("metal-white", w, .8, 2.3, 0, .6, 5.32, 5.4, "k")
    return "beige box with a yellow ribbed band"


# --- Students Facilities Centre -------------------------------------------------------------------------
def chair(b, w, s, d, mat, z=PLINTH):
    for i in (-.2, .17):
        for j in (-.2, .17):
            b.box(mat, w, s + i, s + i + .03, d + j, d + j + .03, z, z + .43, "tb")
    b.box(mat, w, s - .22, s + .22, d - .22, d + .22, z + .43, z + .46, "")
    b.box(mat, w, s - .2, s + .2, d - .24, d - .2, z + .46, z + .85, "b")


# --- Water tower ------------------------------------------------------------------------------------------
def water_tower(t):
    """Large eight-sided tan tank on a tall pale concrete frame with cross beams and a zigzag stair."""
    wall, trim, accent, window = t.seen_colours()
    b = t.start((wall, trim, accent, window))
    b.colours |= {"concrete-tank": wall, "concrete-frame": trim}
    p = t.poly
    c = (sum(q[0] for q in p) / 4, sum(q[1] for q in p) / 4)
    pl = edge_plan(t, t.front)
    w, u = pl.w, pl.w.u
    half, top, m, step = 2.55, 30.0, "concrete-frame", 2.5  # about 37 m in all, from the aerial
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
        b.flight(w, s0 + a, s0 + e, d0 + y, d0 + y + .8, z, z1, m, True, 10)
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
    b.ring("concrete-rib", hi, -.25, .16, zc, zc + .25, "")
    b.polygon(mid, ring(r1 - .2), zc + .02)  # roof slab with a round opening under a cage
    b.cylinder(mid, c, 1.25, zc + .02, zc + .4, 16, top=False)
    b.cylinder("concrete-dark", c, 1.18, zc + .1, zc + .3, 16)
    for k in range(8):
        a = math.pi * k / 4
        q = [(c[0] + x * math.cos(a), c[1] + x * math.sin(a), z) for x, z in ((1.2, zc + .4), (1.0, zc + 1.2), (0, zc + 1.6))]
        b.beam("metal-pipe", q[0], q[1], .025)
        b.beam("metal-pipe", q[1], q[2], .025)
    b.prism("paving-steps", p, 0, .1)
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

    a, c = sorted(long_edges(t)[:2], key=lambda i: edge_plan(t, i).w.n[1])  # corridors on the south side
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


SPECIAL = {"csit": csit, "mechanical": mechanical, "building-16": ribbed_roof, "building-41": covered_walk, "electrical-labs": vault_labs, "mechanical-labs-1": vault_labs, "mechanical-labs-2": vault_labs, "survey-lab": vault_labs,
           "civil-labs-row": vault_labs, "cis-labs": cis_labs, "building-04": new_cis, "building-03": white_corner,
           "sports-cafeteria": dms_cafeteria, "building-53": water_tower}
