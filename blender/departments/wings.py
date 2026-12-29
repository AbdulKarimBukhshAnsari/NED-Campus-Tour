"""Buildings built or corrected after the last vlog round (research/vlogs/departments.json): the Electronic, Textile, Petroleum
and Environmental groups, the workshops, and the small blocks that were only seen from the air."""
import math

import facade
import geom
import parts
from block import PLINTH, entrance, shell
from builder import Wall, edges
from specs import SPECS, spec

DARK = "concrete-dark"


def facing(t, deg, least=3.0, tol=20):
    """Free edges that look towards deg (degrees from east), the longest first."""
    a = (math.cos(math.radians(deg)), math.sin(math.radians(deg)))
    e = edges(t.poly)
    r = [i for i, w in enumerate(e) if i not in t.tags and w.L >= least and w.n[0] * a[0] + w.n[1] * a[1] > math.cos(math.radians(tol))]
    return sorted(r, key=lambda i: -e[i].L)


def hooded(**k):
    """Cream-yellow wall, a grey band at every floor, windows in pairs under sloping grey hoods."""
    return spec(**dict(bay=3.6, ww=.85, wh=1.5, pair=True, hood="slope", hood_out=.6, band=True, porch="slab", ac=.12, vents=5) | k)


def pairs(t, w, i, doors, free=(), bay=3.6, ops=(), least=0, hood="slope", mat="concrete-trim", ww=.85, floors=None, ac=.12, sills=True):
    """The windows of hooded() on a wall that keeps some stretches free. free: (from, to) along the wall."""
    b = t.b
    at = [s for s in parts.bays(w, *t.margins(i), bay * t.scale) if not any(a < s + ww + .3 and s - ww - .3 < c for a, c in free) and not t.blocked(w, s - ww, s + ww)]
    near = [s + o * (ww / 2 + .09) for s in at for o in (-1, 1)]
    facade.window_wall(b, w, "plaster-wall", 0, t.H, floors or t.floors, near, ww, .95, 1.5, [*doors, *ops], hood, ac=ac if t.lod < 2 else 0, trim=mat, sills=sills,
                       skip=lambda s, k: k == 0 and doors and t.cut[0] < s + ww / 2 and s - ww / 2 < t.cut[1])
    return at


def bands(t, w, mat="concrete-trim", out=.13):
    for z in t.floors[1:]:
        t.b.box(mat, w, 0, w.L, 0, out, z - .36, z - .04, "k")


def stair_slats(b, w, s0, s1, top):
    """Stair box: a tall opening behind close upright slats. Returns the opening."""
    n = max(3, round((s1 - s0) / .3))
    for k in range(n + 1):
        s = s0 + (s1 - s0) * k / n
        b.box("concrete-trim", w, s - .05, s + .05, -.12, .14, PLINTH + .1, top, "ktb")
    return dict(s0=s0, s1=s1, z0=PLINTH + .1, z1=top, kind="plain", depth=.5, fill=DARK, reveal="plaster-wall")


def court_walk(want, **k):
    """Open corridors along the given edges: square openings, cream piers, pale sills."""
    return spec(**dict(bay=3.5, ww=1.6, wh=1.4, hood="slope", band=True, porch="small", gallery=want, room=3.5, post="plaster-wall", ac=.08, vents=5) | k)


# --- Electronic ---------------------------------------------------------------------------------------------------------------
ELECTRONIC = ("#e8dcb2", "#9b9183", "#9b9183", "#4b4a45")


def electronic_west(t):
    """The long yard front: hooded windows, grey bands, a deeper band over the ground floor that carries the name, a tall
    panel of diamond blocks beside the door."""
    b = t.start(ELECTRONIC)
    i = facing(t, -149)[0]

    def front(t, w, j, doors):
        d = doors[0]
        a = d["s1"] + 1.5
        t.cut = (t.cut[0], a + 2.8)
        top = t.roof - .4
        pairs(t, w, j, doors, [(a - .5, a + 2.8)],
              ops=[dict(s0=a, s1=a + 2.4, z0=PLINTH + .4, z1=top, kind="plain", depth=.35, fill=DARK)])
        b.lattice(w, a, a + 2.4, PLINTH + .4, top, -.04, .55, "concrete-trim", .07)
        parts.surround(b, "concrete-trim", w, a, a + 2.4, PLINTH + .4, top, .22, .14)
        z = t.floors[1]
        b.box("concrete-trim", w, 0, a - .2, 0, .16, z - .5, z + .32, "k")  # the app writes the name here
        facade.drains(b, w, [.4, w.L - .4], t.roof)
    shell(t, hooded(walls={i: front}, hood="cheeks" if t.lod < 1 else "slope", vents=6, roof_ac=3))
    return "long hooded yard front"


def electronic_north_side(t):
    """electronic-1, the short wing towards CIS."""
    t.start(ELECTRONIC)
    shell(t, hooded(vents=3, stairs=0, tanks=("lying",)))
    return "short hooded wing"


def telecom(t):
    """Telecommunications: hooded windows and grey bands, a taller blank stair block at the right-hand end, a framed name panel
    beside the door, steps with a steel rail, a white strip along the roof edge. Paired square windows and solar panels
    on the south-east side."""
    b = t.start(("#e9dfc0", "#a79f92", "#a79f92", "#3f4040"))
    f = next(i for i in facing(t, -148) if i in t.doors)
    se = facing(t, -58, 15)[0]

    def front(t, w, i, doors):
        d = doors[0]
        x = w.L - 4.2
        name = d["s0"] - 3.6
        t.cut = (min(t.cut[0], name - .5), t.cut[1])  # no ground-floor window behind the panel
        pairs(t, w, i, doors, [(x - .2, w.L)])
        bands(t, w)
        b.box("plaster-wall", w, x, w.L + .02, -4.4, .22, 0, t.H + 2.5, "b")  # stair block
        b.box("concrete-trim", w, x - .1, w.L + .1, -4.5, .32, t.H + 2.5, t.H + 2.68, "")
        z = PLINTH + 1.2
        b.box("concrete-trim", w, name - .1, name + 2.9, 0, .1, z - .1, z + 1.5, "k")
        b.box("plaster-white", w, name, name + 2.8, .1, .13, z, z + 1.4, "k")
        b.box("paint-white", w, .4, x - .3, .02, .07, t.roof - .1, t.H - .12, "k")
        b.slope_rail(w, d["s1"] + .9, .1, PLINTH, 1.5, 0)
        t.taken.append((w.xy(x + 2, -2.2), 3.4))

    def square(t, w, i, doors):
        at = parts.bays(w, 1.2, 1.2, 3.4 * t.scale)
        facade.window_wall(b, w, "plaster-wall", 0, t.H, t.floors, [s + o * .6 for s in at for o in (-1, 1)], 1.0, 1.0, 1.0, doors, None, ac=.1)
        facade.drains(b, w, [.4, w.L - .4], t.roof)
    shell(t, hooded(walls={f: front, se: square}, band=False, solar=5, vents=3))
    return "hooded front with a taller stair block"


def electronic_labs(t):
    """L-shaped range with open corridors on both court sides, piers and pale sills, a cream stair head at the north corner."""
    t.start(("#e3dcc6", "#cfc8b4", "#cfc8b4", "#3f4040"))
    want = facing(t, -148, 15)[:1] + facing(t, 122, 15)[:1]
    shell(t, court_walk(want, hood="flat", vents=6))
    return "two open corridors round the court"


def electronic_spine(t):
    t.start(("#e3dcc6", "#b9b09c", "#b9b09c", "#3f4040"))
    shell(t, court_walk(facing(t, 30, 8)[:1], hood="flat", band=False, stairs=0, vents=5, tanks=(), ac=.05))
    return "low link with an open corridor"


def electronic_north(t):
    t.start(("#e6dfca", "#cfc8b4", "#cfc8b4", "#3f4040"))
    shell(t, court_walk(facing(t, -57, 8)[:1], hood="flat", band=False, vents=5))
    return "open corridor on the court side"


# --- Textile and Petroleum ------------------------------------------------------------------------------------------------------
TEXTILE = ("#e9d9a0", "#958b80", "#958b80", "#4a453c")


def textile(t):
    """Front block. On the south-west side, from the left: a stair box behind close grey slats, the recessed door under a
    small blue sign with a tall panel of diamond blocks above it and a paved ramp, then hooded pairs of windows."""
    b = t.start(TEXTILE)
    i = facing(t, -148, 10)[0]

    def front(t, w, j, doors):
        g0, g1 = 3.0, 5.4
        top, low = t.roof - .4, 3.5
        ops = [stair_slats(b, w, .7, 2.5, top),
               dict(s0=g0, s1=g1, z0=0, z1=2.95, kind="plain", depth=1.5, fill="glass-window", reveal="plaster-wall"),
               dict(s0=g0, s1=g1, z0=low, z1=top, kind="plain", depth=.35, fill=DARK)]
        b.lattice(w, g0, g1, low, top, -.04, .55, "concrete-trim", .07)
        parts.surround(b, "concrete-trim", w, g0, g1, low, top, .2, .12)
        b.box("paint-blue", w, g0 + .1, g1 - .1, 0, .08, 2.98, 3.32, "k")
        for x in (g0 + .05, (g0 + g1) / 2, g1 - .05):
            b.box("metal-dark", w, x - .04, x + .04, -1.5, -1.42, PLINTH, 2.95, "ktb")
        b.box("paving-steps", w, g0, g1, -1.5, 0, 0, PLINTH, "kb")
        b.ramp(w, g0 + .1, g1 - .1, 0, t.limit_out(w, 4.2, 2.6), PLINTH)
        pairs(t, w, j, doors, [(0, 5.8)], ops=ops)
        bands(t, w)
    shell(t, hooded(walls={i: front}, vents=5, porch="small", tanks=("lying", "lying")))
    return "hooded pairs, slatted stair box and a diamond panel"


def textile_wing(t):
    """textile-west and textile-east. The east wing has deeper hoods between cream piers and more AC units."""
    east = t.id == "textile-east"
    t.start(TEXTILE)
    shell(t, hooded(vents=6 if east else 2, stairs=int(east), porch="small", tanks=("lying",) if east else (),
                    **dict(hood="cheeks" if t.lod < 1 else "slope", hood_out=.75, ac=.25, piers=(.3, .2), pier="plaster-wall") if east else {}))
    return "hooded pairs of windows"


def textile_court(t):
    """textile-2: three floors of open corridor on slim cream posts with two grey rails, dark doors, a thick grey roof band."""
    b = t.start(("#dccfa4", "#8d8a86", "#8d8a86", "#2f2d2b"))
    b.colours |= {"wood-door": "#3a332c"}
    i = facing(t, -58, 8)[0]
    shell(t, hooded(gallery=[i], rails=2, post="plaster-wall", room=3.2, bay=3.4, stairs=1, tanks=("lying",), porch="small", vents=2))
    b.box("concrete-trim", edges(t.poly)[i], 0, edges(t.poly)[i].L, 0, .1, t.roof - .35, t.H - .1, "k")
    return "three open corridors with double rails"


def textile_hall(t):
    """One tall workshop hall with a low office strip across the north-west end. textile-labs-1 has six wide bands of solar
    panels on the roof; textile-labs-2 shows six roof bays between thin ridges. White vents run down the middle of both."""
    solar = t.id == "textile-labs-1"
    b = t.start(("#dcd2b4", "#b9ae95", "#b9ae95", "#474a48") if solar else ("#d5ccb2", "#b5aa95", "#b5aa95", "#474a48"), 8.0, .6)
    b.colours |= {"roof-flat": "#b9ac98" if solar else "#b5aa9a", "glass-solar": "#5d6b80"}
    e = edges(t.poly)
    side = max(range(len(e)), key=lambda i: e[i].L)
    w = e[side]
    nw = min((w.a, w.b), key=lambda q: q[0])  # north-west end of the long side
    away = 1 if nw == w.a else -1
    u = (w.u[0] * away, w.u[1] * away)
    run = [(q[0] - nw[0]) * u[0] + (q[1] - nw[1]) * u[1] for q in t.poly]
    cut = min(run) + 5.2

    def part(keep):  # clip the outline across the hall
        out, n = [], len(t.poly)
        for i in range(n):
            (p, a), (q, c) = (t.poly[i], run[i]), (t.poly[(i + 1) % n], run[(i + 1) % n])
            if keep(a):
                out.append(p)
            if keep(a) != keep(c):
                k = (cut - a) / (c - a)
                out.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
        return out
    hall, strip = part(lambda x: x >= cut), part(lambda x: x < cut)
    for poly, H, tall in ((hall, 8.0, True), (strip, 3.9, False)):
        for i, f in enumerate(edges(poly)):
            if f.L < .3:
                continue
            on_cut = all(abs((q[0] - nw[0]) * u[0] + (q[1] - nw[1]) * u[1] - cut) < .1 for q in (f.a, f.b))
            if on_cut:
                if tall:
                    b.wall("plaster-wall", f, 3.0, H)
                continue
            ops, t.cut = [], (0, 0)
            door = next((s for k, v in t.doors.items() for s in [(e[k].xy(v[0])[0] - f.a[0]) * f.u[0] + (e[k].xy(v[0])[1] - f.a[1]) * f.u[1]]
                         if abs((e[k].xy(v[0])[0] - f.a[0]) * f.n[0] + (e[k].xy(v[0])[1] - f.a[1]) * f.n[1]) < .1 and 0 < s < f.L), None)
            if door:
                s = min(max(door, 2.2), f.L - 2.2)
                ops.append(dict(s0=s - 1.5, s1=s + 1.5, z0=.12, z1=3.4, kind="shutter", fill="metal-dark", depth=.25))
                b.box("concrete-trim", f, s - 1.9, s + 1.9, 0, .8, 3.55, 3.68, "k")
                t.cut = (s - 1.9, s + 1.9)
            if tall:
                at = parts.bays(f, 1.2, 1.2, 4.6 * t.scale) if f.L > 8 else []
                ops += [dict(s0=x - 1.1, s1=x + 1.1, z0=5.3, z1=6.4, depth=.2, cols=3) for x in at if not t.blocked(f, x - 1, x + 1)]
                for x in at:
                    c = x + 2.3 * t.scale
                    if c < f.L - .4 and not (t.cut[0] < c < t.cut[1]):
                        b.box("concrete-trim", f, c - .16, c + .16, 0, .18, 0, H - .2, "kb")
            elif f.L < 5 or t.blocked(f, 1, f.L - 1):
                pass  # the end wall is blank
            b.wall("plaster-wall", f, 0, H, ops)
            b.box(DARK, f, 0, f.L, 0, .045, 0, PLINTH - .05, "kb")
            facade.drains(b, f, [f.L - .4] if f.L > 6 else [], H - .6)
        facade.flat_roof(b, "plaster-wall", poly, H - .6, H)
    # Roof of the hall: s across, from the long side w; x along, from the cut.
    deep, long = 21.0, max(run) - cut
    z = t.roof
    back = Wall((nw[0], nw[1]), (nw[0] + u[0], nw[1] + u[1]))
    sign = 1 if geom.inside(hall, back.xy(cut + 5, 3)) else -1
    for k in range(6):
        a, c = cut + .9 + (long - 1.8) * k / 6, cut + .9 + (long - 1.8) * (k + 1) / 6
        for d0, d1 in ((1.0, deep / 2 - .9), (deep / 2 + .9, deep - 1.0)):
            d0, d1 = sorted((sign * d0, sign * d1))
            pts = [back.xy(x, d) for x in (a + .5, c - .5) for d in (d0, d1)]
            if solar and all(geom.inside(hall, q) for q in pts):
                n = 4
                for j in range(n):
                    p0, p1 = d0 + (d1 - d0) * j / n + .04, d0 + (d1 - d0) * (j + 1) / n - .04
                    b.box("glass-solar", back, a + .5, c - .5, p0, p1, z + .28, z + .33, "b")
                b.box("metal-frame", back, a + .47, c - .47, d0, d1, z + .2, z + .27, "b")
        if k and not solar:
            d0, d1 = sorted((sign * .5, sign * (deep - .5)))
            b.box("concrete-trim", back, a - .1, a + .1, d0, d1, z, z + .22, "b")
        for x in ((a + c) / 2 - 1.8, (a + c) / 2 + 1.8):
            q = back.xy(x, sign * deep / 2)
            if geom.inside(hall, q):
                b.vent(q, u, z, .5)
    return "tall workshop hall with solar bands" if solar else "tall workshop hall with roof ridges"


def screen_grid(t, w, doors=(), step=3.2, stair=False, mat="concrete-screen", depth=.6):
    """Concrete grid filled on every floor with patterned screens. stair: a narrow outside stair in front of one bay."""
    b = t.b
    n = max(1, round((w.L - .6) / (step * t.scale)))
    st, ops = (w.L - .6) / n, []
    gap = t.cut if doors else (0, 0)
    for k, z in enumerate(t.floors):
        for j in range(n):
            a, c = .3 + st * j + .14, .3 + st * (j + 1) - .14
            if (k == 0 and doors and a < gap[1] and c > gap[0]) or t.blocked(w, a, c):
                continue
            ops.append(dict(s0=a, s1=c, z0=z + .5, z1=z + t.fh - .5, kind="plain", depth=depth, fill="plaster-back", reveal="plaster-wall"))
            b.lattice(w, a, c, z + .5, z + t.fh - .5, -.03, (.62, .85, 1.1)[t.lod], mat, .11)
    b.wall("plaster-wall", w, 0, t.H, [*doors, *ops])
    for j in range(n + 1):
        s = .3 + st * j
        b.box("concrete-trim", w, s - .12, s + .12, 0, .16, PLINTH + 3.3 if doors and gap[0] < s < gap[1] else 0, t.roof, "kb")
    for z in (*t.floors[1:], t.roof):
        b.box("concrete-trim", w, 0, w.L, 0, .1, z - .42, z - .28, "k")
    if stair:
        s = .3 + st * (n // 3)
        for k in range(t.levels - 1):
            z0, z1 = (0 if k == 0 else t.floors[k]), t.floors[k + 1]
            b.flight(w, s, s + st * 1.6, .18, 1.0, z0, z1, "concrete-raw", rail=t.lod < 2, n=9)
            b.box("concrete-raw", w, s + st * 1.6, s + st * 1.6 + 1, .18, 1.0, z1 - .15, z1, "k")


def petroleum_1(t):
    """Long narrow wing: a cream grid of patterned screens towards petroleum-labs, dark recessed openings at the road end."""
    b = t.start(("#d9cda8", "#dcd6c6", "#a59c8d", "#4b4f50"))
    b.colours |= {"concrete-screen": "#b9ae98", "plaster-back": "#9a9384"}
    garden, road = facing(t, 32, 10)[0], facing(t, -58)[0]

    def end(t, w, i, doors):
        ops = [dict(s0=.8, s1=w.L - .8, z0=z + .9, z1=z + 2.5, kind="plain", depth=.9, fill=DARK, reveal="plaster-wall") for z in t.floors[1:]]
        b.wall("plaster-wall", w, 0, t.H, [*doors, *ops])
        bands(t, w)
    shell(t, hooded(walls={garden: lambda t, w, i, doors: screen_grid(t, w, doors, stair=True), road: end}, hood=None, ww=.7, wh=1.1, porch="small", vents=7, tanks=("lying",)))
    return "cream grid with patterned screens"


def petroleum_3(t):
    """West wing: hooded pairs and grey bands towards Textile, small dark windows to the court."""
    b = t.start(("#e9d9a0", "#958b80", "#958b80", "#4b4f50"))
    court = facing(t, 32, 8)[:1]

    def small(t, w, i, doors):
        facade.window_wall(b, w, "plaster-wall", 0, t.H, t.floors, parts.bays(w, 1, 1, 2.6), .8, 1.2, .9, doors, None)
    shell(t, hooded(walls=dict.fromkeys(court, small), vents=3, stairs=0, tanks=("lying",)))
    return "hooded pairs towards the avenue"


def petroleum_4(t):
    t.start(("#d8cfb6", "#b9b09c", "#b9b09c", "#4b4f50"))
    shell(t, spec(bay=3.6, ww=1.4, hood="flat", band=False, porch="small", stairs=0, vents=4, tanks=(), ac=.08))
    return "plain low range"


def petroleum_labs(t):
    """Garden side: two open corridors on round grey columns with white solid rails and a white outside stair; the far half
    of the same side has tall slanted concrete fins under a deep roof edge. A small white stair annex at the road end."""
    b = t.start(("#e6d9a6", "#c0b8a6", "#8f8b83", "#4b4f50"))
    b.colours |= {"concrete-column": "#8f8c86", "wood-door": "#8a8c8c"}
    g = facing(t, -148, 20)[0]
    w = edges(t.poly)[g]  # s=0 is the far end, s=L the road end
    m = w.L * .42
    t.poly = [*t.poly[:g + 1], w.xy(m), *t.poly[g + 1:]]
    t.reshape(t.poly)
    t.tags = {-1: None}  # use the wall lines that allow two edges in one line
    fins, walk = g, g + 1
    road = facing(t, -58, 10)[0]

    def slanted(t, f, i, doors):
        n = max(5, round((f.L - .8) / (1.9 * t.scale)))
        ops = [dict(s0=s - .6, s1=s + .6, z0=z + 1.0, z1=z + 2.3, depth=.2) for s in parts.bays(f, 1, 1, 3.8 * t.scale) for z in t.floors]
        in_ = f.out(-1.1)
        b.wall("plaster-wall", in_, 0, t.roof, ops)
        b.box("concrete-trim", f, 0, f.L, -1.1, .55, t.roof - .25, t.roof + .1, "k")
        b.box("plaster-wall", f, 0, f.L, -.2, 0, t.roof + .1, t.H, "kb")
        for s in (0, f.L - .2):
            b.box("plaster-wall", f, s, s + .2, -1.1, 0, 0, t.roof - .25, "tb")
        for k in range(n + 1):  # upright plates that lean outward from the foot of the wall to the roof edge
            s = .5 + (f.L - 1.0) * k / n
            q = [(-.75, 0), (-.25, 0), (.5, t.roof - .25), (0, t.roof - .25)]
            for x, flip in ((s - .09, 1), (s + .09, 0)):
                pts = [f.p(x, d, z) for d, z in q]
                b.face("concrete-raw", *(pts if not flip else pts[::-1]))
            for a, c in ((1, 2), (3, 0)):
                (d0, z0), (d1, z1) = q[a], q[c]
                b.face("concrete-raw", f.p(s - .09, d0, z0), f.p(s + .09, d0, z0), f.p(s + .09, d1, z1), f.p(s - .09, d1, z1))
        b.box("concrete-dark", f, 0, f.L, -1.1, 0, 0, .06, "kb")

    def end(t, f, i, doors):
        b.wall("plaster-wall", f, 0, t.H, [*doors, *(dict(s0=s - .7, s1=s + .7, z0=z + 1, z1=z + 2.3, depth=.2) for s in parts.bays(f, 5.5, 1, 3.6) for z in t.floors)])
        b.box("plaster-white", f, .05, 4.4, -3.4, .12, 0, t.H + 1.0, "b")
        b.box("concrete-trim", f, -.02, 4.5, -3.5, .2, t.H + 1.0, t.H + 1.14, "")
        t.taken.append((f.xy(2, -1.7), 3))
    shell(t, spec(bay=3.8, ww=1.8, hood="flat", band=True, porch="slab", vents=8, tanks=("lying", "box"), gallery=[walk], room=3.8, round="concrete-column",
                  rail="plaster-white", walls={fins: slanted, road: end}))
    f = edges(t.poly)[walk]
    b.flight(f, f.L - 9.6, f.L - 4.6, .1, 1.0, 0, t.floors[1], "plaster-white", rail=t.lod < 2, n=14)
    b.box("plaster-white", f, f.L - 4.6, f.L - 3.4, .06, 1.0, t.floors[1] - .16, t.floors[1], "k")
    return "open corridors on round columns, slanted fins"


# --- Environmental --------------------------------------------------------------------------------------------------------------
def environmental_2(t):
    """U round a grass court. Patterned screens in three bands towards CIS and on the north end; cream piers, grey bands and
    windows under white hoods on the avenue side."""
    b = t.start(("#ddcda3", "#a39a8a", "#8d8064", "#5b5444"))
    b.colours |= {"concrete-screen": "#cdbb93", "plaster-back": "#e4e1d8"}
    screens = facing(t, 31, 45)[:1] + facing(t, 122, 25)[:1]
    ends, avenue = facing(t, -59, 5), facing(t, -149, 25)
    avenue = [i for i in avenue if edges(t.poly)[i].L < 35][:1]

    def side(t, w, i, doors):
        at = pairs(t, w, i, doors, hood="slope", mat="plaster-white", ww=.95, bay=3.6)
        bands(t, w)
        for s in (.2, *((x + y) / 2 for x, y in zip(at, at[1:])), w.L - .2):
            b.box("plaster-wall", w, s - .2, s + .2, 0, .24, PLINTH + 3.3 if doors and t.cut[0] < s < t.cut[1] else 0, t.roof, "kb")
    walls = {i: (lambda t, w, i, doors: screen_grid(t, w, doors, 3.1, depth=.9)) for i in screens} | dict.fromkeys(avenue, side)
    shell(t, spec(bay=3.8, ww=1.5, hood="flat", hood_mat="plaster-white", band=True, porch="slab", vents=6, roof_ac=4, tanks=("lying", "lying"), walls=walls))
    e = edges(t.poly)[screens[0]]
    c = e.xy(e.L * .45, -4.5)
    b.cylinder("metal-pipe", c, .05, t.roof, t.roof + 1.1, 6)
    b.cylinder("metal-white", c, .1, t.roof + 1.1, t.roof + 1.45, 14, r1=.95, bottom=True, top=False)
    return "U round a court, screens towards CIS"


def economics(t):
    """environmental-1: strong dark parapet band all round. The car park side is blank on both sides of a recessed grey strip;
    the avenue side has narrow windows in deep hoods and a recessed stair with open landings."""
    b = t.start(("#e6d58f", "#77736c", "#77736c", "#4a4540"))
    car, avenue = facing(t, -59, 15)[0], t.front

    def strip(t, w, i, doors):
        c = w.L / 2
        ops = [dict(s0=c - 1.5, s1=c + 1.5, z0=PLINTH, z1=t.roof - .5, kind="plain", depth=.4, fill="concrete-trim", reveal="concrete-trim")]
        b.wall("plaster-wall", w, 0, t.H, ops)
        g = w.out(-.4)
        for z in t.floors:
            for x in (-.68, .68):
                b.box("glass-window", g, c + x - .5, c + x + .5, 0, .03, z + .9, z + 2.4, "kb")
                parts.surround(b, "metal-frame", g, c + x - .5, c + x + .5, z + .9, z + 2.4, .08, .05)
        facade.drains(b, w, [.4, w.L - .4], t.roof)

    def stair(t, w, i, doors):
        d = doors[0]
        s0, s1 = d["s0"] - .2, d["s1"] + .2
        z0 = t.floors[1] + .45
        ops = [dict(s0=s0, s1=s1, z0=z0, z1=t.roof - .5, kind="plain", depth=1.4, fill="plaster-back", reveal="plaster-wall")]
        for z in t.floors[2:]:
            b.box("concrete-trim", w, s0, s1, -1.4, -.05, z - .2, z, "klr")
        for z in (z0, *t.floors[2:]):
            b.rail(w, s0 + .03, s1 - .03, -.12, z, .9, "metal-dark", bars=3)
        pairs(t, w, i, doors, [(s0 - .3, s1 + .3)], ops=ops, hood="cheeks", ww=.75, bay=3.4)
    shell(t, spec(bay=3.4, ww=.75, wh=1.5, pair=True, hood="cheeks", hood_out=.7, band="roof", ac=.12, vents=4, roof_ac=3, walls={car: strip, avenue: stair}))
    for i, w in enumerate(edges(t.poly)):  # the band is deeper and darker than on the older blocks
        if not t.blocked(w, .5, w.L - .5, .8):
            b.box("concrete-trim", w, 0, w.L, 0, .16, t.roof - .55, t.H - .14, "k")
    return "yellow with a dark parapet band"


# --- Laboratories and workshops ----------------------------------------------------------------------------------------------------
def telecom_labs(t):
    """Flat grey roof, square windows in pairs along the upper floor, AC units along the roof edge, a raised white roof stair
    with a curved wall at the south end."""
    b = t.start(("#cfcdc4", "#e6e4dc", "#a9a69d", "#3f474c"))
    b.colours |= {"roof-flat": "#a9a29c"}
    own = {}

    def upper(t, w, i, doors):
        at = [s for s in parts.bays(w, 1, 1, 3.3 * t.scale) if not t.blocked(w, s - 1.2, s + 1.2)]
        near = [s + o * .65 for s in at for o in (-1, 1)]
        facade.window_wall(b, w, "plaster-wall", 0, t.H, t.floors[1:], near, 1.1, 1.0, 1.15, [*doors, *(
            dict(s0=s - .8, s1=s + .8, z0=PLINTH + 1.5, z1=PLINTH + 2.3, depth=.18) for s in at[::2] if not (doors and t.cut[0] < s + .9 and s - .9 < t.cut[1]))], None, ac=.12)
        bands(t, w)
    for i in range(len(t.poly)):
        own[i] = upper
    south = min(t.poly, key=lambda q: q[1])
    c0 = [sum(q[k] for q in t.poly) / len(t.poly) for k in (0, 1)]
    d = math.dist(south, c0)
    c = tuple(south[k] + (c0[k] - south[k]) * 6.5 / d for k in (0, 1))
    t.taken.append((c, 4))
    shell(t, spec(porch="slab", band=False, stairs=0, vents=7, roof_ac=2, tanks=("lying",), walls=own))
    u = edges(t.poly)[0].u
    b.free_box("plaster-white", c, u, 2.4, 1.5, t.roof, t.roof + 2.5)
    b.cylinder("plaster-white", (c[0] + u[0] * 2.4, c[1] + u[1] * 2.4), 1.5, t.roof, t.roof + 2.5, 14)
    b.free_box("concrete-trim", c, u, 2.5, 1.6, t.roof + 2.5, t.roof + 2.62)
    for w in edges(geom.offset(t.poly, -.75)):
        for s in parts.bays(w, 2, 2, 4.4)[:4 if t.lod < 2 else 2]:
            b.free_box("paint-ac", w.xy(s), w.u, .42, .17, t.roof + .1, t.roof + .72)
    return "flat block with paired square windows"


def industrial_labs(t):
    """Large plain roof; at the south corner a sunken open terrace with solid white walls and a concrete stair."""
    b = t.start(("#d5d2c8", "#e6e4dc", "#aaa79c", "#474c4c"))
    b.colours |= {"roof-flat": "#b5a79f"}
    k = min(range(len(t.poly)), key=lambda i: t.poly[i][1])
    p, e = t.poly, edges(t.poly)
    q0, q1 = e[k - 1].xy(e[k - 1].L - 6.5), e[k].xy(8.5)
    inner = (q0[0] + e[k].u[0] * 8.5, q0[1] + e[k].u[1] * 8.5)
    corner = [q0, p[k], q1, inner]
    t.reshape([*p[:k], q0, inner, q1, *p[k + 1:]])
    shell(t, spec(bay=5.2, ww=1.6, hood="flat", band=False, porch="slab", ac=.06, vents=9, tanks=("lying",), stairs=1, roof_ac=1))
    z = t.floors[1]
    for i, w in enumerate(edges(corner)[:2]):
        b.wall("plaster-white", w, 0, z + 1.1)
        b.box("concrete-trim", w, 0, w.L, -.22, .05, z + 1.1, z + 1.2, "")
        b.face("plaster-white", w.p(w.L, -.2, z), w.p(0, -.2, z), w.p(0, -.2, z + 1.1), w.p(w.L, -.2, z + 1.1))
        b.box(DARK, w, 0, w.L, 0, .045, 0, PLINTH - .05, "kb")
    b.polygon("concrete-raw", corner, z)
    s = Wall(inner, q0)  # along the wall behind the terrace, up to the roof
    b.flight(s, 1.0, 7.4, .1, 1.3, z, t.roof, "concrete-raw", rail=t.lod < 2, n=16)
    return "large plain roof with a corner terrace"


def automotive_south(t):
    """Workshop wing between Automotive and the central store: wide full-height doors on the yard side, windows above."""
    b = t.start(("#d9d3bd", "#b9b4a6", "#8d9296", "#474c4c"))
    yard = facing(t, 27, 15)[0]

    def bays_(t, w, i, doors):
        ops = [*doors]
        at = [s for s in parts.bays(w, 1.2, 1.2, 4.4 * t.scale) if not t.blocked(w, s - 1.6, s + 1.6)]
        for s in at:
            if not (t.cut[0] < s + 1.7 and s - 1.7 < t.cut[1]):
                ops.append(dict(s0=s - 1.5, s1=s + 1.5, z0=.1, z1=3.3, kind="shutter", fill="metal-dark", depth=.25))
            ops.append(dict(s0=s - 1.1, s1=s + 1.1, z0=t.floors[1] + 1.0, z1=t.floors[1] + 2.3, depth=.18, cols=3))
            parts.shade(b, "concrete-trim", w, s - 1.3, s + 1.3, t.floors[1] + 2.45, .45, .1)
            b.sill(w, s - 1.1, s + 1.1, t.floors[1] + 1.0)
        b.wall("plaster-wall", w, 0, t.H, ops)
        facade.drains(b, w, [w.L - .5], t.roof)
    shell(t, SPECS["automotive"] | dict(walls={yard: bays_}, solar=0, stairs=0, vents=5))
    return "workshop wing with wide doors"


# --- Hostels and other blocks --------------------------------------------------------------------------------------------------------
def pale_hostel(t):
    """MBQ-II: pale cream frame with unpainted brick panels, patterned screens, open corridors and dark window slots."""
    b = t.start(("#cdbf9f", "#d9cda6", "#cbbd97", "#4a4038"), 10.5)
    b.colours |= {"brick-wall": "#cbbc9c", "concrete-screen": "#d9cda6", "plaster-back": "#8f8470"}

    def screens(t, w, i, doors):
        """Bays by turns with a patterned screen and with two dark window slots."""
        n, ops = max(2, round((w.L - .6) / 3.4)), []
        st = (w.L - .6) / n
        for j in range(n):
            a, c = .3 + st * j + .2, .3 + st * (j + 1) - .2
            for k, z in enumerate(t.floors):
                if (k == 0 and doors and a < t.cut[1] and c > t.cut[0]) or t.blocked(w, a, c):
                    continue
                if j % 2 == 0:
                    ops.append(dict(s0=a, s1=c, z0=z + .7, z1=z + t.fh - .5, kind="plain", depth=.7, fill="plaster-back", reveal="plaster-wall"))
                    b.lattice(w, a, c, z + .7, z + t.fh - .5, -.03, .8, "concrete-screen", .1)
                else:
                    ops += [dict(s0=m - .35, s1=m + .35, z0=z + .8, z1=z + 2.3, depth=.25, cols=1) for m in (a + st * .25, c - st * .25)]
        b.wall("brick-wall", w, 0, t.H, [*doors, *ops])
        for j in range(n + 1):
            s = .3 + st * j
            b.box("concrete-trim", w, s - .17, s + .17, 0, .16, PLINTH + 3.3 if doors and t.cut[0] < s < t.cut[1] else 0, t.roof + .1, "kb")
    e = edges(t.poly)
    longest = sorted(range(len(e)), key=lambda i: -e[i].L)[:6]
    shell(t, SPECS["boys-hostel-1"] | dict(hood_mat="concrete-trim", hood_out=.35, ww=1.0, stairs=2, vents=9, tanks=("lying", "lying", "box"), gallery=0, jali=False, walls=dict.fromkeys(longest, screens)))
    return "pale cream frame with plain brick panels"


def mathematics(t):
    """csit-offices: doors at both ends of one long corridor. Two name boards hang over the north-west door, and bands of
    screens with upright rounded holes stand beside it."""
    b = t.start(("#e6dfca", "#cfc7b2", "#8d8579", "#5a4a3a"))
    nw = facing(t, 120, 8)[0]
    own = spec(porch="slab", door=1.9)

    def end(t, w, i, doors):
        c = w.L / 2
        d = entrance(t, w, c, "slab", i, own)
        out = t.limit_out(w, c, 1.9)
        ops = [d]
        for z in t.floors:
            for a, e in ((.7, c - 2.4), (c + 2.4, w.L - .7)):
                ops.append(dict(s0=a, s1=e, z0=z + .8, z1=z + 2.4, kind="plain", depth=.3, fill=DARK))
                n = max(3, round((e - a) / .42))
                for k in range(n + 1):
                    s = a + (e - a) * k / n
                    b.box("concrete-trim", w, s - .09, s + .09, -.16, .04, z + .8, z + 2.4, "ktb")
                for zz in (z + .8, z + 1.55, z + 2.3):
                    b.box("concrete-trim", w, a, e, -.15, .035, zz, zz + .1, "klr")
        for z in t.floors[1:]:
            ops.append(dict(s0=c - .9, s1=c + .9, z0=z + 1.0, z1=z + 2.3, depth=.2))
        for x, m in ((c - 1.9, "paint-white"), (c + .1, "paint-white")):
            b.box(m, w, x, x + 1.8, out, out + .06, 3.3, 3.8, "k")  # on the front edge of the canopy
        b.wall("plaster-wall", w, 0, t.H, ops)
        bands(t, w)
    shell(t, spec(bay=3.6, ww=1.7, hood="flat", hood_out=.4, porch="slab", vents=8, roof_ac=4, tanks=("lying", "lying"), walls={nw: end}))
    return "cream block with doors at both ends"


def compound(t):
    """building-01: low pale walls round an open middle, no roof, rubble at the edges."""
    b = t.start(("#c9c0ab", "#a79f92", "#a79f92", "#4a4d4a"), 4.0)
    for i, w in enumerate(edges(t.poly)):
        n = max(1, round(w.L / 5))
        for k in range(n):
            a, c = w.L * k / n, w.L * (k + 1) / n
            if any(a - .5 < s < c + .5 for s in t.doors.get(i, [])):
                continue
            h = b.rng.choice((1.5, 2.1, 2.1, 2.4, 3.0))
            b.box("plaster-wall", w, a + (.15 if k else 0), c, -.24, 0, 0, h, "b")
            b.box("concrete-trim", w, a, a + .3, -.3, .04, 0, h + .25, "b")
    e = max(edges(t.poly), key=lambda w: w.L)
    for k in range(3):  # cross walls that stop short of the middle
        s = e.L * (k + 1) / 4
        reach = next((d for d in (6, 4, 2.5) if geom.inside(t.poly, e.xy(s, -d))), 0)
        if reach:
            b.box("plaster-wall", e, s - .11, s + .11, -reach, -.2, 0, b.rng.choice((1.2, 1.8, 2.6)), "b")
    for q in [q for q in geom.grid(t.poly, 4) if 1.2 < geom.edge_dist(t.poly, q) < 5][::4][:9]:
        b.cylinder("roof-soil", q, b.rng.uniform(.6, 1.2), 0, b.rng.uniform(.25, .6), 7, r1=.15)
    return "roofless compound"


def light_well(t):
    """building-05: plain pale block with a narrow light well along the middle and an open concrete frame at its south-east end."""
    b = t.start(("#ddd3bd", "#c4b8a0", "#c4b8a0", "#4a4540"))
    b.colours |= {"roof-flat": "#b8b2a6"}
    end = facing(t, -62, 10)[0]

    def frame(t, w, i, doors):
        n = max(2, round(w.L / 4))
        ops = [dict(s0=w.L * k / n + .3, s1=w.L * (k + 1) / n - .3, z0=z + .1, z1=z + t.fh - .4, kind="plain", depth=2.2, fill=DARK, reveal="concrete-raw") for k in range(n) for z in t.floors]
        b.wall("concrete-raw", w, 0, t.H, ops)
        for k in range(n + 1):
            for x in (-.1, .1):
                s = min(max(w.L * k / n, .25), w.L - .25)
                b.box("metal-dark", w, s + x - .012, s + x + .012, -.12, -.1, t.H, t.H + .9, "b")
    e = max(edges(t.poly), key=lambda w: w.L)
    c = [sum(q[k] for q in t.poly) / len(t.poly) for k in (0, 1)]
    t.taken += [((c[0] + e.u[0] * x, c[1] + e.u[1] * x), 2) for x in range(-9, 10, 3)]
    shell(t, spec(bay=2.9, ww=.9, wh=1.0, sill=1.1, hood=None, band=False, porch="small", stairs=1, vents=8, tanks=("lying", "box"), ac=.05, walls={end: frame}))
    w = Wall((c[0] - e.u[0] * 10, c[1] - e.u[1] * 10), (c[0] + e.u[0] * 10, c[1] + e.u[1] * 10))
    for d0, d1 in ((-1.1, -.9), (.9, 1.1)):
        b.box("plaster-wall", w, 0, w.L, d0, d1, t.roof, t.roof + .8, "b")
    for s in (0, w.L - .2):
        b.box("plaster-wall", w, s, s + .2, -.9, .9, t.roof, t.roof + .8, "b")
    b.box("paint-pot", w, .2, w.L - .2, -.9, .9, t.roof, t.roof + .04, "b")
    return "plain block with a light well"


def new_frame(t):
    """building-08: concrete frame under construction: two open floors on square columns, bare rods above."""
    b = t.start(("#8f8b83", "#8f8b83", "#8f8b83", "#4a4d50"))
    b.colours |= {"concrete-raw": "#8f8b83"}
    e = edges(t.poly)
    w, m, fh = max(e, key=lambda x: x.L), "concrete-raw", 3.5
    slab = geom.offset(t.poly, -.4)
    pts = [(s, d) for s in [.9 + 4.9 * k for k in range(9)] for d in [-.9 - 4.7 * k for k in range(6)]]
    pts = [q for q in pts if geom.inside(slab, w.xy(*q)) and geom.edge_dist(slab, w.xy(*q)) > .3]
    b.prism(m, geom.offset(slab, -.1), 0, .2)
    for k in range(2):
        z = .2 + fh * (k + 1)
        b.prism(m, slab, z - .2, z, bottom=True)
        for s, d in pts:
            b.box(m, w, s - .22, s + .22, d - .22, d + .22, z - fh, z - .2, "tb")
            if (s + 4.9, d) in pts:
                b.box(m, w, s, s + 4.9, d - .15, d + .15, z - .6, z - .2, "tlr")
            if any(abs(q[0] - s) < .01 and abs(q[1] - d + 4.7) < .01 for q in pts):
                b.box(m, w, s - .15, s + .15, d - 4.7, d, z - .6, z - .2, "tkf")
    top = .2 + 2 * fh
    for s, d in pts:
        b.box(m, w, s - .2, s + .2, d - .2, d + .2, top, top + b.rng.choice((0, .3, 1.2)), "b")
        for x, y in ((-.13, -.13), (.13, .13), (-.13, .13), (.13, -.13)):
            b.box("metal-dark", w, s + x - .012, s + x + .012, d + y - .012, d + y + .012, top, top + b.rng.uniform(1.4, 1.8), "b")
    for q in b.rng.sample(geom.grid(slab, 2.5), 14):  # props and timber
        b.cylinder("wood-trunk", q, .045, .2, fh, 5, top=False)
    for q in [q for q in geom.grid(t.poly, 3) if geom.edge_dist(t.poly, q) > .8][::9][:4]:
        b.cylinder("roof-soil", q, b.rng.uniform(.6, .8), .2, b.rng.uniform(.5, .8), 7, r1=.1)
    return "concrete frame under construction"


def long_low(t):
    """building-10: long low cream block, a higher box at the south end, a small white annex at the north-west end."""
    b = t.start(("#ddd6c6", "#c3bbaa", "#c3bbaa", "#474a48"), 4.0)
    b.colours |= {"roof-flat": "#c9c5bc"}
    shell(t, spec(bay=3.8, ww=1.4, hood="flat", hood_out=.4, band=False, porch="slab", stairs=0, vents=6, tanks=("lying",), roof_ac=1))
    e = edges(t.poly)
    k = max(facing(t, -153, 20)[:1])
    w = e[k]  # s=0 is the north-west end
    south = (w.L - 5.4, w.L - .1) if w.xy(0)[1] > w.xy(w.L)[1] else (.1, 5.4)
    north = (.05, 3.4) if w.xy(0)[1] > w.xy(w.L)[1] else (w.L - 3.4, w.L - .05)
    D = min(x.L for x in e)
    b.box("plaster-wall", w, *south, -D + .1, -.1, t.roof, t.H + 2.4, "b")
    b.box("concrete-trim", w, south[0] - .1, south[1] + .1, -D, 0, t.H + 2.4, t.H + 2.55, "")
    b.box("plaster-white", w, *north, -D * .6, .12, 0, 3.0, "b")
    return "long low block with a higher end"


def white_steps(t):
    """building-25: small white two-storey block with a lower part on its right, a pale blue-grey band."""
    b = t.start(("#e8e8e6", "#b4c0c8", "#b4c0c8", "#50555a"))
    i = facing(t, 122, 5)[0]
    n, w = len(t.poly), edges(t.poly)[i]
    m, D = w.L * .66, edges(t.poly)[(i + 1) % n].L
    low = [w.xy(m), w.xy(w.L), w.xy(w.L, -D), w.xy(m, -D)]
    t.reshape([w.xy(0), w.xy(m), w.xy(m, -D), w.xy(0, -D)])
    s = spec(bay=2.9, ww=.9, wh=1.0, sill=1.1, hood=None, band=True, porch="small", stairs=0, vents=2, tanks=("lying",), roof_ac=0, ac=.1)
    shell(t, s)
    for k, f in enumerate(edges(low)):
        if k != 3:
            b.wall("plaster-wall", f, 0, 4.0, [dict(s0=x - .45, s1=x + .45, z0=1.5, z1=2.5, depth=.18) for x in parts.bays(f, .8, .8, 2.9)])
            b.box(DARK, f, 0, f.L, 0, .045, 0, PLINTH - .05, "kb")
    facade.flat_roof(b, "plaster-wall", low, 3.5, 4.0)
    return "white block with a lower part"


def two_huts(t):
    """building-33: two one-storey cream huts about two metres apart; the longer one has three vent boxes on the roof."""
    b = t.start(("#ddd6c2", "#cfcac0", "#8d9296", "#3e4242"), 3.5)
    b.colours |= {"roof-flat": "#cfcac0"}
    e = edges(t.poly)
    w = e[max(range(len(e)), key=lambda k: e[k].L * (1 if k in t.doors else .9))]
    D, m = min(x.L for x in e), w.L * .56
    for a, c, h in ((0, m, 3.2), (m + 2.0, w.L, 2.9)):
        rect = [w.xy(a), w.xy(c), w.xy(c, -D), w.xy(a, -D)]
        for k, f in enumerate(edges(rect)):
            ops = []
            if k == 0:
                x = f.L * .3
                ops.append(dict(s0=x - .5, s1=x + .5, z0=.12, z1=2.25, kind="door", fill="metal-white", cols=1, depth=.12))
                b.box("concrete-trim", f, x - .8, x + .8, 0, .5, 2.4, 2.5, "k")
            if a == 0 and k in (0, 2):
                ops += [dict(s0=x - .4, s1=x + .4, z0=1.4, z1=2.2, depth=.15, grille="bars") for x in parts.bays(f, .6, .6, 1.8) if k or abs(x - f.L * .3) > 1.1]
            b.wall("plaster-wall", f, 0, h, ops)
            b.box(DARK, f, 0, f.L, 0, .04, 0, .25, "kb")
        b.prism("concrete-trim", geom.offset(rect, .18), h, h + .22, "roof-flat", bottom=True)
        if a == 0:
            for k in range(3):
                b.free_box("plaster-white", w.xy(m * (k + .5) / 3, -D / 2), w.u, .35, .35, h + .22, h + .72)
    return "two huts side by side"


def hut(t):
    """building-40 and building-48: small cream huts with a flat roof on the bare ground; the second has two dark openings."""
    b = t.start(("#d8cdb4", "#bfb49b", "#bfb49b", "#4a4038"), 3.4)
    dark = facing(t, -62, 3)[0] if t.id == "building-48" else None

    def two(t, w, i, doors):
        b.wall("plaster-wall", w, 0, t.H, [dict(s0=w.L * k - .8, s1=w.L * k + .8, z0=.9, z1=2.3, kind="plain", depth=.5, fill=DARK) for k in (.28, .72)] + list(doors))
    shell(t, spec(bay=3.6, ww=1.0, wh=.9, sill=1.2, hood=None, band=False, porch="small", stairs=0, vents=1, tanks=(), roof_ac=0, ac=0, walls={dark: two} if dark is not None else {}))
    return "small cream hut"


WINGS = {
    "electronic-west": electronic_west, "electronic-1": electronic_north_side, "electronic-2": telecom, "electronic-labs": electronic_labs,
    "electronic-spine": electronic_spine, "electronic-north": electronic_north,
    "textile": textile, "textile-west": textile_wing, "textile-east": textile_wing, "textile-2": textile_court, "textile-labs-1": textile_hall, "textile-labs-2": textile_hall,
    "petroleum-1": petroleum_1, "petroleum-3": petroleum_3, "petroleum-4": petroleum_4, "petroleum-labs": petroleum_labs,
    "environmental-1": economics, "environmental-2": environmental_2, "telecom-labs": telecom_labs, "industrial-labs": industrial_labs, "automotive-south": automotive_south,
    "hostel-mbq": pale_hostel, "csit-offices": mathematics, "building-01": compound, "building-05": light_well, "building-08": new_frame, "building-10": long_low,
    "building-25": white_steps, "building-33": two_huts, "building-40": hut, "building-48": hut,
}
