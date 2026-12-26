"""Building parts made with a Builder (b). All sizes in metres. See builder.py for s, d, z."""
import math

import geom
from builder import Wall, edges


def bays(w, m0, m1, bay, phase=None):
    """Bay centres along a wall between margins m0 and m1; one centre falls on phase if given."""
    lo, hi = m0 + bay / 2, w.L - m1 - bay / 2
    if phase is None:
        n = int((w.L - m0 - m1) / bay + .02)
        return [(m0 + w.L - m1) / 2 + (i - (n - 1) / 2) * bay for i in range(n)]
    k0, k1 = math.ceil((lo - phase) / bay - .02), math.floor((hi - phase) / bay + .02)
    return [phase + k * bay for k in range(k0, k1 + 1)]


def shade(b, mat, w, s0, s1, z, out=.6, t=.1):
    """Flat concrete sun shade (chajja) with its top at z."""
    b.box(mat, w, s0, s1, 0, out, z - t, z)


def fins(b, mat, w, at, z0, z1, out=.45, t=.14):
    """Vertical concrete fins centred on each s in at."""
    for s in at:
        b.box(mat, w, s - t / 2, s + t / 2, 0, out, z0, z1)


def surround(b, mat, w, s0, s1, z0, z1, out=.5, t=.14):
    """Projecting box frame round an opening (egg-crate shade)."""
    P = w.p
    o = [(s0 - t, z0 - t), (s1 + t, z0 - t), (s1 + t, z1 + t), (s0 - t, z1 + t)]
    i = [(s0, z0), (s1, z0), (s1, z1), (s0, z1)]
    for k in range(4):
        j = (k + 1) % 4
        (a, za), (c, zc), (e, ze), (g, zg) = o[k], o[j], i[j], i[k]
        b.face(mat, P(a, out, za), P(c, out, zc), P(e, out, ze), P(g, out, zg))
        b.face(mat, P(a, 0, za), P(c, 0, zc), P(c, out, zc), P(a, out, za))
        b.face(mat, P(e, 0, ze), P(g, 0, zg), P(g, out, zg), P(e, out, ze))


def screen(b, mat, w, s0, s1, z0, z1, depth=.25, cell=.6):
    """Patterned precast screen (jali) set in an opening made with fill 'glass' or similar."""
    t, d0, d1 = .05, -depth + .02, -depth + .16
    n, m = max(2, round((s1 - s0) / cell)), max(2, round((z1 - z0) / cell))
    for i in range(1, n):
        s = s0 + (s1 - s0) * i / n
        b.box(mat, w, s - t, s + t, d0, d1, z0, z1, "ktb")
    for i in range(1, m):
        z = z0 + (z1 - z0) * i / m
        b.box(mat, w, s0, s1, d0, d1 - .03, z - t, z + t, "klr")


def columns(b, mat, w, at, d, z0, z1, size=.35):
    """Square columns centred at depth d in front of (or behind) the wall line."""
    h = size / 2
    for s in at:
        b.box(mat, w, s - h, s + h, d - h, d + h, z0, z1, "tb")


def steps(b, mat, w, s0, s1, out, z, n=2, tread=.35):
    """Landing of depth out at height z with n risers down to the ground."""
    for k in range(n):
        d = out + k * tread
        b.box(mat, w, s0 - k * tread, s1 + k * tread, 0, d, 0, z * (n - k) / n, "kb")


def canopy(b, mat, w, s0, s1, out, z, t=.3, posts=None, size=.35, base=0):
    """Flat entrance canopy with underside at z; posts is a material or None for a cantilever."""
    b.box(mat, w, s0, s1, 0, out, z, z + t)
    if posts:
        columns(b, posts, w, (s0 + size * .8, s1 - size * .8), out - size * .8, base, z, size)


def scallop_canopy(b, mat, w, s0, s1, out, z, rise=.45, width=1.6, seg=6):
    """Canopy made of a row of small barrel vaults."""
    n = max(1, round((s1 - s0) / width))
    r = (s1 - s0) / n
    P = w.p
    for k in range(n):
        arc = [(s0 + r * (k + i / seg), z + rise * math.sin(math.pi * i / seg)) for i in range(seg + 1)]
        for (a, za), (c, zc) in zip(arc, arc[1:]):
            t = .12
            b.face(mat, P(a, out, za + t), P(c, out, zc + t), P(c, 0, zc + t), P(a, 0, za + t))
            b.face(mat, P(a, 0, za), P(c, 0, zc), P(c, out, zc), P(a, out, za))
            b.face(mat, P(a, out, za), P(c, out, zc), P(c, out, zc + t), P(a, out, za + t))
    for s, side in ((s0, "r"), (s1, "l")):
        b.box(mat, w, s - .001, s + .001, 0, out, z, z + .12, "fktb" + side)


def door(s, width=1.8, height=2.4, z=.3, fill="glass", depth=.35, cols=2, **k):
    """Opening for a doorway, for Builder.wall."""
    return dict(s0=s - width / 2, s1=s + width / 2, z0=z, z1=z + height, fill=fill, depth=depth, cols=cols, **k)


def gallery(b, w, setback, floors, top, at, slab="concrete", post="concrete", rail="cream",
            base=.3, gap=None, size=.35):
    """Open corridor in front of a wall set back from line w: slabs, columns and solid balustrades.
    The recessed wall itself is built by the caller. floors are slab levels above ground, top is the
    underside of the roof, gap = (s0, s1) is left open at ground level."""
    b.box(slab, w, 0, w.L, -setback, 0, 0, base, "kb")
    for z in floors:
        b.box(slab, w, 0, w.L, -setback, .12, z - .3, z)
        b.box(rail, w, 0, w.L, -.14, 0, z, z + .95, "b")
    b.box(slab, w, 0, w.L, -setback, 0, top - .02, top, "fklrt")
    columns(b, post, w, at, -size / 2 - .02, base, top, size)


def roof(b, wallmat, poly, z, top, coping="concrete", mat="roof", holes=(), out=.08):
    """Flat roof at z with a parapet up to top. The outer face belongs to the walls.
    holes are counter-clockwise courtyards; build their walls with edges(hole[::-1])."""
    b.polygon(mat, geom.offset(poly, -.2), z, holes=[geom.offset(h, .2) for h in holes])
    for q in (poly, *(h[::-1] for h in holes)):  # a clockwise loop faces into the courtyard
        for w in edges(geom.offset(q, -.2)):
            b.face(wallmat, w.p(w.L, 0, z), w.p(0, 0, z), w.p(0, 0, top), w.p(w.L, 0, top))
        b.ring(coping, q, -.26, out, top - .14, top, "")


class RoofSpace:
    """Finds free places on a roof, so tanks and stair heads never overlap or hang over an edge."""

    def __init__(self, poly, rng):
        self.poly, self.u, self.used = poly, geom.main_dir(poly), []
        self.spots = geom.grid(poly, 1.5)
        rng.shuffle(self.spots)

    def take(self, hx, hy, margin=.9, near=None):
        r = math.hypot(hx, hy)
        spots = sorted(self.spots, key=lambda q: math.dist(q, near)) if near else self.spots
        for c in spots:
            if all(math.dist(c, q) > r + s + .3 for q, s in self.used) and \
                    geom.rect_fits(self.poly, c, self.u, hx, hy, margin):
                self.used.append((c, r))
                return c


def stair_head(b, space, z, mat="cream", cap="concrete", near=None):
    """Small room where the stairs reach the roof."""
    c = space.take(2.3, 1.5, near=near)
    if c:
        u = space.u
        b.free_box(mat, c, u, 2.3, 1.5, z, z + 2.4, "bt")
        b.free_box(cap, c, u, 2.55, 1.75, z + 2.4, z + 2.58, "")
        w = Wall(*[(c[0] + u[0] * s + u[1] * 1.5, c[1] + u[1] * s - u[0] * 1.5) for s in (-2.3, 2.3)])
        b.box("metal", w, .5, 1.4, 0, .05, z, z + 2, "kb")
    return c


def water_tank(b, space, z, kind="box", mat="concrete", near=None):
    """Roof tank: 'box' (concrete on stub posts) or 'round' (two plastic tanks on a slab)."""
    if kind == "box":
        c = space.take(1.6, 1.2, near=near)
        if c:
            u, v = space.u, (-space.u[1], space.u[0])
            for i in (-1.3, 1.3):
                for j in (-.9, .9):
                    q = (c[0] + u[0] * i + v[0] * j, c[1] + u[1] * i + v[1] * j)
                    b.free_box(mat, q, u, .15, .15, z, z + .9, "tb")
            b.free_box(mat, c, u, 1.6, 1.2, z + .9, z + 2.3, "")
    else:
        c = space.take(1.5, .8, near=near)
        if c:
            u = space.u
            b.free_box("concrete", c, u, 1.5, .8, z, z + .3)
            for i in (-.75, .75):
                q = (c[0] + u[0] * i, c[1] + u[1] * i)
                b.cylinder("tank", q, .6, z + .3, z + 1.5, 8, top=False)
                b.cylinder("tank", q, .6, z + 1.5, z + 1.75, 8, r1=.25)
    return c


def ac_units(b, space, z, n):
    for _ in range(n):
        c = space.take(.5, .3, .7)
        if c:
            b.free_box("tank", c, space.u, .5, .3, z, z + .8)


def roof_monitor(b, space, z, hx, hy=1.3, h=1.3, wall="cream", glass="glass", cap="concrete"):
    """Raised roof strip with side glazing that lets daylight into a deep hall."""
    c = space.take(hx, hy, 1.2)
    if c:
        b.free_box(wall, c, space.u, hx, hy, z, z + .4, "tb")
        b.free_box(glass, c, space.u, hx - .1, hy - .1, z + .4, z + h, "tb")
        b.free_box(cap, c, space.u, hx + .25, hy + .25, z + h, z + h + .16, "")
        n = max(1, int(hx * 2 / 3))
        for sgn in (1, -1):
            u = (space.u[0] * sgn, space.u[1] * sgn)
            w = Wall(*[(c[0] + u[0] * s + u[1] * (hy - .1), c[1] + u[1] * s - u[0] * (hy - .1)) for s in (-hx, hx)])
            for i in range(n + 1):
                s = .16 + (w.L - .32) * i / n
                b.box(wall, w, s - .06, s + .06, 0, .08, z + .4, z + h, "ktb")
    return c
