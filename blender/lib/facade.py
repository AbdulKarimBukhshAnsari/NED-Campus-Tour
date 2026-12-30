"""Walls full of windows, roofs and roof clutter, shared by the departments and the landmarks. b is a House."""
import math

import geom
import parts
from builder import Wall, edges


def cut(a, c, cuts, least=.05):
    """Interval a-c without the cut intervals."""
    r = [(a, c)]
    for x, y in cuts:
        r = [q for u, v in r for q in ((u, min(v, x)), (max(u, y), v)) if q[1] - q[0] > least]
    return r


def deep_hood(b, w, s0, s1, a, c, out=.8, mat="concrete-trim", t=.07):
    """Concrete box round one window (a to c high): side plates that are shallow at the foot and deepest at the top, and a sloping top."""
    P, low = w.p, .16
    za, z0, z1 = a - .1, c + .12, c + .38
    for s, e in ((s0, s0 + t), (s1 - t, s1)):
        q = [(0, za), (low, za), (out, z0), (0, z1)]
        b.face(mat, *(P(s, *k) for k in q[::-1]))
        b.face(mat, *(P(e, *k) for k in q))
        b.face(mat, P(s, low, za), P(e, low, za), P(e, out, z0), P(s, out, z0))
    b.face(mat, P(s0, out, z0), P(s1, out, z0), P(s1, 0, z1), P(s0, 0, z1))
    b.face(mat, P(s0 + t, 0, z1 - t * 1.6), P(s1 - t, 0, z1 - t * 1.6), P(s1 - t, out, z0 - t), P(s0 + t, out, z0 - t))
    b.face(mat, P(s0, out, z0 - t), P(s1, out, z0 - t), P(s1, out, z0), P(s0, out, z0))
    b.box(mat, w, s0 + t, s1 - t, 0, low, za, a, "klr")


def window_wall(b, w, mat, z0, top, floors, at, ww, sill, wh, doors=(), hood="slope", sills=True, trim="concrete-trim",
                ac=0.0, ajar=.08, grille=(), skip=None, depth=.18, reveal=None, glass="glass-window", hood_out=.6,
                heads=None, cols=None, fronts=()):
    """Wall with one window at each s in at on each floor. hood: slope, cheeks, deep, flat, box or None.
    grille: kind of grille by floor. skip(s, k) leaves a window out. fronts: more openings, used as they are."""
    ops = [*doors, *fronts]
    for s in at:
        s0, s1 = s - ww / 2, s + ww / 2
        for k, z in enumerate(floors):
            if skip and skip(s, k):
                continue
            a, c = z + sill, z + sill + wh
            g = grille[k] if k < len(grille) else None
            ops.append(dict(s0=s0, s1=s1, z0=a, z1=c, depth=depth, reveal=reveal or mat, fill=glass, grille=g, cols=cols,
                            ajar=not g and b.rng.random() < ajar))
            if hood == "slope":
                b.hood(w, s0 - .22, s1 + .22, c + .22, hood_out, hood_out * .5, mat=trim)
            elif hood == "cheeks":
                b.hood(w, s0 - .22, s1 + .22, c + .24, hood_out, hood_out * .5, mat=trim, cheeks=wh * .55)
            elif hood == "deep":
                deep_hood(b, w, s0 - .09, s1 + .09, a, c, hood_out, trim)
            elif hood == "flat":
                parts.shade(b, trim, w, s0 - .2, s1 + .2, c + .16, hood_out, .1)
            elif hood == "box":
                parts.surround(b, trim, w, s0, s1, a, c, hood_out, .11)
            if sills and hood not in ("box", "deep"):
                b.sill(w, s0, s1, a, trim)
            if b.rng.random() < ac:
                b.ac(w, s + b.rng.uniform(-.25, .25) * ww, z + max(.1, sill - .8), .45)
    b.wall(mat, w, z0, top, ops)


def flat_roof(b, wall, poly, z, top, cap="concrete-trim", mat="roof-flat", out=.07, holes=()):
    parts.roof(b, wall, poly, z, top, cap, mat, holes, out)


def plinth(b, poly, h=.35, mat="concrete-dark", out=.05):
    b.ring(mat, poly, 0, out, 0, h, "kb")


def clutter(b, poly, z, stairs=1, tanks=("lying",), vents=6, acs=0, solar=0, wall="plaster-wall", near=None, taken=()):
    """What stands on a flat roof: stair heads, tanks with their pipes, vent stubs, a few units, panels."""
    sp = parts.RoofSpace(poly, b.rng)
    sp.used += taken
    u = sp.u
    heads = [parts.stair_head(b, sp, z, wall, "concrete-trim", near=near) for _ in range(stairs)]
    first = next((h for h in heads if h), None)
    for kind in tanks:
        if kind == "box":
            c = parts.water_tank(b, sp, z, "box", "concrete-raw", near=first)
        else:
            c = sp.take(1.35, .8, near=first)
            if c and kind == "lying":
                b.lying_tank(c, u, z)
            elif c:
                b.free_box("concrete-raw", c, u, 1.4, .75, z, z + .4)
                for i in (-.68, .68):
                    b.standing_tank((c[0] + u[0] * i, c[1] + u[1] * i), z + .4)
        if c:  # delivery pipe along the roof
            v = (-u[1], u[0])
            e = max((v, (-v[0], -v[1])), key=lambda d: geom.edge_dist(poly, (c[0] + d[0] * 4, c[1] + d[1] * 4)) if geom.inside(poly, (c[0] + d[0] * 4, c[1] + d[1] * 4)) else -1)
            q = (c[0] + e[0] * 3.6, c[1] + e[1] * 3.6)
            if geom.inside(poly, q):
                w = Wall((c[0] + e[0] * .8, c[1] + e[1] * .8), q)
                b.box("metal-pipe", w, 0, w.L, -.03, .03, z + .1, z + .16, "b")
    for _ in range(solar):
        for n in (10, 7, 4):
            c = sp.take(n * .55, 1.1)
            if c:
                b.solar_row(c, u, z, n)
                break
    for _ in range(acs):
        c = sp.take(.5, .35, .7)
        if c:
            b.free_box("paint-ac", c, u, .44, .17, z + .12, z + .75, "")
            b.free_box("concrete-raw", c, u, .4, .2, z, z + .12, "b")
    for _ in range(vents):
        c = sp.take(.25, .25, .6)
        if c:
            b.vent(c, u, z, b.rng.uniform(.35, .7))
    return sp


def drains(b, w, at, z1, d=.16):
    for s in at:
        b.downpipe(w, s, z1, d=d)


def box_mass(b, mat, poly, z0, z1, cap="concrete-trim", roof=None, parapet=.4, skip=()):
    """Plain walls with a parapet and roof; edges in skip are left to the caller."""
    for i, w in enumerate(edges(poly)):
        if i not in skip:
            b.wall(mat, w, z0, z1)
    flat_roof(b, mat, poly, z1 - parapet, z1, cap, roof or "roof-flat")
